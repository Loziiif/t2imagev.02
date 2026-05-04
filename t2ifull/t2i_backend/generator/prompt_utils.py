import re

NEGATIVE_DEFAULT = (
    "blurry, low quality, distorted face, bad anatomy, extra fingers, bad hands, "
    "unreadable text, watermark, logo, cartoon, painting, fake, oversaturated"
)

PROMPT_BOOSTERS = {
    "general": [
        "ultra realistic",
        "highly detailed",
        "sharp focus",
        "professional photography",
        "cinematic lighting",
    ],
    "poster": [
        "professional concert poster design",
        "vertical poster layout",
        "clean composition",
        "centered layout",
        "space for bold title text at top",
        "space for event details at bottom",
        "dramatic atmosphere",
        "vibrant colors",
    ],
    "portrait": [
        "realistic skin texture",
        "natural facial features",
        "depth of field",
        "DSLR photo",
    ],
    "concert": [
        "colorful stage lights",
        "smoke effects",
        "confetti",
        "massive crowd",
        "live performance energy",
    ],
    "nature": [
        "dramatic sky",
        "golden hour lighting",
        "natural scenery",
        "epic composition",
    ],
}

MN_TO_EN_MAP = {
    "монгол эмэгтэй": "a beautiful Mongolian woman",
    "монгол эрэгтэй": "a Mongolian man",
    "эмэгтэй": "a woman",
    "эрэгтэй": "a man",
    "хоёр эрэгтэй дуучин": "two male singers",
    "дуучин": "a singer",
    "хамтлаг": "a live band",
    "тайз": "a concert stage",
    "концерт": "a live concert",
    "олон хүн": "a massive crowd",
    "хүмүүс": "a crowd",
    "гэрэлтэй тайз": "a brightly lit concert stage",
    "гэрэл": "stage lights",
    "утаа": "smoke effects",
    "салхинд хийсэх": "flowing in the wind",
    "урт хар үс": "long black hair",
    "уулын орой": "top of a mountain",
    "уул": "mountain",
    "тэнгэр": "sky",
    "байгаль": "nature",
    "постер": "poster",
    "өнгөөлөг": "vibrant colors",
    "маш бодит": "ultra realistic",
    "бодит": "realistic",
    "гоё дизайн": "professional design",
    "кино мэт": "cinematic",
    "өндөр чанартай": "highly detailed",
    "зураг": "photo",
}


def clean_text(text: str) -> str:
    text = str(text).lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def dedupe_parts(parts: list[str]) -> list[str]:
    seen = set()
    result = []

    for part in parts:
        p = str(part).strip().strip(",")
        if p and p not in seen:
            result.append(p)
            seen.add(p)

    return result


def translate_mn_to_en(text: str) -> str:
    source = clean_text(text)
    found = []

    for mn, en in MN_TO_EN_MAP.items():
        if mn in source:
            found.append(en)

    if "вандебо" in source or "vandebo" in source:
        found.append("VANDEBO")
    if "10 жилийн ой" in source or "10 жилийн ойн" in source:
        found.append("10th anniversary")
    if "5 сарын 22" in source:
        found.append("May 22")
    if "social pay park" in source:
        found.append("Social Pay Park")

    if not found:
        found.append(source)

    return ", ".join(dedupe_parts(found))


def detect_prompt_type(text: str) -> dict:
    source = clean_text(text)

    return {
        "is_poster": any(word in source for word in ["постер", "poster", "зар", "advertisement"]),
        "is_portrait": any(word in source for word in ["эмэгтэй", "эрэгтэй", "хүн", "дуучин", "царай"]),
        "is_concert": any(word in source for word in ["концерт", "тайз", "дуучин", "хамтлаг", "вандебо", "vandebo"]),
        "is_nature": any(word in source for word in ["уул", "тэнгэр", "байгаль", "салхи"]),
    }


def add_prompt_booster(base_prompt: str, flags: dict) -> str:
    parts = [base_prompt]
    parts.extend(PROMPT_BOOSTERS["general"])

    if flags.get("is_poster"):
        parts.extend(PROMPT_BOOSTERS["poster"])
    if flags.get("is_portrait"):
        parts.extend(PROMPT_BOOSTERS["portrait"])
    if flags.get("is_concert"):
        parts.extend(PROMPT_BOOSTERS["concert"])
    if flags.get("is_nature"):
        parts.extend(PROMPT_BOOSTERS["nature"])

    return ", ".join(dedupe_parts(parts))


def get_recommended_size(flags: dict, fast_mode: bool = True) -> dict:
    if fast_mode:
        if flags.get("is_poster"):
            return {"width": 512, "height": 768}
        if flags.get("is_portrait"):
            return {"width": 512, "height": 768}
        return {"width": 512, "height": 512}

    if flags.get("is_poster"):
        return {"width": 768, "height": 1152}
    if flags.get("is_portrait"):
        return {"width": 768, "height": 1024}
    return {"width": 768, "height": 768}


def get_recommended_settings(flags: dict, fast_mode: bool = True) -> dict:
    if fast_mode:
        if flags.get("is_poster") or flags.get("is_concert"):
            return {
                "num_inference_steps": 14,
                "guidance_scale": 4.5
            }
        if flags.get("is_portrait"):
            return {
                "num_inference_steps": 12,
                "guidance_scale": 4.5
            }
        return {
            "num_inference_steps": 10,
            "guidance_scale": 4.0
        }

    if flags.get("is_poster") or flags.get("is_concert"):
        return {
            "num_inference_steps": 26,
            "guidance_scale": 5.5
        }
    if flags.get("is_portrait"):
        return {
            "num_inference_steps": 24,
            "guidance_scale": 5.0
        }
    return {
        "num_inference_steps": 20,
        "guidance_scale": 4.5
    }


def build_prompt_package(user_text: str, fast_mode: bool = True) -> dict:
    translated = translate_mn_to_en(user_text)
    flags = detect_prompt_type(user_text)
    improved_prompt = add_prompt_booster(translated, flags)

    return {
        "original_text": user_text,
        "translated_prompt": translated,
        "improved_prompt": improved_prompt,
        "negative_prompt": NEGATIVE_DEFAULT,
        "recommended_size": get_recommended_size(flags, fast_mode=fast_mode),
        "recommended_settings": get_recommended_settings(flags, fast_mode=fast_mode),
        "detected_type": flags,
        "fast_mode": fast_mode,
    }