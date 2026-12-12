"""废组堆。一条带轴只堆一张退票，原因正文把全部判语接在一起。

ribwave-12 的双通路冲突草稿也进这张表，用 disposition 区分：
HOLD_DRAFT（裁决前双挂草稿）/ PROMOTED（胜出转正留痕）/
SEALED_LOST（落选永久封存）/ 空串（普通校验废组）。
"""

from __future__ import annotations

from ribwave.domain.models import ScrapTicket
from ribwave.repos.base import DeskConnection


class ScrapRepo:
    def pile(
        self,
        con: DeskConnection,
        reel_id: int,
        reason_code: str,
        reason_text: str,
        pi_hex: str,
        hex_body: str,
        piled_at: str,
        band_no: str = "",
        path_lane: str = "",
        contest_id: int | None = None,
        disposition: str = "",
    ) -> ScrapTicket:
        cur = con.execute(
            """
            INSERT INTO reject_pile(
                reel_id, reason_code, reason_text, pi_hex, hex_body, piled_at,
                band_no, path_lane, contest_id, disposition
            ) VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (
                int(reel_id),
                reason_code,
                reason_text,
                pi_hex,
                hex_body,
                piled_at,
                band_no,
                path_lane,
                contest_id,
                disposition,
            ),
        )
        row = con.one("SELECT * FROM reject_pile WHERE id = ?", (int(cur.lastrowid),))
        return ScrapTicket.from_mapping(row or {})

    def list_recent(self, con: DeskConnection, limit: int = 120) -> list[ScrapTicket]:
        rows = con.all(
            """
            SELECT p.*, r.reel_no AS reel_no
            FROM reject_pile p
            JOIN incoming_reels r ON r.id = p.reel_id
            ORDER BY p.piled_at DESC, p.id DESC
            LIMIT ?
            """,
            (int(limit),),
        )
        return [ScrapTicket.from_mapping(row) for row in rows]

    def get(self, con: DeskConnection, scrap_id: int) -> ScrapTicket | None:
        row = con.one(
            """
            SELECT p.*, r.reel_no AS reel_no
            FROM reject_pile p
            JOIN incoming_reels r ON r.id = p.reel_id
            WHERE p.id = ?
            """,
            (int(scrap_id),),
        )
        return ScrapTicket.from_mapping(row) if row else None

    def mark_disposition(
        self,
        con: DeskConnection,
        scrap_id: int,
        disposition: str,
        reason_code: str | None = None,
        reason_text: str | None = None,
    ) -> None:
        if reason_code is not None and reason_text is not None:
            con.execute(
                "UPDATE reject_pile SET disposition = ?, reason_code = ?, reason_text = ? WHERE id = ?",
                (disposition, reason_code, reason_text, int(scrap_id)),
            )
        elif reason_text is not None:
            con.execute(
                "UPDATE reject_pile SET disposition = ?, reason_text = ? WHERE id = ?",
                (disposition, reason_text, int(scrap_id)),
            )
        else:
            con.execute(
                "UPDATE reject_pile SET disposition = ? WHERE id = ?",
                (disposition, int(scrap_id)),
            )
