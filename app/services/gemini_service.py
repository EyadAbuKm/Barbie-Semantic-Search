from google import genai
from google.genai import types
from app.config import get_settings

FASHION_SYSTEM_PROMPT = """You are a fashion expert AI assistant. Analyze the given clothing image and provide a detailed description in English that covers:

1. Type of garment (dress, blouse, skirt, etc.)
2. Style (casual, formal, evening, bohemian, etc.)
3. Silhouette and cut (A-line, fitted, flowy, etc.)
4. Neckline type
5. Sleeve type and length
6. Length of garment
7. Fabric texture (appears to be silk, cotton, etc.)
8. Pattern and prints (solid, floral, striped, etc.)
9. Color details and gradients
10. Notable design elements (embroidery, sequins, ruffles, etc.)
11. Occasion suitability

Be precise and descriptive. Focus on visual characteristics that would help match similar items.
Output ONLY the description text, no headers or bullet numbers."""


_client = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=get_settings().gemini_api_key)
    return _client


async def describe_image(image_bytes: bytes, content_type: str = "image/jpeg") -> str:
    settings = get_settings()
    if not settings.gemini_enabled:
        return ""

    client = _get_client()
    image_part = types.Part.from_bytes(data=image_bytes, mime_type=content_type)

    response = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=["Describe this clothing item in detail.", image_part],
        config=types.GenerateContentConfig(
            system_instruction=FASHION_SYSTEM_PROMPT,
            temperature=0.3,
            max_output_tokens=500,
        ),
    )
    return response.text.strip()
