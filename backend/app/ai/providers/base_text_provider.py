from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

class BaseTextProvider(ABC):
    """Abstract Base Class for Text Generation Providers (Qwen, Ollama, HuggingFace, Mock)."""

    def __init__(self, model_name: str, **kwargs):
        self.model_name = model_name
        self.kwargs = kwargs

    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1500,
        **kwargs
    ) -> str:
        """Generate response text from prompt."""
        pass

    @abstractmethod
    async def check_health(self) -> Dict[str, Any]:
        """Verify provider availability and configuration."""
        pass
