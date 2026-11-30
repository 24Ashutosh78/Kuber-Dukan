import os
from .providers.base_text_provider import BaseTextProvider
from .providers.mock_text_provider import MockTextProvider
from .providers.ollama_text_provider import OllamaTextProvider
from .providers.huggingface_text_provider import HuggingFaceTextProvider

from .providers.base_image_provider import BaseImageProvider
from .providers.mock_image_provider import MockImageProvider
from .providers.huggingface_image_provider import HuggingFaceImageProvider
from .providers.comfyui_image_provider import ComfyUIImageProvider

def get_text_provider() -> BaseTextProvider:
    """Instantiate configured text generation provider."""
    provider_type = os.getenv("TEXT_PROVIDER", "mock").lower()
    model_name = os.getenv("TEXT_MODEL", "Qwen/Qwen2.5-7B-Instruct")
    hf_token = os.getenv("HF_TOKEN")
    endpoint_url = os.getenv("HF_ENDPOINT_URL")
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    if provider_type == "ollama":
        return OllamaTextProvider(model_name=model_name, base_url=ollama_url)
    elif provider_type == "huggingface":
        return HuggingFaceTextProvider(model_name=model_name, hf_token=hf_token, endpoint_url=endpoint_url)
    return MockTextProvider(model_name=model_name)

def get_image_provider() -> BaseImageProvider:
    """Instantiate configured image generation provider."""
    provider_type = os.getenv("IMAGE_PROVIDER", "mock").lower()
    model_name = os.getenv("IMAGE_MODEL", "black-forest-labs/FLUX.1-schnell")
    hf_token = os.getenv("HF_TOKEN")
    endpoint_url = os.getenv("HF_ENDPOINT_URL")
    comfyui_url = os.getenv("COMFYUI_BASE_URL", "http://localhost:8188")

    if provider_type == "huggingface":
        return HuggingFaceImageProvider(model_name=model_name, hf_token=hf_token, endpoint_url=endpoint_url)
    elif provider_type == "comfyui":
        return ComfyUIImageProvider(model_name=model_name, base_url=comfyui_url)
    return MockImageProvider(model_name=model_name)
