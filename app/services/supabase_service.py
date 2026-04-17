import uuid
from supabase import create_client, Client
from app.config import get_settings

_client: Client | None = None


def _pgvector_literal(values: list[float]) -> str:
    """Format for PostgREST `vector` columns — JSON arrays are rejected as invalid (22P02)."""
    return "[" + ",".join(str(float(x)) for x in values) + "]"


def _prepare_product_row(row: dict) -> dict:
    """Copy row with list embeddings converted to pgvector text literals."""
    out = dict(row)
    for key in ("image_embedding", "text_embedding"):
        v = out.get(key)
        if isinstance(v, list):
            out[key] = _pgvector_literal(v)
    return out


def _get_client() -> Client:
    global _client
    if _client is None:
        settings = get_settings()
        _client = create_client(settings.supabase_url, settings.supabase_key)
    return _client


# --------------- Storage ---------------

async def upload_image(image_bytes: bytes, content_type: str, file_extension: str) -> str:
    """Upload image to Supabase Storage and return the path."""
    client = _get_client()
    settings = get_settings()
    file_name = f"{uuid.uuid4()}{file_extension}"
    file_path = f"products/{file_name}"

    client.storage.from_(settings.supabase_bucket).upload(
        path=file_path,
        file=image_bytes,
        file_options={"content-type": content_type},
    )
    return file_path


async def delete_image(file_path: str) -> None:
    """Delete image from Supabase Storage."""
    client = _get_client()
    settings = get_settings()
    client.storage.from_(settings.supabase_bucket).remove([file_path])


# --------------- Products ---------------

async def insert_product(
    external_id: str,
    original_image_url: str,
    supabase_image_path: str,
    description: str,
    color: str,
    sizes: list[str],
    gemini_description: str,
    combined_text: str,
    image_embedding: list[float],
    text_embedding: list[float],
) -> dict:
    """Insert a new product record."""
    client = _get_client()
    data = {
        "external_id": external_id,
        "original_image_url": original_image_url,
        "supabase_image_path": supabase_image_path,
        "description": description,
        "color": color,
        "sizes": sizes,
        "gemini_description": gemini_description,
        "combined_text": combined_text,
        "image_embedding": _pgvector_literal(image_embedding),
        "text_embedding": _pgvector_literal(text_embedding),
    }
    result = client.table("products").insert(data).execute()
    return result.data[0] if result.data else {}


async def get_product_by_external_id(external_id: str) -> dict | None:
    """Fetch a product by its external_id."""
    client = _get_client()
    result = (
        client.table("products")
        .select("*")
        .eq("external_id", external_id)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


async def update_product(
    external_id: str,
    updates: dict,
) -> dict:
    """Update a product record."""
    client = _get_client()
    payload = _prepare_product_row(updates)
    result = (
        client.table("products")
        .update(payload)
        .eq("external_id", external_id)
        .execute()
    )
    return result.data[0] if result.data else {}


async def delete_product(external_id: str) -> bool:
    """Delete a product by external_id. Returns True if deleted."""
    client = _get_client()
    product = await get_product_by_external_id(external_id)
    if not product:
        return False

    if product.get("supabase_image_path"):
        await delete_image(product["supabase_image_path"])

    client.table("products").delete().eq("external_id", external_id).execute()
    return True


# --------------- Search ---------------

async def search_similar(
    image_embedding: list[float],
    text_embedding: list[float],
) -> list[dict]:
    """Call the search_similar_products RPC function."""
    client = _get_client()
    settings = get_settings()

    result = client.rpc(
        "search_similar_products",
        {
            "query_image_embedding": _pgvector_literal(image_embedding),
            "query_text_embedding": _pgvector_literal(text_embedding),
            "image_weight": settings.image_weight,
            "text_weight": settings.text_weight,
            "image_threshold": settings.image_similarity_threshold,
            "text_threshold": settings.text_similarity_threshold,
            "match_count": 5,
        },
    ).execute()

    return result.data if result.data else []


# --------------- Search Logs ---------------

async def log_search(
    user_id: str,
    results: list[dict],
    *,
    query_image_url: str | None = None,
    query_text: str | None = None,
) -> None:
    """Log a search query for analytics (image URL and/or CLIP text query)."""
    client = _get_client()
    row: dict = {"user_id": user_id, "results": results}
    if query_image_url is not None:
        row["query_image_url"] = query_image_url
    if query_text is not None:
        row["query_text"] = query_text
    client.table("search_logs").insert(row).execute()
