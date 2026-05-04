from django.contrib import admin

from .models import AdminAccount, AppUser, Favorite, Image, Notification, Prompt, Usage


@admin.register(AppUser)
class AppUserAdmin(admin.ModelAdmin):
    list_display = ("id", "username", "email", "is_active")
    search_fields = ("username", "email")
    list_filter = ("is_active",)


@admin.register(Prompt)
class PromptAdmin(admin.ModelAdmin):
    list_display = ("prompt_id", "user", "prompt_preview", "created_at")
    search_fields = ("prompt_text", "enhanced_prompt", "user__username", "user__email")
    readonly_fields = ("created_at",)
    list_select_related = ("user",)

    @admin.display(description="Prompt")
    def prompt_preview(self, obj):
        return obj.prompt_text[:60]


@admin.register(Image)
class ImageAdmin(admin.ModelAdmin):
    list_display = ("image_id", "generated_by", "prompt_preview", "created_at")
    search_fields = ("image_url", "prompt__prompt_text", "prompt__user__username", "prompt__user__email")
    readonly_fields = ("created_at",)
    list_select_related = ("prompt", "prompt__user")

    @admin.display(description="User")
    def generated_by(self, obj):
        return obj.prompt.user if obj.prompt else None

    @admin.display(description="Prompt")
    def prompt_preview(self, obj):
        return obj.prompt.prompt_text[:60] if obj.prompt else ""


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "image", "created_at")
    search_fields = ("user__username",)
    readonly_fields = ("created_at",)


@admin.register(AdminAccount)
class AdminAccountAdmin(admin.ModelAdmin):
    list_display = ("admin_id", "name", "username", "email")
    search_fields = ("name", "username", "email")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "created_at")
    search_fields = ("user__username", "message")
    readonly_fields = ("created_at",)


@admin.register(Usage)
class UsageAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "generate_count", "created_at")
    search_fields = ("user__username",)
    readonly_fields = ("created_at",)
