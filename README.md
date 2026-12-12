# 江岸发射台（RibWave）

**所属领域**：系统与存储  
**子方向**：畸形字节流 · RDS/UECP 广播分组块

值机登录后，在 RDS 组投喂里推进四块分组，到分组预览核对校验，再看正式播出册、废组匣和发射功率板。

## 一键起

```bash
docker compose up -d --build
```

浏览器打开 http://127.0.0.1:15222  
工号 `rib01`，口令 `rib01`

台面六页：登录、RDS组投喂、分组预览、正式播出册、废组匣、发射功率板。

本机不打包镜像时：

```bash
pip install -r requirements.txt
set PYTHONPATH=backend
uvicorn ribwave.app:app --host 127.0.0.1 --port 15211
```

库文件默认在 `data/ribwave.sqlite`。容器里用 `RIBWAVE_DB=/data/ribwave.sqlite`。

## 接口

- `POST /api/studio/login` 工号和口令
- `GET /api/studio/me`
- `GET /api/studio/reels`
- `POST /api/studio/push` 带号、十六进制、备注
- `POST /api/studio/decode`
- `GET /api/studio/on-air`
- `GET /api/studio/scrap`
- `GET /api/studio/power`

## ribwave-12 主备发射通路冲突（已接线 · 选定乙路径）

故障编号 ribwave-12，主链路「双通路争用禁双影入轨」，复现带号 `RW-PATH-12`：
光缆主路 `FIBER_MAIN` 与微波备路 `MICRO_BACKUP` 携同带号冲突 RDS 字节帧并发撞入。

本台在甲（先到先占、后到硬拒不留草稿）/ 乙（双挂废组匣 → 人工裁决 → 一次性转正）
两套方案中**只启用乙路径，选定后不再更改，无混用入口**：

- 同带号双路到齐前，两路合规帧双双暂挂 `废组匣`（`HOLD_DRAFT`），`正式播出册` 对该带号零增；
- 登录值机员在页面下方「主备裁决面」点选胜出信道（或调裁决接口），记录拍板人工号；
- 胜出流复核后只写一条带号唯一活动槽（数据库部分唯一索引兜底零重复），
  胜方废组票标 `PROMOTED`，败方标 `SEALED_LOST` 永久封存；重复裁决返回 409；
- 右轨「主备通路独享灯」由裁决结果派生：未决双琥珀 `HOLD`、胜方独绿 `EXCLUSIVE`、
  败方红灰 `SEALED`，结构上杜绝双边独享假绿。

新增接口（均需登录）：

- `GET  /api/studio/contest/board` 裁决面 + 双通路灯 + 闸门耗时统计
- `GET  /api/studio/contest/sample?band_no=RW-PATH-12` 作曲样帧
- `POST /api/studio/contest/replay` 一键原子复现双路对撞（可带两路 hex）
- `POST /api/studio/contest/{case_id}/decide` 人工拍板 `{"winner_lane":"FIBER_MAIN|MICRO_BACKUP"}`
- `POST /api/studio/push` 扩展可选 `lane` / `band_no`：带通路标记走争用会合，
  不带则保持原直接推进口径

动态验收（会自起 uvicorn，26 项 HTTP 核对 + 并发延迟）：

```bash
.venv/bin/python scripts/verify_ribwave12.py
```

专项测试：`.venv/bin/python -m pytest tests/test_cut_12_path_contest.py -q`

决策与三处达标面核对记录见 `RIBWAVE-12.md`。

