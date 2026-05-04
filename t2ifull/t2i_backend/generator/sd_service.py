# generator/openai_image_service.py

import base64
from openai import OpenAI
from django.conf import settings

client = OpenAI(api_key=settings.OPENAI_API_KEY)


def generate_image_with_openai(prompt: str, size: str = "1024x1024"):
    result = client.images.generate(
        model="gpt-image-1",
        prompt=prompt,
        size=size,
        quality="low",
        n=1,
    )

    image_base64 = result.data[0].b64_json

    return {
        "prompt": prompt,
        "image": image_base64
    }