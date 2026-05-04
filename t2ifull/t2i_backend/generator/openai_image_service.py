import os
import re

from openai import OpenAI
from django.conf import settings

from .prompt_utils import build_prompt_package, dedupe_parts

client = OpenAI(api_key=settings.OPENAI_API_KEY)

IMAGE_MODEL_ENV = "OPENAI_IMAGE_MODEL"
DEFAULT_IMAGE_MODEL = "gpt-image-1.5"
MODEL_FALLBACK_IMAGE = "gpt-image-1"
GENERAL_IMAGE_QUALITY = os.getenv("OPENAI_DEFAULT_IMAGE_QUALITY", "low")
PUBLIC_FIGURE_IMAGE_QUALITY = os.getenv("OPENAI_PUBLIC_FIGURE_QUALITY", "high")

PROMPT_REWRITE_INSTRUCTIONS = """
You are an expert visual prompt writer for gpt-image-1.
Rewrite the user's idea into one strong English prompt for image generation.

Rules:
- Preserve the user's subject, action, setting, mood, and any explicit constraints.
- Preserve any explicitly named public figure or celebrity exactly as written unless the user asked to change it.
- Add only useful visual details such as composition, lighting, lens feel, texture, atmosphere, and depth.
- Do not invent brands, celebrities, logos, watermarks, or text unless the user asked for them.
- If the request is for a poster or flyer, emphasize layout, hierarchy, and room for typography.
- If the request is for a portrait, emphasize pose, expression, skin detail, lens feel, and subject separation.
- If the request is for a landscape or scene, emphasize environment, lighting, atmosphere, and cinematic depth.
- Return only the final prompt as a single paragraph in English.
""".strip()

COMMAND_WORDS = {
    "a",
    "an",
    "build",
    "create",
    "design",
    "draw",
    "generate",
    "give",
    "make",
    "paint",
    "render",
    "show",
    "turn",
    "write",
}

NON_NAME_WORDS = COMMAND_WORDS | {
    "actor",
    "actress",
    "ad",
    "advertisement",
    "athlete",
    "background",
    "band",
    "celebrity",
    "concert",
    "cover",
    "design",
    "face",
    "famous",
    "figure",
    "flyer",
    "footballer",
    "image",
    "legend",
    "man",
    "model",
    "musician",
    "performer",
    "photo",
    "picture",
    "player",
    "portrait",
    "poster",
    "public",
    "rapper",
    "scene",
    "show",
    "singer",
    "stage",
    "star",
    "superstar",
    "wallpaper",
    "woman",
}

PUBLIC_FIGURE_KEYWORDS = {
    "actor",
    "actress",
    "artist",
    "athlete",
    "basketball",
    "boxer",
    "celebrity",
    "ceo",
    "famous",
    "fashion icon",
    "football",
    "footballer",
    "golfer",
    "influencer",
    "legend",
    "model",
    "musician",
    "performer",
    "player",
    "politician",
    "pop star",
    "president",
    "public figure",
    "rapper",
    "rock star",
    "singer",
    "soccer",
    "star",
    "superstar",
    "tennis",
    "well-known",
}

PUBLIC_FIGURE_CONTEXT_WORDS = {
    "actor": "cinematic screen star",
    "actress": "cinematic screen star",
    "artist": "charismatic creative icon",
    "athlete": "elite professional athlete",
    "basketball": "elite basketball player",
    "boxer": "elite boxer",
    "ceo": "high-profile business leader",
    "football": "elite football player",
    "footballer": "elite football player",
    "golfer": "elite golfer",
    "influencer": "fashion-forward media personality",
    "model": "fashion editorial model",
    "musician": "charismatic music performer",
    "performer": "charismatic stage performer",
    "player": "elite professional athlete",
    "politician": "public leader",
    "pop star": "charismatic pop performer",
    "president": "public leader",
    "rapper": "confident rap performer",
    "rock star": "electric rock performer",
    "singer": "charismatic singer",
    "soccer": "elite football player",
    "star": "charismatic public figure",
    "superstar": "charismatic public figure",
    "tennis": "elite tennis player",
}

