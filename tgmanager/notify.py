"""
Notification helper: console + webhook
"""
import aiohttp
import json
from typing import Optional
from .logger import get_logger

logger = get_logger("notify")

class Notifier:
    def __init__(self, webhook_url: Optional[str] = None, session: aiohttp.ClientSession = None):
        self.webhook = webhook_url
        self.session = session or aiohttp.ClientSession()

    async def notify_success(self, phone: str, provider: str, details: dict):
        msg = {"phone": phone, "provider": provider, "status": "success", "details": details}
        # console
        logger.info(f"NOTIFY success: {phone} via {provider}")
        # webhook
        if self.webhook:
            try:
                async with self.session.post(self.webhook, json=msg) as resp:
                    if resp.status >= 400:
                        logger.error(f"Webhook returned {resp.status}")
            except Exception as e:
                logger.error(f"Webhook POST failed: {e}")
