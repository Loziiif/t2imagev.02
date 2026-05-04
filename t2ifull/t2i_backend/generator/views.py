import base64
import json

from django.db import transaction
from django.db.models import Q, Sum
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import AdminAccount, AppUser, Favorite, Image, Notification, Prompt, Usage
from .openai_image_service import generate_image_with_openai


def _load_json_body(request):
    try:
        return json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return None


def _serialize_user(user: AppUser) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "is_active": user.is_active,
        "role": "user",
    }


def _serialize_admin(admin_account: AdminAccount) -> dict:
    return {
        "id": admin_account.admin_id,
        "name": admin_account.name,
        "username": admin_account.username,
        "email": admin_account.email,
        "role": "admin",
    }


def _parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _get_admin_by_id(admin_id):
    if admin_id is None:
        return None
    return AdminAccount.objects.filter(admin_id=admin_id).first()


def _require_admin_from_query(request):
    admin_id = _parse_int(request.GET.get("admin_id"))
    if admin_id is None:
        return None, JsonResponse(
            {"success": False, "error": "admin_id is required"},
            status=400,
        )

    admin_account = _get_admin_by_id(admin_id)
    if admin_account is None:
        return None, JsonResponse(
            {"success": False, "error": "Admin not found"},
            status=404,
        )

    return admin_account, None


def _require_admin_from_body(body):
    admin_id = _parse_int((body or {}).get("admin_id"))
    if admin_id is None:
        return None, JsonResponse(
            {"success": False, "error": "admin_id is required"},
            status=400,
        )

    admin_account = _get_admin_by_id(admin_id)
    if admin_account is None:
        return None, JsonResponse(
            {"success": False, "error": "Admin not found"},
            status=404,
        )

    return admin_account, None


def _serialize_history_item(image: Image, include_image_url=True) -> dict:
    prompt = image.prompt
    owner = prompt.user if prompt else None

    payload = {
        "image_id": image.image_id,
        "created_at": image.created_at.isoformat(),
        "prompt_id": prompt.prompt_id if prompt else None,
        "prompt": prompt.prompt_text if prompt else "",
        "enhanced_prompt": prompt.enhanced_prompt if prompt else "",
        "user": _serialize_user(owner) if owner else None,
    }
    if include_image_url:
        payload["image_url"] = image.image_url

    return payload


def _build_user_stats(user: AppUser) -> dict:
    image_queryset = Image.objects.filter(prompt__user=user)
    latest_image = image_queryset.first()
    usage_total = (
        Usage.objects.filter(user=user).aggregate(total=Sum("generate_count"))["total"] or 0
    )

    return {
        "prompt_count": Prompt.objects.filter(user=user).count(),
        "generated_images_count": image_queryset.count(),
        "favorites_count": Favorite.objects.filter(user=user).count(),
        "notifications_count": Notification.objects.filter(user=user).count(),
        "total_generated_count": usage_total,
        "latest_generation_at": latest_image.created_at.isoformat() if latest_image else None,
    }


def _serialize_user_admin_summary(user: AppUser) -> dict:
    return {
        "account_type": "user",
        "user": _serialize_user(user),
        "stats": _build_user_stats(user),
    }


def _serialize_admin_account_summary(admin_account: AdminAccount) -> dict:
    return {
        "account_type": "admin",
        "user": _serialize_admin(admin_account),
        "stats": None,
    }


def _save_generation_history(
    user: AppUser,
    original_prompt: str,
    final_prompt: str,
    images: list[str],
) -> list[Image]:
    with transaction.atomic():
        prompt_record = Prompt.objects.create(
            user=user,
            prompt_text=original_prompt,
            enhanced_prompt=final_prompt,
        )
        saved_images = Image.objects.bulk_create(
            [
                Image(
                    prompt=prompt_record,
                    image_url=f"data:image/png;base64,{image_base64}",
                )
                for image_base64 in images
            ]
        )
        Usage.objects.create(user=user, generate_count=len(saved_images))

    return saved_images


