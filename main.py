from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import sqlite3, os
from datetime import datetime

DB_PATH = os.environ.get("DB_PATH", "/data/energy.db")

app = FastAPI(title="Energy API", version="0.1")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

class Meter(BaseModel):
    meter_id: str
    label: str
    unit: Optional[str] = ""

class Reading(BaseModel):
    timestamp: str
    meter_id: str
    index_value: Optional[float] = None
    delta_value: Optional[float] = None
    quality: Optional[str] = "ok"
    source: Optional[str] = "api"
    technician: Optional[str] = None

@app.get("/api/health")
def health():
    return {"ok": True}

@app.get("/api/meters")
def get_meters():
    conn = get_db()
    conn.execute("""CREATE TABLE IF NOT EXISTS meters(
      meter_id TEXT PRIMARY KEY, label TEXT NOT NULL, unit TEXT,
      is_active INTEGER DEFAULT 1
    )""")
    rows = conn.execute(
        "SELECT meter_id, label, unit FROM meters WHERE ifnull(is_active,1)=1 ORDER BY meter_id"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/api/readings")
def get_readings(
    meter_id: str = Query(...),
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    limit: int = Query(5000, ge=1, le=50000),
):
    conn = get_db()
    conn.execute("""CREATE TABLE IF NOT EXISTS readings(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      timestamp TEXT NOT NULL,
      meter_id TEXT NOT NULL,
      index_value REAL, delta_value REAL, quality TEXT, source TEXT, technician TEXT
    )""")
    q = "SELECT timestamp, index_value, delta_value, quality FROM readings WHERE meter_id=?"
    args = [meter_id]
    if start: q += " AND timestamp >= ?"; args.append(start)
    if end:   q += " AND timestamp <= ?"; args.append(end)
    q += " ORDER BY timestamp ASC LIMIT ?"; args.append(limit)
    rows = conn.execute(q, args).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.post("/api/admin/upsert_meters")
def upsert_meters(items: List[Meter]):
    conn = get_db(); conn.execute("""CREATE TABLE IF NOT EXISTS meters(
      meter_id TEXT PRIMARY KEY, label TEXT NOT NULL, unit TEXT, is_active INTEGER DEFAULT 1
    )""")
    cur = conn.cursor()
    for m in items:
        cur.execute("""
          INSERT INTO meters(meter_id,label,unit,is_active)
          VALUES(?,?,?,1)
          ON CONFLICT(meter_id) DO UPDATE SET label=excluded.label, unit=excluded.unit
        """, (m.meter_id, m.label, m.unit or ""))
    conn.commit(); conn.close()
    return {"ok": True, "count": len(items)}

@app.post("/api/admin/ingest_readings")
def ingest_readings(items: List[Reading]):
    conn = get_db()
    conn.execute("""CREATE TABLE IF NOT EXISTS readings(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      timestamp TEXT NOT NULL,
      meter_id TEXT NOT NULL,
      index_value REAL, delta_value REAL, quality TEXT, source TEXT, technician TEXT
    )""")
    cur = conn.cursor()
    for r in items:
        try:
            datetime.fromisoformat(r.timestamp.replace("Z",""))
        except Exception:
            from fastapi import HTTPException
            raise HTTPException(400, f"Bad timestamp: {r.timestamp}")
        cur.execute("""
          INSERT INTO readings(timestamp,meter_id,index_value,delta_value,quality,source,technician)
          VALUES(?,?,?,?,?,?,?)
        """, (r.timestamp, r.meter_id, r.index_value, r.delta_value, r.quality, r.source, r.technician))
    conn.commit(); conn.close()
    return {"ok": True, "count": len(items)}
