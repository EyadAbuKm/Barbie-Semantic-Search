from pydantic import BaseModel, HttpUrl


class ProductCreate(BaseModel):
    external_id: str
    image_url: HttpUrl
    description: str
    color: str
    sizes: list[str]


class ProductUpdate(BaseModel):
    image_url: HttpUrl | None = None
    description: str | None = None
    color: str | None = None
    sizes: list[str] | None = None


class ProductResponse(BaseModel):
    status: str = "success"
    external_id: str
    gemini_description: str


class SearchRequest(BaseModel):
    image_url: HttpUrl
    user_id: str


class TextSearchRequest(BaseModel):
    """Natural-language product search using CLIP (same vector space as indexed images)."""

    query: str
    user_id: str


class SearchResult(BaseModel):
    external_id: str
    similarity_score: float


class SearchResponse(BaseModel):
    status: str = "success"
    results: list[SearchResult]


class DeleteResponse(BaseModel):
    status: str = "success"
    message: str
