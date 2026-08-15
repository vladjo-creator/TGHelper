"""
Generic web-scraper provider template for visual SMS services.
This provider is configurable via constructor parameters: endpoints and selectors.
Use with caution: web pages change frequently.
"""
import aiohttp
import asyncio
import re
from typing import Optional, List, Dict
from .base import BaseProvider, ProviderError

class WebScraperProvider(BaseProvider):
    name = "web_scraper"

    def __init__(self, list_url: str, number_css: Optional[str] = None, messages_url_template: str = None, message_css: Optional[str] = None, poll_interval: int = 3, session: aiohttp.ClientSession = None):
        """
        list_url: URL that shows available numbers (or specific number page)
        number_css: optional CSS selector to extract phone or an index into the page
        messages_url_template: URL template to poll messages, e.g. "https://site/messages/{number_id}"
        message_css: CSS selector to extract message text from message page
        """
        self.list_url = list_url
        self.number_css = number_css
        self.messages_url_template = messages_url_template
        self.message_css = message_css
        self.session = session or aiohttp.ClientSession()
        self.poll_interval = poll_interval

    async def get_number(self):
        # Basic implementation: fetch list_url and try to extract first phone using regex or provided selector
        async with self.session.get(self.list_url) as r:
            if r.status != 200:
                raise ProviderError(f"list_url fetch failed: {r.status}")
            text = await r.text()

        # try to extract phone by regex
        m = re.search(r"\+?\d{7,15}", text)
        if m:
            phone = m.group(0)
            number_id = phone
            return {"phone": phone, "id": number_id, "meta": {"source": self.list_url}}
        raise ProviderError("No phone found on page")

    async def get_messages(self, number_id: str, timeout: int = 120) -> Optional[List[Dict]]:
        deadline = asyncio.get_event_loop().time() + timeout
        while asyncio.get_event_loop().time() < deadline:
            if self.messages_url_template:
                url = self.messages_url_template.format(number_id=number_id, phone=number_id)
                async with self.session.get(url) as r:
                    if r.status != 200:
                        await asyncio.sleep(self.poll_interval)
                        continue
                    text = await r.text()
                    # quick regex-based extraction of potential codes/messages
                    codes = re.findall(r"[A-Za-zА-Яа-я0-9\s:,-]{10,200}", text)
                    messages = []
                    for c in codes:
                        messages.append({"text": c})
                    if messages:
                        return messages
            else:
                # fallback: try re-requesting the list page and look for message-like fragments
                async with self.session.get(self.list_url) as r:
                    if r.status == 200:
                        text = await r.text()
                        if "Telegram" in text or re.search(r"\b\d{4,6}\b", text):
                            # wrap as message
                            return [{"text": text}]
            await asyncio.sleep(self.poll_interval)
        return None

    async def release_number(self, number_id: str) -> None:
        # nothing to do for visual providers in general
        return
