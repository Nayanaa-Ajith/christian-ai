"""
Image generation — Groq prompt refinement + Pollinations.ai (both free)
"""

from groq import Groq
from dataclasses import dataclass
from urllib.parse import quote


@dataclass
class ImageResult:
    success: bool
    url: str = ""
    refined_prompt: str = ""
    error: str = ""


STYLE_MODIFIERS = {
    "painterly": "oil painting, warm light, museum quality, detailed brushwork",
    "stained glass": "stained glass window art, vibrant jewel colors, lead lines, medieval church style, luminous",
    "icon art": "Byzantine icon art, gold leaf background, flat perspective, sacred art style",
    "realistic": "photorealistic, cinematic lighting, high detail, 8k",
    "watercolor": "soft watercolor painting, gentle washes, delicate details, ethereal light",
}


def generate_christian_image(prompt: str, style: str, api_key: str) -> ImageResult:
    refined = _refine_prompt(prompt, style, api_key)

    if refined.strip().upper() == "REJECT" or not refined.strip():
        return ImageResult(
            success=False,
            error="This image prompt cannot be generated — it may violate content policies."
        )

    style_mod = STYLE_MODIFIERS.get(style, "")
    full_prompt = f"{refined}, {style_mod}, high quality, faith-inspired"
    encoded = quote(full_prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded}?width=768&height=512&nologo=true&enhance=true"

    return ImageResult(success=True, url=url, refined_prompt=refined)


def _refine_prompt(prompt: str, style: str, api_key: str) -> str:
    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a prompt engineer for a Christian image generation system. "
                        "Refine the user's image prompt to be faith-inspired and visually beautiful. "
                        "Remove any policy-violating elements (violence, inappropriate content, hate speech). "
                        "Ensure alignment with Christian values — reverent, uplifting, non-divisive. "
                        "Keep the refined prompt under 180 characters. "
                        "If the prompt is inappropriate or anti-Christian, output exactly: REJECT\n"
                        "Output ONLY the refined prompt string. No explanation. No quotes."
                    )
                },
                {"role": "user", "content": f"Style: {style}\nPrompt: {prompt}"}
            ],
            max_tokens=120,
            temperature=0.5,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return prompt[:180].replace('"', '').replace("'", "")