@csrf_exempt
def register(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Only POST allowed"}, status=405)

    body = _load_json_body(request)
    if body is None:
        return JsonResponse({"success": False, "error": "Invalid JSON body"}, status=400)

    username = body.get("username", "").strip()
    email = body.get("email", "").strip().lower()
    password = body.get("password", "")

    if not username or not email or not password:
        return JsonResponse(
            {"success": False, "error": "username, email, password are required"},
            status=400,
        )

    if len(password) < 6:
        return JsonResponse(
            {"success": False, "error": "Password must be at least 6 characters"},
            status=400,
        )

    if AppUser.objects.filter(username=username).exists() or AdminAccount.objects.filter(
        username=username
    ).exists():
        return JsonResponse(
            {"success": False, "error": "Username already exists"},
            status=400,
        )

    if AppUser.objects.filter(email__iexact=email).exists() or AdminAccount.objects.filter(
        email__iexact=email
    ).exists():
        return JsonResponse(
            {"success": False, "error": "Email already exists"},
            status=400,
        )

    user = AppUser(username=username, email=email)
    user.set_password(password)
    user.save()

    return JsonResponse(
        {
            "success": True,
            "message": "Register successful",
            "user": _serialize_user(user),
        },
        status=201,
    )


@csrf_exempt
def login(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Only POST allowed"}, status=405)

    body = _load_json_body(request)
    if body is None:
        return JsonResponse({"success": False, "error": "Invalid JSON body"}, status=400)

    identifier = (
        body.get("email")
        or body.get("username")
        or body.get("identifier")
        or ""
    ).strip()
    password = body.get("password", "")

    if not identifier or not password:
        return JsonResponse(
            {"success": False, "error": "email/username and password are required"},
            status=400,
        )

    admin_account = AdminAccount.objects.filter(email__iexact=identifier).first()
    if admin_account is None:
        admin_account = AdminAccount.objects.filter(username=identifier).first()

    if admin_account and admin_account.check_password(password):
        return JsonResponse(
            {
                "success": True,
                "message": "Login successful",
                "user": _serialize_admin(admin_account),
            }
        )

    user = AppUser.objects.filter(email__iexact=identifier).first()
    if user is None:
        user = AppUser.objects.filter(username=identifier).first()

    if user and not user.is_active:
        return JsonResponse(
            {"success": False, "error": "User account is inactive"},
            status=403,
        )

    if user and user.check_password(password):
        return JsonResponse(
            {
                "success": True,
                "message": "Login successful",
                "user": _serialize_user(user),
            }
        )

    return JsonResponse(
        {"success": False, "error": "Invalid credentials"},
        status=401,
    )


@csrf_exempt
def generation_history(request):
    if request.method != "GET":
        return JsonResponse({"success": False, "error": "Only GET allowed"}, status=405)

    role = request.GET.get("role", "user").strip().lower()
    include_images = _parse_bool(request.GET.get("include_images"), default=True)

    if role == "admin":
        admin_id = _parse_int(request.GET.get("admin_id"))
        if admin_id is None:
            return JsonResponse(
                {"success": False, "error": "admin_id is required for admin history"},
                status=400,
            )

        admin_account = AdminAccount.objects.filter(admin_id=admin_id).first()
        if admin_account is None:
            return JsonResponse({"success": False, "error": "Admin not found"}, status=404)

        images = Image.objects.select_related("prompt", "prompt__user").all()
        return JsonResponse(
            {
                "success": True,
                "role": "admin",
                "total": images.count(),
                "history": [
                    _serialize_history_item(image, include_image_url=include_images)
                    for image in images
                ],
            }
        )

    user_id = _parse_int(request.GET.get("user_id"))
    if user_id is None:
        return JsonResponse(
            {"success": False, "error": "user_id is required for user history"},
            status=400,
        )

    user = AppUser.objects.filter(id=user_id).first()
    if user is None:
        return JsonResponse({"success": False, "error": "User not found"}, status=404)

    images = Image.objects.select_related("prompt", "prompt__user").filter(prompt__user=user)

    return JsonResponse(
        {
            "success": True,
            "role": "user",
            "total": images.count(),
            "history": [
                _serialize_history_item(image, include_image_url=include_images)
                for image in images
            ],
        }
    )


@csrf_exempt
def user_profile(request):
    if request.method != "GET":
        return JsonResponse({"success": False, "error": "Only GET allowed"}, status=405)

    user_id = _parse_int(request.GET.get("user_id"))
    if user_id is None:
        return JsonResponse(
            {"success": False, "error": "user_id is required for profile"},
            status=400,
        )

    user = AppUser.objects.filter(id=user_id).first()
    if user is None:
        return JsonResponse({"success": False, "error": "User not found"}, status=404)

    include_images = _parse_bool(request.GET.get("include_images"), default=False)
    recent_limit = _parse_int(request.GET.get("recent_limit")) or 6
    recent_limit = min(max(recent_limit, 1), 20)

    image_queryset = Image.objects.select_related("prompt", "prompt__user").filter(
        prompt__user=user
    )
    recent_history = list(image_queryset[:recent_limit])
    latest_generation = recent_history[0].created_at.isoformat() if recent_history else None
    usage_total = (
        Usage.objects.filter(user=user).aggregate(total=Sum("generate_count"))["total"] or 0
    )

    return JsonResponse(
        {
            "success": True,
            "profile": _serialize_user(user),
            "stats": {
                "prompt_count": Prompt.objects.filter(user=user).count(),
                "generated_images_count": image_queryset.count(),
                "favorites_count": Favorite.objects.filter(user=user).count(),
                "notifications_count": Notification.objects.filter(user=user).count(),
                "total_generated_count": usage_total,
                "latest_generation_at": latest_generation,
            },
            "recent_history": [
                _serialize_history_item(image, include_image_url=include_images)
                for image in recent_history
            ],
        }
    )


@csrf_exempt
def admin_users(request):
    if request.method == "GET":
        admin_account, error_response = _require_admin_from_query(request)
        if error_response:
            return error_response

        query = request.GET.get("q", "").strip()
        limit = _parse_int(request.GET.get("limit"))
        include_admins = _parse_bool(request.GET.get("include_admins"), default=True)
        status_filter = request.GET.get("is_active")
        active_filter_value = (
            _parse_bool(status_filter, default=True)
            if status_filter is not None
            else None
        )

        app_users = AppUser.objects.all().order_by("-id")
        if query:
            app_users = app_users.filter(
                Q(username__icontains=query) | Q(email__icontains=query)
            )
        if active_filter_value is not None:
            app_users = app_users.filter(is_active=active_filter_value)

        app_users = list(app_users[:limit] if limit else app_users)
        admin_accounts = []
        if include_admins and active_filter_value is not False:
            admin_queryset = AdminAccount.objects.all().order_by("-admin_id")
            if query:
                admin_queryset = admin_queryset.filter(
                    Q(username__icontains=query)
                    | Q(email__icontains=query)
                    | Q(name__icontains=query)
                )
            admin_accounts = list(admin_queryset[:limit] if limit else admin_queryset)

        combined_accounts = (
            [_serialize_user_admin_summary(user) for user in app_users]
            + [_serialize_admin_account_summary(item) for item in admin_accounts]
        )

        return JsonResponse(
            {
                "success": True,
                "admin": _serialize_admin(admin_account),
                "total": len(combined_accounts),
                "app_user_total": len(app_users),
                "admin_account_total": len(admin_accounts),
                "users": combined_accounts,
                "app_users": [_serialize_user_admin_summary(user) for user in app_users],
                "admin_accounts": [
                    _serialize_admin_account_summary(item) for item in admin_accounts
                ],
            }
        )

    if request.method == "POST":
        body = _load_json_body(request)
        if body is None:
            return JsonResponse({"success": False, "error": "Invalid JSON body"}, status=400)

        _admin_account, error_response = _require_admin_from_body(body)
        if error_response:
            return error_response

        username = str(body.get("username", "")).strip()
        email = str(body.get("email", "")).strip().lower()
        password = str(body.get("password", ""))
        is_active = _parse_bool(body.get("is_active"), default=True)

        if not username or not email or not password:
            return JsonResponse(
                {"success": False, "error": "username, email, password are required"},
                status=400,
            )

        if len(password) < 6:
            return JsonResponse(
                {"success": False, "error": "Password must be at least 6 characters"},
                status=400,
            )

        if AppUser.objects.filter(username=username).exists():
            return JsonResponse(
                {"success": False, "error": "Username already exists"},
                status=400,
            )

        if AppUser.objects.filter(email__iexact=email).exists():
            return JsonResponse(
                {"success": False, "error": "Email already exists"},
                status=400,
            )

        user = AppUser(username=username, email=email, is_active=is_active)
        user.set_password(password)
        user.save()

        return JsonResponse(
            {
                "success": True,
                "message": "User created successfully",
                "profile": _serialize_user(user),
                "stats": _build_user_stats(user),
            },
            status=201,
        )

    return JsonResponse({"success": False, "error": "Method not allowed"}, status=405)


@csrf_exempt
def admin_user_detail(request, user_id: int):
    user = AppUser.objects.filter(id=user_id).first()
    if user is None:
        return JsonResponse({"success": False, "error": "User not found"}, status=404)

    if request.method == "GET":
        admin_account, error_response = _require_admin_from_query(request)
        if error_response:
            return error_response

        include_images = _parse_bool(request.GET.get("include_images"), default=False)
        recent_limit = _parse_int(request.GET.get("recent_limit")) or 8
        recent_limit = min(max(recent_limit, 1), 20)
        recent_history = list(
            Image.objects.select_related("prompt", "prompt__user")
            .filter(prompt__user=user)[:recent_limit]
        )

        return JsonResponse(
            {
                "success": True,
                "admin": _serialize_admin(admin_account),
                "profile": _serialize_user(user),
                "stats": _build_user_stats(user),
                "recent_history": [
                    _serialize_history_item(image, include_image_url=include_images)
                    for image in recent_history
                ],
            }
        )

    if request.method == "PATCH":
        body = _load_json_body(request)
        if body is None:
            return JsonResponse({"success": False, "error": "Invalid JSON body"}, status=400)

        _admin_account, error_response = _require_admin_from_body(body)
        if error_response:
            return error_response

        username = body.get("username")
        email = body.get("email")
        password = body.get("password")
        is_active = body.get("is_active")

        if username is not None:
            username = str(username).strip()
            if not username:
                return JsonResponse({"success": False, "error": "username cannot be empty"}, status=400)
            if AppUser.objects.exclude(id=user.id).filter(username=username).exists():
                return JsonResponse({"success": False, "error": "Username already exists"}, status=400)
            user.username = username

        if email is not None:
            email = str(email).strip().lower()
            if not email:
                return JsonResponse({"success": False, "error": "email cannot be empty"}, status=400)
            if AppUser.objects.exclude(id=user.id).filter(email__iexact=email).exists():
                return JsonResponse({"success": False, "error": "Email already exists"}, status=400)
            user.email = email

        if password is not None:
            password = str(password)
            if len(password) < 6:
                return JsonResponse(
                    {"success": False, "error": "Password must be at least 6 characters"},
                    status=400,
                )
            user.set_password(password)

        if is_active is not None:
            user.is_active = _parse_bool(is_active, default=user.is_active)

        user.save()

        return JsonResponse(
            {
                "success": True,
                "message": "User updated successfully",
                "profile": _serialize_user(user),
                "stats": _build_user_stats(user),
            }
        )

    if request.method == "DELETE":
        body = _load_json_body(request)
        if body is None:
            return JsonResponse({"success": False, "error": "Invalid JSON body"}, status=400)

        _admin_account, error_response = _require_admin_from_body(body)
        if error_response:
            return error_response

        deleted_user = _serialize_user(user)
        user.delete()

        return JsonResponse(
            {
                "success": True,
                "message": "User deleted successfully",
                "deleted_user": deleted_user,
            }
        )

    return JsonResponse({"success": False, "error": "Method not allowed"}, status=405)


@csrf_exempt
def generate_image(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Only POST allowed"}, status=405)

    try:
        body = _load_json_body(request)
        if body is None:
            return JsonResponse({"success": False, "error": "Invalid JSON body"}, status=400)

        prompt = body.get("prompt", "").strip()
        if not prompt:
            return JsonResponse({"success": False, "error": "prompt is required"}, status=400)

        allowed_sizes = ["1024x1024", "1024x1536", "1536x1024", "auto"]
        size = body.get("size", "1024x1024")
        if size not in allowed_sizes:
            size = "1024x1024"

        count = int(body.get("count", 1))
        response_type = body.get("response_type", "json")
        user_id = _parse_int(body.get("user_id"))
        include_saved_history_images = _parse_bool(
            body.get("include_saved_history_images"),
            default=False,
        )

        generation_user = None
        if body.get("user_id") is not None:
            generation_user = AppUser.objects.filter(id=user_id).first()
            if generation_user is None:
                return JsonResponse(
                    {"success": False, "error": "Valid user_id is required to save history"},
                    status=400,
                )
            if not generation_user.is_active:
                return JsonResponse(
                    {"success": False, "error": "User account is inactive"},
                    status=403,
                )

        result = generate_image_with_openai(
            prompt=prompt,
            size=size,
            count=count,
        )

        images = result["images"]
        saved_history = []
        if generation_user is not None:
            saved_history = _save_generation_history(
                user=generation_user,
                original_prompt=prompt,
                final_prompt=result["final_prompt"],
                images=images,
            )

        if response_type == "image":
            image_bytes = base64.b64decode(images[0])
            return HttpResponse(image_bytes, content_type="image/png")

        return JsonResponse(
            {
                "success": True,
                "message": "Generated with OpenAI",
                "rewritten_prompt": result.get("rewritten_prompt", result["final_prompt"]),
                "final_prompt": result["final_prompt"],
                "used_public_figure_fallback": result.get(
                    "used_public_figure_fallback",
                    False,
                ),
                "named_public_figures": result.get("named_public_figures", []),
                "image_model": result.get("image_model"),
                "image_quality": result.get("image_quality"),
                "images": [f"data:image/png;base64,{img}" for img in images],
                "history_saved": generation_user is not None,
                "history": [
                    _serialize_history_item(
                        image,
                        include_image_url=include_saved_history_images,
                    )
                    for image in saved_history
                ],
            }
        )

    except Exception as e:
        return JsonResponse(
            {
                "success": False,
                "error": "OpenAI image generation failed",
                "details": str(e),
            },
            status=500,
        )
