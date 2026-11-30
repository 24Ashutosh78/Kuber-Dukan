from abc import ABC, abstractmethod
from typing import Any, Dict

class BaseImageProvider(ABC):
    """Abstract Base Class for Festival Background Image Generation Providers."""

    def __init__(self, model_name: str, **kwargs):
        self.model_name = model_name
        self.kwargs = kwargs

    @abstractmethod
    async def generate_background(
        self,
        prompt: str,
        festival: str = "Diwali",
        style: str = "Premium festive",
        width: int = 1080,
        height: int = 1080,
        **kwargs
    ) -> bytes:
        """Generate festival background image returning PNG or JPEG bytes."""
        pass

    @abstractmethod
    async def check_health(self) -> Dict[str, Any]:
        """Verify image provider availability and configuration."""
        pass