MODE_KEYWORDS = {
    "poster": [
        "poster",
        "flyer",
        "banner",
        "advertisement",
        "cover art",
        "afish",
        "zar",
        "poster design",
        "Ð¿Ð¾ÑÑ‚ÐµÑ€",
        "Ð·Ð°Ñ€",
        "Ð°Ñ„Ð¸Ñˆ",
    ],
    "portrait": [
        "portrait",
        "face",
        "person",
        "woman",
        "man",
        "model",
        "beauty shot",
        "headshot",
        "ÑÐ¼ÑÐ³Ñ‚ÑÐ¹",
        "ÑÑ€ÑÐ³Ñ‚ÑÐ¹",
        "Ñ…Ò¯Ð½",
        "Ñ†Ð°Ñ€Ð°Ð¹",
    ],
    "concert": [
        "concert",
        "festival",
        "stage",
        "singer",
        "band",
        "performance",
        "musician",
        "ÐºÐ¾Ð½Ñ†ÐµÑ€Ñ‚",
        "Ñ‚Ð°Ð¹Ð·",
        "Ð´ÑƒÑƒÑ‡Ð¸Ð½",
        "Ñ…Ð°Ð¼Ñ‚Ð»Ð°Ð³",
    ],
    "nature": [
        "nature",
        "landscape",
        "mountain",
        "forest",
        "river",
        "ocean",
        "sky",
        "sunset",
        "sunrise",
        "desert",
        "nature scene",
        "ÑƒÑƒÐ»",
        "Ð±Ð°Ð¹Ð³Ð°Ð»ÑŒ",
        "Ñ‚ÑÐ½Ð³ÑÑ€",
        "Ð³Ð¾Ð»",
        "Ð¾Ð¹",
    ],
}

MODE_HINTS = {
    "poster": [
        "clear visual hierarchy",
        "strong focal composition",
        "room for headline and supporting text",
        "polished editorial poster design",
    ],
    "portrait": [
        "natural pose and expression",
        "realistic skin texture",
        "flattering light on the face",
        "shallow depth of field",
        "portrait photography look",
    ],
    "concert": [
        "dynamic stage lighting",
        "live performance energy",
        "atmospheric haze and crowd depth",
        "dramatic motion and cinematic framing",
    ],
    "nature": [
        "layered environmental depth",
        "atmospheric perspective",
        "dramatic natural light",
        "rich foreground and background detail",
    ],
    "public_figure": [
        "strong subject presence",
        "confident pose",
        "polished styling",
        "recognizable real-world energy",
    ],
    "general": [
        "clear focal subject",
        "balanced composition",
        "high detail",
        "natural color separation",
        "clean lighting",
    ],
}

POLICY_ERROR_HINTS = (
    "content policy",
    "moderation",
    "safety",
    "not allowed",
    "violates",
    "policy",
    "rejected",
    "blocked",
)

MODEL_ERROR_HINTS = (
    "model",
    "unsupported",
    "not found",
    "does not exist",
    "unavailable",
    "access",
    "organization verification",
)


def _normalize_prompt_text(text: str) -> str:
    return " ".join(str(text).replace("\n", " ").split()).strip(" ,")


def _clean_name_candidate(candidate: str) -> str:
    words = re.findall(r"[A-Za-z][A-Za-z'’-]*", candidate)

    while words and words[0].lower() in COMMAND_WORDS:
        words.pop(0)

    while words and words[-1].lower() in {
        "image",
        "photo",
        "poster",
        "portrait",
        "picture",
        "design",
    }:
        words.pop()

    return " ".join(words).strip()


def _looks_like_person_name(candidate: str) -> bool:
    words = [word for word in candidate.split() if word]
    if not words or len(words) > 4:
        return False

    normalized_words = [word.lower() for word in words]
    if all(word in NON_NAME_WORDS for word in normalized_words):
        return False

    return True


def _extract_likely_named_people(prompt: str) -> list[str]:
    candidates = []

    for quoted in re.findall(r'["“](.{1,80}?)["”]', prompt):
        cleaned = _clean_name_candidate(quoted)
        if cleaned and _looks_like_person_name(cleaned):
            candidates.append(cleaned)

    for match in re.finditer(
        r"\b(?:[A-Z][a-z]+(?:[-'][A-Z][a-z]+)?(?:\s+[A-Z][a-z]+(?:[-'][A-Z][a-z]+)?){0,3})\b",
        prompt,
    ):
        cleaned = _clean_name_candidate(match.group(0))
        if cleaned and _looks_like_person_name(cleaned):
            candidates.append(cleaned)

    for match in re.finditer(
        r"\b(?:of|featuring|with|showing|starring|like)\s+([a-z][a-z]+(?:\s+[a-z][a-z]+){0,3})\b",
        prompt.lower(),
    ):
        cleaned = _clean_name_candidate(match.group(1).title())
        if cleaned and _looks_like_person_name(cleaned):
            candidates.append(cleaned)

    lower_prompt = prompt.lower()
    has_public_figure_context = any(keyword in lower_prompt for keyword in PUBLIC_FIGURE_KEYWORDS)

    if has_public_figure_context:
        tokens = re.findall(r"\b[A-Z][a-z]{2,}\b", prompt)
        for token in tokens:
            cleaned = _clean_name_candidate(token)
            if cleaned and _looks_like_person_name(cleaned):
                candidates.append(cleaned)

    if not candidates:
        short_words = re.findall(r"[A-Za-z][A-Za-z'’-]*", prompt)
        if 1 <= len(short_words) <= 3:
            cleaned = _clean_name_candidate(" ".join(word.title() for word in short_words))
            if cleaned and _looks_like_person_name(cleaned):
                candidates.append(cleaned)

    return dedupe_parts(candidates)


