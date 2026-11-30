import json
import logging
import httpx
from typing import Any, Dict, Optional
from .base_text_provider import BaseTextProvider
from .mock_text_provider import MockTextProvider

logger = logging.getLogger(__name__)

class HuggingFaceTextProvider(BaseTextProvider):
    """
    Hugging Face-compatible Inference Endpoint Provider.
    Supports Qwen 2.5 / Qwen3 instruction-tuned open-source models.
    Falls back gracefully to MockTextProvider if credentials or endpoint are offline.
    """

    def __init__(
        self,
        model_name: str = "Qwen/Qwen2.5-7B-Instruct",
        hf_token: Optional[str] = None,
        endpoint_url: Optional[str] = None,
        **kwargs
    ):
        super().__init__(model_name, **kwargs)
        self.hf_token = hf_token
        self.endpoint_url = endpoint_url or f"https://api-inference.huggingface.co/models/{model_name}"
        self.fallback = MockTextProvider(model_name=f"fallback-{model_name}")

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1500,
        **kwargs
    ) -> str:
        if not self.hf_token:
            logger.info("[HuggingFaceTextProvider] No HF_TOKEN provided, utilizing zero-cost mock provider")
            return await self.fallback.generate_text(prompt, system_prompt, temperature, max_tokens, **kwargs)

        headers = {
            "Authorization": f"Bearer {self.hf_token}",
            "Content-Type": "application/json"
        }

        full_prompt = f"<|im_start|>system\n{system_prompt or 'You are an expert marketing strategist. Output valid JSON only.'}<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"

        payload = {
            "inputs": full_prompt,
            "parameters": {
                "max_new_tokens": max_tokens,
                "temperature": temperature,
                "return_full_text": False
            }
        }

        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                res = await client.post(self.endpoint_url, headers=headers, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    if isinstance(data, list) and len(data) > 0:
                        text = data[0].get("generated_text", "")
                        return text
                logger.warning(f"[HuggingFaceTextProvider] HF endpoint returned status {res.status_code}, falling back")
        except Exception as exc:
            logger.warning(f"[HuggingFaceTextProvider] Error contacting HF endpoint ({exc}), falling back to mock")

        return await self.fallback.generate_text(prompt, system_prompt, temperature, max_tokens, **kwargs)

    async def check_health(self) -> Dict[str, Any]:
        has_token = bool(self.hf_token)
        return {
            "status": "configured" if has_token else "mock_fallback_active",
            "provider": "huggingface",
            "model": self.model_name,
            "endpoint_url": self.endpoint_url,
            "has_token": has_token
        }
