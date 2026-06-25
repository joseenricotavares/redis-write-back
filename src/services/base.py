from abc import ABC, abstractmethod
from typing import Any

class DomainService(ABC):
    @abstractmethod
    def execute(self, operation: str, payload: dict[str, Any]) -> None:
        pass