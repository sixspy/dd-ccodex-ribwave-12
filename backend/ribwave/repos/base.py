"""发射台库连接。

每次进入 with 都保证表存在。提交或回滚由退出时决定，
调用方不要在外面再关一次。
"""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS staff (
    id INTEGER PRIMARY KEY,
    badge TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    pin_hash TEXT NOT NULL,
    desk TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS session_tokens (
    token TEXT PRIMARY KEY,
    staff_id INTEGER NOT NULL,
    badge TEXT NOT NULL,
    issued_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    FOREIGN KEY (staff_id) REFERENCES staff(id)
);

CREATE TABLE IF NOT EXISTS pi_catalog (
    pi_hex TEXT PRIMARY KEY,
    call_name TEXT NOT NULL,
    country_ecc TEXT NOT NULL,
    coverage TEXT NOT NULL,
    site_code TEXT NOT NULL,
    licensed_erp_w INTEGER NOT NULL,
    af_method TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incoming_reels (
    id INTEGER PRIMARY KEY,
    reel_no TEXT NOT NULL,
    hex_body TEXT NOT NULL,
    note TEXT NOT NULL,
    badge TEXT NOT NULL,
    received_at TEXT NOT NULL,
    verdict TEXT NOT NULL,
    pi_hex TEXT NOT NULL,
    group_label TEXT NOT NULL,
    ps_text TEXT NOT NULL,
    band_no TEXT NOT NULL DEFAULT '',
    path_lane TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS on_air_slots (
    id INTEGER PRIMARY KEY,
    reel_id INTEGER NOT NULL,
    pi_hex TEXT NOT NULL,
    group_code TEXT NOT NULL,
    group_type INTEGER NOT NULL,
    version TEXT NOT NULL,
    pty INTEGER NOT NULL,
    pty_name TEXT NOT NULL,
    tp INTEGER NOT NULL,
    ta INTEGER NOT NULL,
    music INTEGER NOT NULL,
    segment_addr INTEGER NOT NULL,
    segment_text TEXT NOT NULL,
    af_codes TEXT NOT NULL,
    af_text TEXT NOT NULL,
    encoder_lane TEXT NOT NULL,
    crc_mode TEXT NOT NULL,
    aired_at TEXT NOT NULL,
    band_no TEXT NOT NULL DEFAULT '',
    path_lane TEXT NOT NULL DEFAULT '',
    contest_id INTEGER,
    state TEXT NOT NULL DEFAULT 'active',
    FOREIGN KEY (reel_id) REFERENCES incoming_reels(id)
);

CREATE TABLE IF NOT EXISTS reject_pile (
    id INTEGER PRIMARY KEY,
    reel_id INTEGER NOT NULL,
    reason_code TEXT NOT NULL,
    reason_text TEXT NOT NULL,
    pi_hex TEXT NOT NULL,
    hex_body TEXT NOT NULL,
    piled_at TEXT NOT NULL,
    band_no TEXT NOT NULL DEFAULT '',
    path_lane TEXT NOT NULL DEFAULT '',
    contest_id INTEGER,
    disposition TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (reel_id) REFERENCES incoming_reels(id)
);

CREATE TABLE IF NOT EXISTS path_contests (
    id INTEGER PRIMARY KEY,
    contest_no TEXT NOT NULL UNIQUE,
    band_no TEXT NOT NULL,
    rule_code TEXT NOT NULL,
    status TEXT NOT NULL,
    winner_lane TEXT,
    winner_ticket_id INTEGER,
    winner_slot_id INTEGER,
    decided_by TEXT,
    decided_at TEXT,
    created_at TEXT NOT NULL,
    collision_at TEXT,
    gate_ms REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS contest_tickets (
    id INTEGER PRIMARY KEY,
    contest_id INTEGER NOT NULL,
    lane TEXT NOT NULL,
    lane_label TEXT NOT NULL,
    reel_id INTEGER NOT NULL,
    scrap_id INTEGER NOT NULL,
    pi_hex TEXT NOT NULL,
    hex_body TEXT NOT NULL,
    ps_text TEXT NOT NULL DEFAULT '',
    arrived_at TEXT NOT NULL,
    arrived_offset_ms INTEGER NOT NULL DEFAULT 0,
    gate_ms REAL NOT NULL DEFAULT 0,
    UNIQUE(contest_id, lane),
    FOREIGN KEY (contest_id) REFERENCES path_contests(id),
    FOREIGN KEY (reel_id) REFERENCES incoming_reels(id),
    FOREIGN KEY (scrap_id) REFERENCES reject_pile(id)
);

CREATE TABLE IF NOT EXISTS tx_power (
    id INTEGER PRIMARY KEY,
    site_code TEXT NOT NULL,
    site_name TEXT NOT NULL,
    needle_w INTEGER NOT NULL,
    licensed_w INTEGER NOT NULL,
    reflected_w INTEGER NOT NULL,
    vswr_x100 INTEGER NOT NULL,
    alarm TEXT NOT NULL,
    sampled_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_reels_time ON incoming_reels(received_at);
CREATE INDEX IF NOT EXISTS ix_air_pi ON on_air_slots(pi_hex, aired_at);
CREATE INDEX IF NOT EXISTS ix_session_exp ON session_tokens(expires_at);
CREATE INDEX IF NOT EXISTS ix_power_site ON tx_power(site_code, sampled_at);
CREATE INDEX IF NOT EXISTS ix_contest_band ON path_contests(band_no, status);
CREATE INDEX IF NOT EXISTS ix_ticket_contest ON contest_tickets(contest_id);
CREATE INDEX IF NOT EXISTS ix_scrap_contest ON reject_pile(contest_id);
-- 零重复落账的数据库兜底：同一带号只允许一条活动播出槽。
CREATE UNIQUE INDEX IF NOT EXISTS ux_air_active_band
    ON on_air_slots(band_no) WHERE state = 'active' AND band_no <> '';
"""

# 旧库（ribwave-12 之前的 data/ribwave.sqlite）补列用；新库建表已含这些列。
COLUMN_MIGRATIONS: tuple[tuple[str, str, str], ...] = (
    ("incoming_reels", "band_no", "TEXT NOT NULL DEFAULT ''"),
    ("incoming_reels", "path_lane", "TEXT NOT NULL DEFAULT ''"),
    ("on_air_slots", "band_no", "TEXT NOT NULL DEFAULT ''"),
    ("on_air_slots", "path_lane", "TEXT NOT NULL DEFAULT ''"),
    ("on_air_slots", "contest_id", "INTEGER"),
    ("on_air_slots", "state", "TEXT NOT NULL DEFAULT 'active'"),
    ("reject_pile", "band_no", "TEXT NOT NULL DEFAULT ''"),
    ("reject_pile", "path_lane", "TEXT NOT NULL DEFAULT ''"),
    ("reject_pile", "contest_id", "INTEGER"),
    ("reject_pile", "disposition", "TEXT NOT NULL DEFAULT ''"),
)


def migrate_columns(con: sqlite3.Connection) -> None:
    for table, column, declaration in COLUMN_MIGRATIONS:
        columns = con.execute(f"PRAGMA table_info({table})").fetchall()
        names = {row[1] for row in columns}
        if column not in names:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")


def row_dict(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


class DeskConnection:
    # 同一库文件的 schema / 迁移每个进程只完整跑一次；之后连接只开库、
    # 设连接级 PRAGMA。高压并发下避免每条请求重复 executescript 一整套 DDL
    # 带来的写锁排队（表本身持久化在库文件里，不存在跨连接不可见问题）。
    _ensure_lock = threading.Lock()
    _ensured_paths: set[str] = set()

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._con: sqlite3.Connection | None = None

    def __enter__(self) -> DeskConnection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._con = sqlite3.connect(self.path)
        self._con.row_factory = sqlite3.Row
        self._con.execute("PRAGMA foreign_keys = ON")
        self._con.execute("PRAGMA busy_timeout = 5000")
        key = str(self.path.resolve())
        with self._ensure_lock:
            if key not in self._ensured_paths:
                self._con.executescript(SCHEMA)
                migrate_columns(self._con)
                self._ensured_paths.add(key)
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if self._con is None:
            return False
        try:
            if exc_type is None:
                self._con.commit()
            else:
                self._con.rollback()
        finally:
            self._con.close()
            self._con = None
        return False

    @property
    def raw(self) -> sqlite3.Connection:
        if self._con is None:
            raise RuntimeError("连接还没打开")
        return self._con

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.raw.execute(sql, params)

    def one(self, sql: str, params: tuple = ()) -> dict | None:
        return row_dict(self.execute(sql, params).fetchone())

    def all(self, sql: str, params: tuple = ()) -> list[dict]:
        return [row_dict(row) or {} for row in self.execute(sql, params).fetchall()]
