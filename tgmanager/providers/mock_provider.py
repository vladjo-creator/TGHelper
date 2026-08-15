"""
Mock provider — полезен для тестирования без внешних API.
Поставляет статический список номеров и может эмулировать приход SMS.
"""
import asyncio
import time
from typing import Optional, List, Dict
from .base import BaseProvider

class MockProvider(BaseProvider):
    name = "mock"

    def __init__(self, numbers=None, delay_seconds: int = 2):
        self._numbers = list(numbers or [])
        self._delay = delay_seconds
        self._issued = {}

    async def get_number(self):
        if not self._numbers:
            raise Exception("No numbers available in mock provider")
        phone = self._numbers.pop(0)
        number_id = f"mock-{int(time.time()*1000)}"
        # simulate provider meta
        self._issued[number_id] = {"phone": phone, "issued_at": time.time(), "messages": []}
        # simulate that SMS will arrive after a short delay (for testing)
        asyncio.create_task(self._simulate_incoming_sms(number_id, phone))
        return {"phone": phone, "id": number_id, "meta": {}}

    async def _simulate_incoming_sms(self, number_id, phone):
        await asyncio.sleep(self._delay)
        # create a fake Telegram code message
        self._issued[number_id]["messages"].append({"text": f"Your Telegram code: 12345", "from": "Telegram", "ts": time.time()})

    async def get_messages(self, number_id: str, timeout: int = 120) -> Optional[List[Dict]]:
        deadline = asyncio.get_event_loop().time() + timeout
        while asyncio.get_event_loop().time() < deadline:
            info = self._issued.get(number_id)
            if not info:
                return None
            if info.get("messages"):
                return info.get("messages")
            await asyncio.sleep(1)
        return None

    async def release_number(self, number_id: str) -> None:
        self._issued.pop(number_id, None)
