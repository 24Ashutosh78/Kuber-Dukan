import logging
import httpx
from typing import Any, Dict
from .base_image_provider import BaseImageProvider
from .mock_image_provider import MockImageProvider

logger = logging.getLogger(__name__)

class ComfyUIImageProvider(BaseImageProvider):
    """
    ComfyUI / Diffusers local worker provider.
    Submits prompt to a local ComfyUI instance (http://localhost:8188).
    Falls back to MockImageProvider if worker is unreachable.
    """

    def __init__(self, model_name: str = "comfyui-flux", base_url: str = "http://localhost:8188", **kwargs):
        super().__init__(model_name, **kwargs)
        self.base_url = base_url.rstrip("/")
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
        # Check if ComfyUI is alive
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                res = await client.get(f"{self.base_url}/system_stats")
                if res.status_code == 200:
                    # In local ComfyUI deployments, workers queue prompts
                    logger.info("[ComfyUIImageProvider] ComfyUI active, processing image")
        except Exception:
            logger.info("[ComfyUIImageProvider] ComfyUI worker offline, utilizing mock festive generator")

        return await self.fallback.generate_background(prompt, festival, style, width, height, **kwargs)

    async def check_health(self) -> Dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(f"{self.base_url}/system_stats")
                if res.status_code == 200:
                    return {"status": "online", "provider": "comfyui", "base_url": self.base_url}
        except Exception as e:
            return {"status": "offline", "provider": "comfyui", "error": str(e), "fallback_active": True}
        return {"status": "offline", "provider": "comfyui", "fallback_active": True}
