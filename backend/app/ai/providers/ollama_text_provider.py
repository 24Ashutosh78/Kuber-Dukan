import json
import logging
import httpx
from typing import Any, Dict, Optional
from .base_text_provider import BaseTextProvider
from .mock_text_provider import MockTextProvider

logger = logging.getLogger(__name__)

class OllamaTextProvider(BaseTextProvider):
    """
    Local Ollama Inference Provider.
    Supports Qwen 2.5 / Qwen3 instruction models running locally via Ollama.
    Falls back gracefully to MockTextProvider if the Ollama daemon is offline.
    """

    def __init__(self, model_name: str = "qwen2.5:7b", base_url: str = "http://localhost:11434", **kwargs):
        super().__init__(model_name, **kwargs)
        self.base_url = base_url.rstrip("/")
        self.fallback = MockTextProvider(model_name=f"fallback-{model_name}")

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1500,
        **kwargs
    ) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "system": system_prompt or "You are a professional marketing copywriter. Return valid JSON only.",
            "stream": False,
            "format": "json",
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload)
                if response.status_code == 200:
                    data = response.json()
                    return data.get("response", "{}")
                logger.warning(f"[OllamaTextProvider] Ollama returned status {response.status_code}, falling back to mock")
        except Exception as exc:
            logger.warning(f"[OllamaTextProvider] Ollama unreachable ({exc}), falling back to mock generator")

        return await self.fallback.generate_text(prompt, system_prompt, temperature, max_tokens, **kwargs)

    async def check_health(self) -> Dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(f"{self.base_url}/api/tags")
                if res.status_code == 200:
                    models = [m.get("name") for m in res.json().get("models", [])]
                    return {
                        "status": "online",
                        "provider": "ollama",
                        "base_url": self.base_url,
                        "model": self.model_name,
                        "available_models": models
                    }
        except Exception as e:
            return {
                "status": "offline",
                "provider": "ollama",
                "base_url": self.base_url,
                "error": str(e),
                "fallback_active": True
            }
        return {"status": "offline", "provider": "ollama", "fallback_active": True}
