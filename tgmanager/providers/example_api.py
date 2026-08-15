"""
Example provider skeleton for an HTTP-based SMS API.
This is a template — adapt to real provider docs.
"""
import aiohttp
import asyncio
from typing import Optional, List, Dict
from .base import BaseProvider, ProviderError

class ExampleApiProvider(BaseProvider):
    name = "example_api"

    def __init__(self, api_key: str, base_url: str, session: aiohttp.ClientSession = None):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.session = session or aiohttp.ClientSession()

    async def get_number(self):
        url = f"{self.base_url}/get_number"
        payload = {"api_key": self.api_key}
        async with self.session.post(url, json=payload) as resp:
            if resp.status != 200:
                raise ProviderError(f"get_number failed: {resp.status}")
            data = await resp.json()
            # adapt keys according to API
            return {"phone": data["phone"], "id": data["id"], "meta": data}

    async def get_messages(self, number_id: str, timeout: int = 120) -> Optional[List[Dict]]:
        deadline = asyncio.get_event_loop().time() + timeout
        while asyncio.get_event_loop().time() < deadline:
            url = f"{self.base_url}/messages/{number_id}"
            params = {"api_key": self.api_key}
            async with self.session.get(url, params=params) as resp:
                if resp.status != 200:
                    await asyncio.sleep(2)
                    continue
                data = await resp.json()
                msgs = data.get("messages") or []
                if msgs:
                    return msgs
            await asyncio.sleep(2)
        return None

    async def release_number(self, number_id: str) -> None:
        url = f"{self.base_url}/release/{number_id}"
        payload = {"api_key": self.api_key}
        await self.session.post(url, json=payload)
