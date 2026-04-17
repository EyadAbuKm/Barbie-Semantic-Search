import json
import logging

from app.services import gemini_service, clip_service, supabase_service
from app.utils.image_utils import download_image, get_image_content_type, get_file_extension

logger = logging.getLogger(__name__)


async def _safe_gemini_describe(image_bytes: bytes, content_type: str) -> str:
    """Call Gemini with a fallback to empty string if it fails (e.g. quota exceeded)."""
    try:
        return await gemini_service.describe_image(image_bytes, content_type)
    except Exception as e:
        logger.warning("Gemini description failed (will continue without it): %s", e)
        return ""


async def process_new_product(
    external_id: str,
    image_url: str,
    description: str,
    color: str,
    sizes: list[str],
) -> dict:
    """Full pipeline: download image -> Gemini describe -> CLIP embed -> store."""
    image_bytes = await download_image(image_url)
    content_type = get_image_content_type(image_bytes)

    file_ext = get_file_extension(content_type)
    supabase_image_path = await supabase_service.upload_image(
        image_bytes, content_type, file_ext
    )

    gemini_desc = await _safe_gemini_describe(image_bytes, content_type)

    combined_text = build_combined_text(description, color, sizes, gemini_desc)

    image_embedding = await clip_service.get_image_embedding(image_bytes)
    text_embedding = await clip_service.get_text_embedding(combined_text)

    await supabase_service.insert_product(
        external_id=external_id,
        original_image_url=image_url,
        supabase_image_path=supabase_image_path,
        description=description,
        color=color,
        sizes=sizes,
        gemini_description=gemini_desc,
        combined_text=combined_text,
        image_embedding=image_embedding,
        text_embedding=text_embedding,
    )

    return {
        "status": "success",
        "external_id": external_id,
        "gemini_description": gemini_desc or "(skipped - Gemini unavailable)",
    }


async def process_update_product(
    external_id: str,
    image_url: str | None,
    description: str | None,
    color: str | None,
    sizes: list[str] | None,
) -> dict:
    """Update a product, re-generating vectors if image or text changed."""
    existing = await supabase_service.get_product_by_external_id(external_id)
    if not existing:
        raise ValueError(f"Product {external_id} not found")

    final_description = description if description is not None else existing["description"]
    final_color = color if color is not None else existing["color"]
    final_sizes = sizes if sizes is not None else existing.get("sizes", [])
    if isinstance(final_sizes, str):
        final_sizes = json.loads(final_sizes)

    updates: dict = {}

    if image_url is not None:
        image_bytes = await download_image(image_url)
        content_type = get_image_content_type(image_bytes)

        if existing.get("supabase_image_path"):
            await supabase_service.delete_image(existing["supabase_image_path"])

        file_ext = get_file_extension(content_type)
        new_path = await supabase_service.upload_image(image_bytes, content_type, file_ext)

        gemini_desc = await _safe_gemini_describe(image_bytes, content_type)
        combined_text = build_combined_text(final_description, final_color, final_sizes, gemini_desc)
        image_embedding = await clip_service.get_image_embedding(image_bytes)
        text_embedding = await clip_service.get_text_embedding(combined_text)

        updates.update({
            "original_image_url": image_url,
            "supabase_image_path": new_path,
            "gemini_description": gemini_desc,
            "combined_text": combined_text,
            "image_embedding": image_embedding,
            "text_embedding": text_embedding,
        })
    else:
        if description is not None or color is not None or sizes is not None:
            gemini_desc = existing.get("gemini_description", "")
            combined_text = build_combined_text(final_description, final_color, final_sizes, gemini_desc)
            text_embedding = await clip_service.get_text_embedding(combined_text)
            updates.update({
                "combined_text": combined_text,
                "text_embedding": text_embedding,
            })

    if description is not None:
        updates["description"] = description
    if color is not None:
        updates["color"] = color
    if sizes is not None:
        updates["sizes"] = sizes

    if updates:
        await supabase_service.update_product(external_id, updates)

    return {
        "status": "success",
        "external_id": external_id,
        "gemini_description": updates.get("gemini_description", existing.get("gemini_description", "")),
    }


async def search_by_image(image_url: str, user_id: str) -> list[dict]:
    """Full search pipeline: download -> Gemini describe -> CLIP embed -> vector search."""
    image_bytes = await download_image(image_url)
    content_type = get_image_content_type(image_bytes)

    gemini_desc = await _safe_gemini_describe(image_bytes, content_type)

    image_embedding = await clip_service.get_image_embedding(image_bytes)
    text_embedding = await clip_service.get_text_embedding(gemini_desc if gemini_desc else "clothing item")

    raw_results = await supabase_service.search_similar(image_embedding, text_embedding)

    results = [
        {
            "external_id": r["product_external_id"],
            "similarity_score": round(r["combined_score"], 4),
        }
        for r in raw_results
    ]

    try:
        await supabase_service.log_search(
            user_id,
            results,
            query_image_url=str(image_url),
        )
    except Exception as e:
        logger.warning("Search log insert failed (returning results anyway): %s", e)

    return results


async def search_by_text(query: str, user_id: str) -> list[dict]:
    """CLIP text-to-image / text-to-metadata search via pgvector (same embedding space as product images)."""
    q = query.strip()
    if not q:
        return []

    text_embedding = await clip_service.get_text_embedding(q)

    # CLIP aligns text and image in one space: reuse hybrid RPC with the same query vector twice.
    raw_results = await supabase_service.search_similar(text_embedding, text_embedding)

    results = [
        {
            "external_id": r["product_external_id"],
            "similarity_score": round(r["combined_score"], 4),
        }
        for r in raw_results
    ]

    try:
        await supabase_service.log_search(user_id, results, query_text=q)
    except Exception as e:
        logger.warning("Search log insert failed (returning results anyway): %s", e)

    return results


def build_combined_text(description: str, color: str, sizes: list[str], gemini_desc: str) -> str:
    parts = []
    if description:
        parts.append(f"Description: {description}")
    if color:
        parts.append(f"Color: {color}")
    if sizes:
        parts.append(f"Available sizes: {', '.join(sizes)}")
    if gemini_desc:
        parts.append(f"Visual details: {gemini_desc}")
    joined = " | ".join(parts)
    return joined if joined.strip() else "clothing item"
