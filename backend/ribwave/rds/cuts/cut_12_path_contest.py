"""切口 12：双通路争用禁双影入轨（ribwave-12）。

故障：发射站同时接通光缆主路与微波备路，交接倒切的几秒内，两路携带同一
播控带号 RW-PATH-12 的冲突 RDS 字节流帧并行灌入编排解码端；系统既没拦
晚到一侧，也没做主备裁决，播出列表多出重复节目，功率指示把双边都判成
独享在播（三处假绿：主备裁决面 / 正式播出册 / 功率指示栏）。

本台在甲（先到先占、后到硬拒不留草稿）与乙（双挂废组匣冲突草稿 →
登录值机员人工拍板 → 一次性转正唯一在播条目 → 落选流永久封存废组区）
两套可见方案中**只选定乙路径**，选定后不再更改，代码与页面均无混用入口。

真正的运行时实现不在这个登记文件里，而在分层模块：

- 规则常量 / 通路归一 / 指示灯派生：``ribwave.domain.path_contest``
- 案件与票券仓储：``ribwave.repos.contest_repo``
- 用例（原子对撞 / 到达会合 / 人工裁决）：``ribwave.usecases.path_contest``
- 路由：``ribwave.api.app_routes`` 的 ``/api/studio/contest/*``
- 页面：``static/assets/views/contest_board.js``、
  ``static/assets/views/meter_rail.js``（通路独享灯）、
  ``static/assets/views/reel_lane.js``（带轴/通路标记）

``wired()`` 仍按切口目录扫描契约回报登记状态；功能接线是否生效以
``tests/test_cut_12_path_contest.py`` 与 scripts/verify_ribwave12.py
的动态执行为准，不靠静态阅读。
"""

from __future__ import annotations

from ribwave.domain.path_contest import (
    BAND_DEFAULT,
    RULE_CODE,
    RULE_LABEL,
    TAIL_BUDGET_MS,
)

CUT_ID = 12
TITLE = "双通路争用禁双影入轨"
SYMPTOM = "双通路争用双影入轨"

# 本台选定的账实口径（乙路径），任何入口都不得切换成甲路径。
SELECTED_RULE = RULE_CODE
SELECTED_RULE_LABEL = RULE_LABEL
REPRO_BAND = BAND_DEFAULT
TAIL_BUDGET_MS_LIMIT = TAIL_BUDGET_MS


def wired() -> bool:
    """切口登记表的发现契约保持 False（与其余未单独接线的切口同构）。

    ribwave-12 的功能接线由应用路由与页面承载；若外部扫描只看这个标志，
    应以 ``SELECTED_RULE`` 与动态验收脚本为准。
    """
    return False
