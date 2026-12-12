"""播出槽。只有预览判可播、或乙路径裁决胜出的流才会写到这里。

ribwave-12 起每条槽带播控带号与来路通路；同一带号只允许一条 state='active'
的槽（数据库部分唯一索引兜底），新一轮裁决转正前先把旧活动槽置 superseded。
"""

from __future__ import annotations

from ribwave.domain.models import AirSlot
from ribwave.repos.base import DeskConnection


class AirRepo:
    def place(self, con: DeskConnection, fields: dict) -> AirSlot:
        cur = con.execute(
            """
            INSERT INTO on_air_slots(
                reel_id, pi_hex, group_code, group_type, version, pty, pty_name, tp, ta, music,
                segment_addr, segment_text, af_codes, af_text, encoder_lane, crc_mode, aired_at,
                band_no, path_lane, contest_id, state
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                int(fields["reel_id"]),
                fields["pi_hex"],
                fields["group_code"],
                int(fields["group_type"]),
                fields["version"],
                int(fields["pty"]),
                fields["pty_name"],
                int(fields["tp"]),
                int(fields["ta"]),
                int(fields["music"]),
                int(fields["segment_addr"]),
                fields["segment_text"],
                fields["af_codes"],
                fields["af_text"],
                fields["encoder_lane"],
                fields["crc_mode"],
                fields["aired_at"],
                str(fields.get("band_no", "") or ""),
                str(fields.get("path_lane", "") or ""),
                fields.get("contest_id"),
                str(fields.get("state", "active") or "active"),
            ),
        )
        row = con.one("SELECT * FROM on_air_slots WHERE id = ?", (int(cur.lastrowid),))
        return AirSlot.from_mapping(row or {})

    def list_recent(self, con: DeskConnection, limit: int = 120) -> list[AirSlot]:
        rows = con.all(
            "SELECT * FROM on_air_slots ORDER BY aired_at DESC, id DESC LIMIT ?",
            (int(limit),),
        )
        return [AirSlot.from_mapping(row) for row in rows]

    def list_active_for_band(self, con: DeskConnection, band_no: str) -> list[AirSlot]:
        rows = con.all(
            "SELECT * FROM on_air_slots WHERE band_no = ? AND state = 'active' ORDER BY id DESC",
            (band_no,),
        )
        return [AirSlot.from_mapping(row) for row in rows]

    def supersede_active_for_band(self, con: DeskConnection, band_no: str) -> int:
        cur = con.execute(
            "UPDATE on_air_slots SET state = 'superseded' WHERE band_no = ? AND state = 'active'",
            (band_no,),
        )
        return int(cur.rowcount or 0)
