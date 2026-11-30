import logging
import httpx
from typing import Any, Dict, Optional
from .base_image_provider import BaseImageProvider
from .mock_image_provider import MockImageProvider

logger = logging.getLogger(__name__)

class HuggingFaceImageProvider(BaseImageProvider):
    """
    Hugging Face Diffusion Provider.
    Supports FLUX.1-schnell or SDXL inference endpoints.
    Falls back gracefully to MockImageProvider if token or endpoint is unavailable.
    """

    def __init__(
        self,
        model_name: str = "black-forest-labs/FLUX.1-schnell",
        hf_token: Optional[str] = None,
        endpoint_url: Optional[str] = None,
        **kwargs
    ):
        super().__init__(model_name, **kwargs)
        self.hf_token = hf_token
        self.endpoint_url = endpoint_url or f"https://api-inference.huggingface.co/models/{model_name}"
        self.fallback = MockImageProvider(model_name=f"fallback-{model_name}")

    async def generate_background(
        self,
        prompt: str,
        festival: str = "Diwali",
        style: str = "Premium festive",
        width: int = 1080,
        height: int = 1080,
        **kwargs
    ) -> bytes:
        if not self.hf_token:
            logger.info("[HuggingFaceImageProvider] No HF_TOKEN provided; using mock festive generator")
            return await self.fallback.generate_background(prompt, festival, style, width, height, **kwargs)

        headers = {
            "Authorization": f"Bearer {self.hf_token}",
            "Content-Type": "application/json",
            "Accept": "image/png"
        }

        # Optimized background prompt reserving center/top space for typography
        background_prompt = (
            f"Professional festive advertising background for {festival}, {style} style. "
            f"{prompt}. Warm golden glow, ambient lighting, bokeh lights, clean space for text placement, "
            f"commercial studio photography, high dynamic range, 8k resolution, no text, no watermark."
        )

        payload = {
            "inputs": background_prompt,
            "parameters": {
                "width": min(width, 1024),
                "height": min(height, 1024),
                "num_inference_steps": 4 if "schnell" in self.model_name.lower() else 25
            }
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                res = await client.post(self.endpoint_url, headers=headers, json=payload)
                if res.status_code == 200 and len(res.content) > 1000:
                    return res.content
                logger.warning(f"[HuggingFaceImageProvider] HF Image API returned status {res.status_code}, using mock")
        except Exception as exc:
            logger.warning(f"[HuggingFaceImageProvider] HF Image generation error ({exc}), using mock")

        return await self.fallback.generate_background(prompt, festival, style, width, height, **kwargs)

    async def check_health(self) -> Dict[str, Any]:
        has_token = bool(self.hf_token)
        return {
            "status": "configured" if has_token else "mock_fallback_active",
            "provider": "huggingface",
            "model": self.model_name,
            "has_token": has_token
        }
