"""
Async sqlite storage for results
"""
import aiosqlite
import json
from datetime import datetime

class Storage:
    def __init__(self, db_path="tghelper.db"):
        self.db_path = db_path
        self.db = None

    async def init(self):
        self.db = await aiosqlite.connect(self.db_path)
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
        await self.db.commit()

    async def save_result(self, phone, provider, status, reason=None, details=None):
        await self.db.execute(
            "INSERT INTO results(phone, provider, status, reason, details, created_at) VALUES(?,?,?,?,?,?)",
            (phone, provider, status, reason, json.dumps(details or {}), datetime.utcnow().isoformat())
        )
        await self.db.commit()
