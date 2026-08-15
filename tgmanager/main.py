"""
Top-level CLI for TGHelper
"""
import asyncio
import yaml
import logging
from pathlib import Path

from tgmanager.logger import get_logger
from tgmanager.storage import Storage
from tgmanager.telegram_signin import TelegramSignIn, MockTelegramSignIn
from tgmanager.manager import Manager

import importlib

logger = get_logger()

async def load_providers(cfg):
    providers = []
    for p in cfg.get("providers", []):
        module_name = p["module"]
        class_name = p["class"]
        params = {k: v for k, v in p.items() if k not in ("module", "class", "name")}
        module = importlib.import_module(module_name)
        ProviderCls = getattr(module, class_name)
        provider = ProviderCls(**params)
        providers.append(provider)
    return providers

async def main():
    cfg_path = Path("config.yaml")
    if not cfg_path.exists():
        # try example
        cfg_path = Path("config.example.yaml")

    with cfg_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    db = Storage()
    await db.init()

    # load providers
    providers = await load_providers(cfg)

    # telegram signer (mock or real based on config)
    tg_cfg = cfg.get("telegram", {})
    if tg_cfg.get("mock", True):
        tg = MockTelegramSignIn()
    else:
        tg = TelegramSignIn(api_id=int(tg_cfg["api_id"]), api_hash=tg_cfg["api_hash"])

    concurrency = int(cfg.get("concurrency", 1))
    sms_wait = int(cfg.get("sms_wait_seconds", 120))
    max_attempts = int(cfg.get("max_attempts", 0))

    manager = Manager(providers=providers, tg_signer=tg, storage=db, concurrency=concurrency, sms_wait=sms_wait, max_attempts=max_attempts)
    await manager.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