def _has_public_figure_signal(prompt: str, names: list[str]) -> bool:
    source = prompt.lower()
    return bool(names) or any(keyword in source for keyword in PUBLIC_FIGURE_KEYWORDS)


def _detect_modes(prompt: str, names: list[str]) -> list[str]:
    source = prompt.lower()
    detected = []

    for mode, keywords in MODE_KEYWORDS.items():
        if any(keyword in source for keyword in keywords):
            detected.append(mode)

    if _has_public_figure_signal(prompt, names):
        detected.append("public_figure")

    return dedupe_parts(detected)


def _get_mode_hint_parts(modes: list[str]) -> list[str]:
    parts = []

    for mode in modes:
        parts.extend(MODE_HINTS.get(mode, []))

    if not parts:
        parts.extend(MODE_HINTS["general"])
    else:
        parts.extend(
            [
                "high detail",
                "coherent background",
                "clean composition",
            ]
        )

    return dedupe_parts(parts)


def _infer_public_figure_archetype(prompt: str) -> str:
    source = prompt.lower()

    for keyword, descriptor in PUBLIC_FIGURE_CONTEXT_WORDS.items():
        if keyword in source:
            return descriptor

    return "charismatic public figure"


def _remove_named_people(prompt: str, names: list[str]) -> str:
    sanitized = prompt

    for name in sorted(names, key=len, reverse=True):
        sanitized = re.sub(re.escape(name), " ", sanitized, flags=re.IGNORECASE)

    return _normalize_prompt_text(re.sub(r"\s{2,}", " ", sanitized))


def _build_safe_public_figure_prompt(prompt: str, package: dict) -> str:
    names = package.get("named_entities", [])
    sanitized = _remove_named_people(prompt, names)
    translated = _remove_named_people(
        package.get("translated_prompt") or prompt,
        names,
    )
    modes = [mode for mode in package.get("visual_modes", []) if mode != "public_figure"]
    archetype = _infer_public_figure_archetype(prompt)

    parts = [
        translated or sanitized or archetype,
        archetype,
        "original character design",
        "not an exact real-person likeness",
    ]
    parts.extend(_get_mode_hint_parts(modes or ["general"]))

    return ", ".join(
        dedupe_parts([_normalize_prompt_text(part) for part in parts if part])
    )


def _build_local_fallback_prompt(prompt: str) -> tuple[str, dict]:
    package = build_prompt_package(prompt, fast_mode=False)
    names = _extract_likely_named_people(prompt)
    translated_prompt = _normalize_prompt_text(
        package.get("translated_prompt") or prompt
    )
    base_improved_prompt = _normalize_prompt_text(
        package.get("improved_prompt") or translated_prompt
    )
    modes = _detect_modes(prompt, names)

    parts = [translated_prompt]
    if names:
        parts.append(f"featuring {', '.join(names)}")
    parts.extend(base_improved_prompt.split(","))
    parts.extend(_get_mode_hint_parts(modes))

    if "public_figure" in modes and names:
        parts.append("preserve the named person's identity cues where allowed")

    fallback_prompt = ", ".join(
        dedupe_parts([_normalize_prompt_text(part) for part in parts if part])
    )

    package["fallback_prompt"] = fallback_prompt
    package["visual_modes"] = modes
    package["named_entities"] = names
    package["has_public_figure_signal"] = _has_public_figure_signal(prompt, names)
    package["safe_public_figure_prompt"] = _build_safe_public_figure_prompt(prompt, package)
    return fallback_prompt, package


