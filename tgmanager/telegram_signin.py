"""
Telegram sign-in wrapper. Falls back to a mock signer when Telethon isn't configured.
"""
import asyncio
from typing import Tuple, Optional

try:
    from telethon import TelegramClient, errors
    has_telethon = True
except Exception:
    has_telethon = False

class MockTelegramSignIn:
    """Простой mock: send_code_request возвращает (None, phone_code_hash) и sign_in_with_code возвращает a fake user."""
    def __init__(self):
        pass

    async def send_code_request(self, phone: str) -> Tuple[Optional[object], str]:
        # return a fake client (None) and a fake phone_code_hash
        await asyncio.sleep(0.1)
        return None, "mock_hash"

    async def sign_in_with_code(self, client, phone: str, phone_code_hash: str, code: str):
        await asyncio.sleep(0.1)
        if code == "12345":
            return {"phone": phone, "status": "ok", "id": f"user_{phone}"}
        raise Exception("Invalid code")

class TelegramSignIn:
    def __init__(self, api_id: int, api_hash: str, session_name: str = None):
        if not has_telethon:
            raise RuntimeError("telethon is not installed or failed to import")
        self.api_id = api_id
        self.api_hash = api_hash
        self.session_name = session_name or ":memory:"

    async def send_code_request(self, phone: str):
        client = TelegramClient(self.session_name, self.api_id, self.api_hash)
        await client.connect()
        try:
            sent = await client.send_code_request(phone)
            return client, sent.phone_code_hash
        except Exception:
            await client.disconnect()
            raise

    async def sign_in_with_code(self, client, phone: str, phone_code_hash: str, code: str):
        try:
            res = await client.sign_in(phone=phone, code=code, phone_code_hash=phone_code_hash)
            return res
        finally:
            await client.disconnect()
