"""
Manager: coordinates providers, attempts sign-ins, logs results.
Supports batch runs (attempt N accounts in one request) and deduping numbers.
"""
import asyncio
import time
import re
from typing import List
from .providers.base import BaseProvider
from .telegram_signin import TelegramSignIn
from .storage import Storage
from .logger import get_logger
from .notify import Notifier

logger = get_logger()

class Manager:
    def __init__(self, providers: List[BaseProvider], tg_signer: TelegramSignIn, storage: Storage, notifier: Notifier = None, concurrency: int = 1, sms_wait: int = 120, max_attempts: int = 0):
        self.providers = providers
        self.tg = tg_signer
        self.storage = storage
        self.semaphore = asyncio.Semaphore(concurrency)
        self.sms_wait = sms_wait
        self.max_attempts = max_attempts or 0
        self.stats = {"attempts": 0, "success": 0, "fail": 0, "errors": []}
        self._stop = False
        self.notifier = notifier

    def extract_code(self, messages):
        for m in messages:
            text = m.get("text", "")
            match = re.search(r"\b(\d{4,6})\b", text)
            if match:
                return match.group(1)
        return None

    async def try_signin(self, provider: BaseProvider):
        async with self.semaphore:
            start = time.time()
            try:
                info = await provider.get_number()
            except Exception as e:
                logger.error(f"provider {provider.name} get_number failed: {e}")
                self.stats["errors"].append({"provider": provider.name, "error": str(e)})
                return

            phone = info.get("phone")
            number_id = info.get("id")
            await self.storage.add_number_if_not_exists(phone, provider.name, number_id=number_id, meta=info.get("meta"))
            # try to reserve; if reserved == False -> number already used or in_progress
            reserved = await self.storage.reserve_number(phone, provider.name)
            if not reserved:
                logger.info(f"Number {phone} from {provider.name} already used or in progress, releasing and skipping")
                try:
                    await provider.release_number(number_id)
                except Exception:
                    pass
                return

            self.stats["attempts"] += 1
            logger.info(f"Attempting sign-in for {phone} via {provider.name}")

            try:
                client, phone_code_hash = await self.tg.send_code_request(phone)
            except Exception as e:
                logger.error(f"send_code_request failed for {phone}: {e}")
                await provider.release_number(number_id)
                self.stats["fail"] += 1
                await self.storage.save_result(phone, provider.name, "error", reason=str(e))
                await self.storage.mark_failed(phone, provider.name, reason=str(e))
                return

            # Poll messages
            try:
                messages = await provider.get_messages(number_id, timeout=self.sms_wait)
            except Exception as e:
                logger.error(f"get_messages failed for {phone}: {e}")
                await provider.release_number(number_id)
                self.stats["fail"] += 1
                await self.storage.save_result(phone, provider.name, "error", reason=str(e))
                await self.storage.mark_failed(phone, provider.name, reason=str(e))
                return

            if not messages:
                logger.info(f"No SMS for {phone}")
                await provider.release_number(number_id)
                self.stats["fail"] += 1
                await self.storage.save_result(phone, provider.name, "timeout", reason="no_sms")
                await self.storage.mark_failed(phone, provider.name, reason="no_sms")
                return

            code = self.extract_code(messages)
            if not code:
                logger.info(f"Code not found in messages for {phone}")
                await provider.release_number(number_id)
                self.stats["fail"] += 1
                await self.storage.save_result(phone, provider.name, "error", reason="no_code")
                await self.storage.mark_failed(phone, provider.name, reason="no_code")
                return

            try:
                res = await self.tg.sign_in_with_code(client, phone, phone_code_hash, code)
                self.stats["success"] += 1
                logger.info(f"Success for {phone}")
                await self.storage.save_result(phone, provider.name, "success", details={"user": str(res)})
                await self.storage.mark_used(phone, provider.name)
                # notify
                if self.notifier:
                    await self.notifier.notify_success(phone, provider.name, res)
            except Exception as e:
                logger.error(f"sign in error for {phone}: {e}")
                await provider.release_number(number_id)
                self.stats["fail"] += 1
                await self.storage.save_result(phone, provider.name, "error", reason=str(e))
                await self.storage.mark_failed(phone, provider.name, reason=str(e))
            finally:
                elapsed = time.time() - start
                logger.info(f"Finished attempt for {phone} in {elapsed:.1f}s")

    async def run(self):
        logger.info("Manager started batch run")
        attempts = 0
        provider_count = len(self.providers)
        if provider_count == 0:
            logger.error("No providers configured")
            return

        idx = 0
        # run until we attempted max_attempts numbers
        while not self._stop:
            if self.max_attempts and attempts >= self.max_attempts:
                logger.info("Reached max_attempts, stopping")
                break

            provider = self.providers[idx % provider_count]
            # launch try_signin but don't block full loop; concurrency controlled by semaphore
            asyncio.create_task(self.try_signin(provider))
            attempts += 1
            idx += 1
            await asyncio.sleep(0.1)

        # Wait for currently running tasks to finish (semaphore hack)
        # Acquire concurrency times to ensure all slots are free
        # This is a simple way to await currently running workers
        conc = self.semaphore._value
        for _ in range(conc):
            await self.semaphore.acquire()
        # release them back
        for _ in range(conc):
            self.semaphore.release()

        # final report
        stats = await self.storage.get_stats()
        logger.info("Run finished")
        logger.info(f"Attempts: {self.stats['attempts']}, Success: {self.stats['success']}, Fail: {self.stats['fail']}")
        logger.info(f"DB stats: {stats}")
