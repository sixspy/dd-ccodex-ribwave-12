"""作曲台请求体。字段名按值机习惯用工号和带号，不照搬通用用户表。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class LoginBody(BaseModel):
    badge: str = Field(min_length=1, max_length=32)
    pin: str = Field(min_length=1, max_length=64)


class PushBody(BaseModel):
    reel_no: str = Field(min_length=1, max_length=40)
    hex_body: str = Field(default="", max_length=800)
    note: str = Field(default="", max_length=200)
    # ribwave-12：可选来路通路。带了通路标记才走主备争用会合（乙路径）；
    # 不带则保持既有「作曲台直接推进」口径，两套入口不混用规则。
    lane: str = Field(default="", max_length=24)
    band_no: str = Field(default="", max_length=40)


class DecodeBody(BaseModel):
    hex_body: str = Field(default="", max_length=800)


class ContestReplayBody(BaseModel):
    band_no: str = Field(default="RW-PATH-12", max_length=40)
    fiber_hex: str = Field(default="", max_length=800)
    backup_hex: str = Field(default="", max_length=800)
    fiber_note: str = Field(default="", max_length=200)
    backup_note: str = Field(default="", max_length=200)


class DecideBody(BaseModel):
    winner_lane: str = Field(min_length=1, max_length=24)