def _prepare_prompt(prompt: str) -> tuple[str, dict]:
    cleaned_prompt = _normalize_prompt_text(prompt)
    if not cleaned_prompt:
        return cleaned_prompt, {
            "fallback_prompt": cleaned_prompt,
            "visual_modes": [],
            "named_entities": [],
            "has_public_figure_signal": False,
            "safe_public_figure_prompt": cleaned_prompt,
        }

    fallback_prompt, package = _build_local_fallback_prompt(cleaned_prompt)
    if not settings.OPENAI_API_KEY:
        return fallback_prompt, package

    detected_modes = ", ".join(package.get("visual_modes") or ["general"])
    translated_prompt = package.get("translated_prompt") or cleaned_prompt
    base_prompt = package.get("fallback_prompt") or fallback_prompt
    named_entities = package.get("named_entities") or []
    names_block = "\n".join(f"- {name}" for name in named_entities) or "(none)"

    try:
        res = client.responses.create(
            model="gpt-4.1-mini",
            input=(
                f"{PROMPT_REWRITE_INSTRUCTIONS}\n\n"
                f"Original user request:\n{cleaned_prompt}\n\n"
                f"Translated helper prompt:\n{translated_prompt}\n\n"
                f"Detected visual modes:\n{detected_modes}\n\n"
                f"Likely named public figures or celebrities:\n{names_block}\n\n"
                f"Local structured draft:\n{base_prompt}\n"
            ),
        )
        improved_prompt = _normalize_prompt_text(res.output_text)
        return improved_prompt or fallback_prompt, package
    except Exception:
        return fallback_prompt, package


def _looks_like_policy_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return any(hint in message for hint in POLICY_ERROR_HINTS)


def _looks_like_model_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return any(hint in message for hint in MODEL_ERROR_HINTS)


def _normalize_quality(value: str, default: str) -> str:
    normalized = str(value or "").strip().lower()
    if normalized in {"low", "medium", "high", "auto"}:
        return normalized
    return default


def _get_generation_quality(package: dict) -> str:
    if package.get("has_public_figure_signal"):
        return _normalize_quality(PUBLIC_FIGURE_IMAGE_QUALITY, "high")
    return _normalize_quality(GENERAL_IMAGE_QUALITY, "low")


def _get_model_candidates() -> list[str]:
    configured_model = os.getenv(IMAGE_MODEL_ENV, DEFAULT_IMAGE_MODEL)
    return dedupe_parts([configured_model, MODEL_FALLBACK_IMAGE])


def _run_image_generation(prompt: str, size: str, count: int, quality: str):
    last_exc = None

    for index, model_name in enumerate(_get_model_candidates()):
        try:
            result = client.images.generate(
                model=model_name,
                prompt=prompt,
                size=size,
                quality=quality,
                n=count,
            )
            return result, model_name
        except Exception as exc:
            last_exc = exc
            has_next_model = index < len(_get_model_candidates()) - 1
            if has_next_model and _looks_like_model_error(exc):
                continue
            raise

    raise last_exc  # pragma: no cover


def enhance_prompt(prompt: str) -> str:
    improved_prompt, _package = _prepare_prompt(prompt)
    return improved_prompt


def generate_image_with_openai(prompt: str, size="1024x1024", count=1):
    improved_prompt, package = _prepare_prompt(prompt)
    final_generation_prompt = improved_prompt
    used_public_figure_fallback = False
    image_quality = _get_generation_quality(package)

    try:
        result, image_model = _run_image_generation(
            prompt=final_generation_prompt,
            size=size,
            count=count,
            quality=image_quality,
        )
    except Exception as exc:
        safe_public_figure_prompt = package.get("safe_public_figure_prompt") or improved_prompt
        if (
            package.get("has_public_figure_signal")
            and safe_public_figure_prompt
            and safe_public_figure_prompt != improved_prompt
            and _looks_like_policy_error(exc)
        ):
            final_generation_prompt = safe_public_figure_prompt
            used_public_figure_fallback = True
            result, image_model = _run_image_generation(
                prompt=final_generation_prompt,
                size=size,
                count=count,
                quality=image_quality,
            )
        else:
            raise

    images = [img.b64_json for img in result.data]

    return {
        "original_prompt": prompt,
        "rewritten_prompt": improved_prompt,
        "final_prompt": final_generation_prompt,
        "used_public_figure_fallback": used_public_figure_fallback,
        "named_public_figures": package.get("named_entities", []),
        "image_model": image_model,
        "image_quality": image_quality,
        "images": images,
    }
