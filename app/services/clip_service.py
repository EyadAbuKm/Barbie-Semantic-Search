import threading

import numpy as np

import torch

from io import BytesIO

from PIL import Image

from transformers import CLIPModel, CLIPProcessor



from app.config import get_settings



_model: CLIPModel | None = None

_processor: CLIPProcessor | None = None

_load_lock = threading.Lock()



MODEL_NAME = "openai/clip-vit-large-patch14"





def _output_to_hidden_tensor(obj: object) -> torch.Tensor:

    """HF may return a Tensor or a ModelOutput (e.g. BaseModelOutputWithPooling)."""

    if isinstance(obj, torch.Tensor):

        return obj

    if hasattr(obj, "pooler_output") and getattr(obj, "pooler_output", None) is not None:

        return obj.pooler_output

    if hasattr(obj, "last_hidden_state"):

        hs = obj.last_hidden_state

        if hs.dim() == 3:

            return hs[:, 0, :]

        return hs

    raise TypeError(f"Cannot read CLIP features from {type(obj).__name__}")





def _to_projected_embedding(model: CLIPModel, raw: object, *, image: bool) -> torch.Tensor:

    """Normalize get_*_features return value to a (batch, clip_dim) float tensor."""

    expected = get_settings().clip_dimension

    proj_dim = model.config.projection_dim

    embed_dim = (

        model.config.vision_config.hidden_size

        if image

        else model.config.text_config.hidden_size

    )

    if isinstance(raw, torch.Tensor):

        out = raw.float()

        if out.shape[-1] == expected:

            return out

    pooler = getattr(raw, "pooler_output", None)

    if pooler is not None and isinstance(pooler, torch.Tensor) and pooler.shape[-1] == proj_dim:

        return pooler.float()

    hidden = _output_to_hidden_tensor(raw).float()

    if hidden.shape[-1] == proj_dim:

        return hidden

    if hidden.shape[-1] != embed_dim:

        raise ValueError(

            f"Unexpected CLIP hidden width {hidden.shape[-1]}; "

            f"expected {proj_dim} (projected) or {embed_dim} (encoder)."

        )

    proj = model.visual_projection if image else model.text_projection

    return proj(hidden).float()





def _features_to_dim_vector(features: torch.Tensor) -> np.ndarray:

    """Reduce CLIP features to shape (clip_dim,) — handles (B,D), (B,S,D), or flat mistakes."""

    expected = get_settings().clip_dimension

    t = features.detach().float().cpu()

    if t.dim() == 1:

        vec = t

    elif t.dim() == 2:

        vec = t[0]

    elif t.dim() == 3:

        vec = t.mean(dim=1)[0]

    else:

        raise ValueError(f"Unexpected CLIP feature shape {tuple(t.shape)}")



    if vec.numel() == expected:

        return vec.numpy().astype(np.float32)



    flat = vec.reshape(-1)

    if flat.numel() % expected != 0 or flat.numel() == 0:

        raise ValueError(

            f"CLIP embedding length {flat.numel()} is not a multiple of clip_dimension={expected}"

        )

    return flat.reshape(-1, expected).mean(dim=0).numpy().astype(np.float32)





def _load_model():

    global _model, _processor

    with _load_lock:

        if _model is not None:

            return

        token = get_settings().huggingface_api_key or None

        hf_kw: dict = {"token": token} if token else {}

        _processor = CLIPProcessor.from_pretrained(MODEL_NAME, **hf_kw)

        _model = CLIPModel.from_pretrained(MODEL_NAME, **hf_kw)

        _model.eval()





async def get_image_embedding(image_bytes: bytes) -> list[float]:

    """Generate a CLIP ViT-L/14 image embedding (768D)."""

    _load_model()

    assert _model is not None

    image = Image.open(BytesIO(image_bytes)).convert("RGB")

    inputs = _processor(images=image, return_tensors="pt")

    with torch.no_grad():

        raw = _model.get_image_features(pixel_values=inputs["pixel_values"])

        features = _to_projected_embedding(_model, raw, image=True)

    return _normalize(_features_to_dim_vector(features))





async def get_text_embedding(text: str) -> list[float]:

    """Generate a CLIP ViT-L/14 text embedding (768D)."""

    _load_model()

    assert _model is not None

    inputs = _processor(text=[text], return_tensors="pt", padding=True, truncation=True)

    with torch.no_grad():

        text_kw: dict = {"input_ids": inputs["input_ids"]}

        if inputs.get("attention_mask") is not None:

            text_kw["attention_mask"] = inputs["attention_mask"]

        raw = _model.get_text_features(**text_kw)

        features = _to_projected_embedding(_model, raw, image=False)

    return _normalize(_features_to_dim_vector(features))





def _normalize(vector: np.ndarray) -> list[float]:

    arr = np.asarray(vector, dtype=np.float32).ravel()

    norm = np.linalg.norm(arr)

    if norm == 0:

        return arr.tolist()

    return (arr / norm).tolist()


