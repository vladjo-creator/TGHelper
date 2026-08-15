"""
Async sqlite storage for results and number bookkeeping
"""
import aiosqlite
import json
from datetime import datetime, timedelta
from typing import Optional, Dict

class Storage:
    def __init__(self, db_path="tghelper.db"):
        self.db_path = db_path
        self.db: Optional[aiosqlite.Connection] = None

    async def init(self):
        self.db = await aiosqlite.connect(self.db_path)
        # results table
        await self.db.execute("""
        CREATE TABLE IF NOT EXISTS results(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT,
            provider TEXT,
            status TEXT,
            reason TEXT,
            details TEXT,
            created_at TEXT
        )
        """)
        # numbers table for dedup/locking
        await self.db.execute("""
        CREATE TABLE IF NOT EXISTS numbers(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT,
            provider TEXT,
            number_id TEXT,
            status TEXT,
            meta TEXT,
            last_updated TEXT,
            UNIQUE(provider, phone)
        )
        """)
        await self.db.commit()

    async def save_result(self, phone, provider, status, reason=None, details=None):
        await self.db.execute(
            "INSERT INTO results(phone, provider, status, reason, details, created_at) VALUES(?,?,?,?,?,?)",
            (phone, provider, status, reason, json.dumps(details or {}), datetime.utcnow().isoformat())
        )
        await self.db.commit()

    async def add_number_if_not_exists(self, phone: str, provider: str, number_id: str = None, meta: Dict = None):
        # Insert if not exists; update meta/last_updated if exists
        meta_json = json.dumps(meta or {})
        now = datetime.utcnow().isoformat()
        try:
            await self.db.execute(
                "INSERT OR IGNORE INTO numbers(phone, provider, number_id, status, meta, last_updated) VALUES(?,?,?,?,?,?)",
                (phone, provider, number_id, 'available', meta_json, now)
            )
            await self.db.execute(
                "UPDATE numbers SET last_updated = ?, meta = ? WHERE provider = ? AND phone = ?",
                (now, meta_json, provider, phone)
            )
            await self.db.commit()
        except Exception:
            await self.db.rollback()

    async def reserve_number(self, phone: str, provider: str) -> bool:
        # Atomically reserve a number if status is available
        cursor = await self.db.execute(
            "UPDATE numbers SET status = 'in_progress', last_updated = ? WHERE provider = ? AND phone = ? AND status = 'available'",
            (datetime.utcnow().isoformat(), provider, phone)
        )
        await self.db.commit()
        return cursor.rowcount > 0

    async def mark_used(self, phone: str, provider: str):
        await self.db.execute(
            "UPDATE numbers SET status = 'used', last_updated = ? WHERE provider = ? AND phone = ?",
            (datetime.utcnow().isoformat(), provider, phone)
        )
        await self.db.commit()

    async def mark_failed(self, phone: str, provider: str, reason: str = None):
        await self.db.execute(
            "UPDATE numbers SET status = 'failed', last_updated = ? WHERE provider = ? AND phone = ?",
            (datetime.utcnow().isoformat(), provider, phone)
        )
        await self.db.commit()

    async def get_stats(self):
        cur = await self.db.execute("SELECT COUNT(*) FROM results")
        total = (await cur.fetchone())[0]
        cur = await self.db.execute("SELECT COUNT(*) FROM results WHERE status = 'success'")
        success = (await cur.fetchone())[0]
        cur = await self.db.execute("SELECT COUNT(*) FROM results WHERE status != 'success'")
        fail = (await cur.fetchone())[0]
        return {"total": total, "success": success, "fail": fail}
