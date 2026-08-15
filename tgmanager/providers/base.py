"""
Base interfaces for number providers
"""
import abc
from typing import Optional, Dict, List

class ProviderError(Exception):
    pass

class BaseProvider(abc.ABC):
    name: str = "base"

    @abc.abstractmethod
    async def get_number(self) -> Dict:
        """
        Получить номер у провайдера.
        Возвращает словарь: {"phone": "+71234567890", "id": "provider-specific-id", "meta": {...}}
        """
        raise NotImplementedError

    @abc.abstractmethod
    async def get_messages(self, number_id: str, timeout: int = 120) -> Optional[List[Dict]]:
        """
        Ожидать сообщения для указанного number_id до timeout секунд.
        Возвращает список сообщений в формате {"text": "...", "from": "...", "ts": ...} или пустой список / None.
        """
        raise NotImplementedError

    @abc.abstractmethod
    async def release_number(self, number_id: str) -> None:
        """Освободить или пометить номер как использованный/заблокированный."""
        raise NotImplementedError
