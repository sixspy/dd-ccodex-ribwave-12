"""推进一条带轴。预览可播就写播出槽，否则写废组堆。两条路用同一笔连接提交。"""

from __future__ import annotations

from ribwave.config import Settings, isoformat, utc_now
from ribwave.repos.air_repo import AirRepo
from ribwave.repos.base import DeskConnection
from ribwave.repos.reel_repo import ReelRepo
from ribwave.repos.scrap_repo import ScrapRepo
from ribwave.repos.staff_repo import StaffRepo
from ribwave.usecases.faults import DeskFault
from ribwave.usecases.preview_group import PreviewGroup
from ribwave.usecases.slot_build import segment_of, slot_fields_from_view

LANES = {
    "主值": "主编码",
    "备值": "备编码",
    "夜班": "监听编码",
}


class SubmitReel:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.preview = PreviewGroup(settings)
        self.reels = ReelRepo()
        self.air = AirRepo()
        self.scrap = ScrapRepo()
        self.staff = StaffRepo()

    def push(self, badge: str, reel_no: str, hex_body: str, note: str = "", when: str | None = None) -> dict:
        cleaned_no = (reel_no or "").strip()
        if not cleaned_no:
            raise DeskFault(400, "带号是空的")
        if len(cleaned_no) > 40:
            raise DeskFault(400, "带号太长")
        moment = when or isoformat(utc_now())
        remark = (note or "").strip()[:200]
        with DeskConnection(self.settings.db_path) as con:
            view = self.preview.run(con, hex_body)
            person = self.staff.get_by_badge(con, badge)
            lane = LANES.get(str(person["desk"]), "未排班") if person else "未排班"
            segment_addr, segment_text = segment_of(view)
            verdict = "aired" if view["airable"] else "scrapped"
            reel = self.reels.insert(
                con,
                reel_no=cleaned_no,
                hex_body=str(view.get("normalized") or ""),
                note=remark,
                badge=badge,
                received_at=moment,
                verdict=verdict,
                pi_hex=str(view.get("pi_hex") or ""),
                group_label=str(view.get("group_code") or ""),
                ps_text=segment_text,
            )
            aired = None
            piled = None
            if view["airable"]:
                slot = self.air.place(
                    con,
                    slot_fields_from_view(
                        view,
                        reel_id=int(reel["id"]),
                        moment=moment,
                        encoder_lane=lane,
                        segment_addr=segment_addr,
                        segment_text=segment_text,
                    ),
                )
                aired = slot.as_dict()
            else:
                reasons = view["reasons"] or [{"code": "REJECT", "text": "不能进槽"}]
                ticket = self.scrap.pile(
                    con,
                    reel_id=int(reel["id"]),
                    reason_code=str(reasons[0]["code"]),
                    reason_text="；".join(str(item["text"]) for item in reasons),
                    pi_hex=str(view.get("pi_hex") or ""),
                    hex_body=str(view.get("normalized") or ""),
                    piled_at=moment,
                )
                piled = ticket.as_dict()
                piled["reel_no"] = cleaned_no
        return {"reel": reel, "on_air": aired, "scrap": piled, "preview": view}
