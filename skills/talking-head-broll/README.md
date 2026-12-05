# 口播 B-roll 选片（talking-head-broll）

给一份口播逐字稿，找出真实存在的免费视频素材，按口播时间码对齐，人工审片后交付一个本地可打开的选片看板 + 剪辑清单。

它找的是**真实素材**，不是生成视频，也不是生成 MiniMax 提示词。Agent（Codex / Muse）负责读全文、定画面节拍、判断语义匹配；自带的 Python CLI 负责解析、检索、校验、下载、导出；浏览器只做可离线打开的评审界面，不另外调 LLM，不需要新的模型 key。

## 简介

输入一份逐字稿（粘贴文本、TXT、SRT、VTT 或 JSON），这个 skill 会：

1. 把逐字稿归一化，保留源时间戳（纯文本保持 untimed，不编造每分钟词数推算时间）；
2. 读完全文再找画面，把相关提示合成“视觉节拍”（beat），而不是一句字幕搜一次；
3. 按节拍去真实素材库检索候选，人工判断语义匹配、抽帧审片；
4. 交付可编辑的本地评审包：自包含的 `review.html` 看板（可预览候选、换片、改 trim、保存选择、导入/导出 JSON 与 CSV），以及 `project.json`、`edit-manifest.json`、`edit-list.csv`、`credits.txt`、`sources.md`。

每条推荐都附中文匹配理由、注意事项、来源 URL、单条授权和推荐 trim（在已核实的原片时长与口播槽位内）。每个节拍保留约 2–3 个可用候选，一个好匹配胜过拿差候选凑数。

## 适用范围

- **适合**：口播 / talking-head 视频配画面——按逐字稿找 B-roll、按文案搜视频、按时间码对齐素材、要一份能审、能改、能交付剪辑的选片清单。
- **不适合 / 不做**：
  - 不生成视频、不写 MiniMax 生成提示词；
  - 不输出成片，不输出 Premiere / Resolve / 剪映原生工程，只输出评审与剪辑决策包；
  - 不做转写（transcription 在 skill 范围外），需要先准备好逐字稿；没有逐字稿时，除非用户明确说要搭 demo，否则先问用户要逐字稿；
  - `evidence` / `graphic` / `host` 路线不自动填库存视频；事实证据类画面必须人工判断，不能拿情境素材冒充具体事件的实拍证据。

## 核心流程

按 `SKILL.md` 的 8 步（完整规则见 `references/`）：

1. **归一化逐字稿** — `ingest INPUT --output transcript.json`。接受粘贴文本、TXT、SRT、VTT、JSON（segments/words）。有源时间戳的保留时间戳；纯文本保持 untimed，**不编造**时间。
2. **先读完全文再找画面** — 识别受众、主题、论点、语气、钩子、解释、结论；把相关提示合成视觉节拍。默认：用现成素材、免费可商用授权、保留原口播音轨、素材静音、按视频已知画幅（未知时先按 16:9 标为可调假设）。
3. **每节拍选一条路线**（`references/project-format.md`）：
   - `stock`：字面场景或相关情境示意
   - `metaphor`：象征类比
   - `evidence`：画面必须证明某个具体身份、事件、统计或主张
   - `graphic`：关系更适合用图解
   - `host`：强调、情绪或无合适画面时保留口播
   - 提到地名/机构名**不自动**要求 evidence 镜头；先判断画面要传达什么。不给每句话都配画面。
4. **搜具体场景** — 每个 stock 节拍写 1–3 条简短英文查询（主体 + 可见动作 + 场景），任务按每批 40 个查询顺序跑。默认搜 Mixkit；自然/天气题材加 `--providers mixkit freenature`；人物、城市、机构题材要 agent 自行去 Pexels / Pixabay / Coverr 跨站找。
5. **人工判断结果** — 搜索排名 ≠ 语义可信度。按主体、动作、场景、时代/地点、语气、景别、裁切对照口播语义；与核心语义矛盾的拒绝并记 `rejected`（带 URL 与理由）。改写一两次后仍无直接命中，按“意义保留的替代”放宽：直接命中 → 同国/同城或相关环境/活动 → 明确的主题画面；不拿毫不相关的漂亮画面凑数。替代画面必须在 `reason` / `caveat` 写明，并建议成片加“示意”标注。
6. **推荐前先审片** — 对每节拍最强的 1–2 个候选，在其单条授权允许时下载小预览；`ffprobe` 探查尺寸/时长；`frames VIDEO --start N --end N` 抽帧并**实际看帧**（默认 5 帧，可配 3–20 帧）；记录看到的内容、采样时间、`verification.range`、`verification.asset`、被审文件的 SHA-256。只审了预览不能给最终文件背书；换文件或移出已审范围要重新审。抽帧本身不等于看过动作连续性，存疑时要看播放（`playback`）。
7. **编辑推荐** — 每 stock 节拍有货时保留约 2–3 个可用候选，附中文匹配理由、注意事项、来源 URL、单条授权、推荐 `trim`。相邻节拍避免重复同一片段；横屏素材要竖裁时要标出来。
8. **交付可用评审包** — 交付前 `refresh` 支持的来源适配器刷新来源事实；`validate` 校验；`build` 生成 `outputs/PROJECT/`（内含 `review.html`）；在浏览器里打开看板：可预览候选、换片、保留口播、改 trim、保存选择、导入/导出 JSON 与 CSV。如用户要可用文件，再 `download` 已选且授权允许的候选到 `media/`，保留 `downloads.json` 与来源台账。只把 `media/ID.mp4.json` sidecar 与来源身份、当前 SHA-256 都对得上的文件用于本地播放。

## 验收标准

- **测试**：`tests/` 共 43 个测试（`test_workflow.py` 21 个、`test_reliability.py` 22 个），`python3 -m unittest discover -s tests` 实测 43/43 通过（Python 3.12.3，0.315 秒）。覆盖逐字稿解析、项目校验、供应商与安全边界（SSRF、URL 伪造、HTML/CSV 注入、指纹失效）、30 天授权过期、换文件/换范围重审、Python 与浏览器两套证据门判定一致。
- **授权证据门**（`scripts/eligibility.py` 与 `assets/eligibility.js` 两侧用测试锁死一致）：每个合格候选须有 HTTPS 单条授权 URL、30 天内的带时区 `checked_at`、明确的布尔值 `attribution_required`、须署名时附署名文本。30 天是复核策略，不是“授权 30 天后过期”。`purpose` 默认 `commercial`，不许为过关而改成 editorial / educational。
- **审片证据门**：`verification.level` 分 `discovered` / `metadata` / `frames` / `playback`；`frames` 以上须绑定 asset 身份、64 位 SHA-256、已审 range、采样时间与实际看到的内容记录。ffprobe 结果、只抽帧不看帧，都不算审过。
- **两级就绪**：`recommendation_ready` = 有源时间码 + 授权证据适用 + 已审 exact 文件/range；`ready_to_edit` 在此基础上还要求当前本地文件、sidecar 身份、SHA-256 匹配、探查时长足够。浏览器里的 readiness 只是 build 时快照，最终以 CLI export 为准。

## 安装与使用

```sh
npx skills add 85huangjiaying/talking-head-broll
```

或把 `skills/talking-head-broll/` 文件夹放到你的 skills 目录下（如 `~/.codex/skills/`）。

### 环境要求

| 依赖 | 是否必需 | 说明 |
|---|---|---|
| Python 3.9+ | 必需 | 零第三方包，只用标准库 |
| ffmpeg / ffprobe | 条件必需 | 只有下载、探查、抽帧、交付核验时需要；纯检索、写 plan、生成看板不需要 |
| 联网（mixkit.co、freenaturestock.com） | 检索时必需 | 默认 Mixkit + Free Nature Stock 都无 key |
| `PEXELS_API_KEY` 环境变量 | 可选 | 只有用 `--providers ... pexels` 时才需要；无 key 时 Pexels 搜索返回提示、不阻塞 |
| node | 仅测试需要 | 只有 `test_reliability.py` 里 Python/JS 证据门一致性那一个测试调用 node；日常使用不需要 |
| 浏览器 | 交付评审时需要 | 打开 `review.html`；看板本身自包含、离线可用 |

不依赖任何模型 key、服务器、转写服务或 NLE 软件。搜索只把用户选定的简短英文查询发给素材站；逐字稿分析发生在本地对话里。

### 命令

```sh
python3 scripts/broll.py doctor
python3 scripts/broll.py ingest transcript.srt --output work/transcript.json
python3 scripts/broll.py search work/plan.json --output work/found.json --cache work/cache
python3 scripts/broll.py hydrate 'https://mixkit.co/free-stock-video/VERIFIED-SLUG-ID/' --cache work/cache --output work/candidate.json
python3 scripts/broll.py validate work/project.json
python3 scripts/broll.py build work/project.json --output-dir outputs/selected-broll
# 在 review 看板里导出选择后：
python3 scripts/broll.py export outputs/selected-broll/project.json --selections broll-selections.json --output-dir outputs/selected-broll
python3 scripts/broll.py download outputs/selected-broll/project.json --selections broll-selections.json --output-dir outputs/selected-broll/media
```

另有 `refresh`、`import-media`、`frames` 三个子命令（见 `references/reliability-and-delivery.md` 与 `scripts/broll.py`；`SKILL.md` 的 Commands 列表漏列了这三个，但 CLI 都有）。注意：`search --output work/found.json` 实际写出的是带候选合并进去的**完整 project JSON**，不是一份独立的候选清单。

## 文件说明

共 25 个文件：

| 位置 | 文件 | 说明 |
|---|---|---|
| 根 | `SKILL.md` | skill 主文档：工作流、命令、规则 |
| 根 | `PACKAGE-INFO.txt` | 打包信息（来源、打包时间、用途） |
| `agents/` | `openai.yaml` | Agent 接口描述（display_name：口播 B-roll 选片） |
| `references/` | `architecture.md` | 设计架构：agent 负责语义判断，CLI 负责确定性操作 |
| `references/` | `sources.md` | 供应商边界、适配器与回退规则 |
| `references/` | `free-video-sources.md` | 免费视频来源发现地图（2026-10-04 核查） |
| `references/` | `additional-video-sources.md` | 更多来源与限制说明（2026-10-04 核查） |
| `references/` | `project-format.md` | 项目格式、节拍路线、交付物定义 |
| `references/` | `reliability-and-delivery.md` | 证据门、授权复核、交付流程 |
| `scripts/` | `broll.py` | 唯一 CLI 入口；11 个子命令 |
| `scripts/` | `sources.py` | Mixkit / Free Nature Stock / Pexels 检索适配器 |
| `scripts/` | `project.py` | 项目校验与导出（指纹、edit-manifest、CSV） |
| `scripts/` | `media.py` | 下载、探查、抽帧（`frames`）、导入 |
| `scripts/` | `transcript.py` | 逐字稿解析（TXT/SRT/VTT/JSON） |
| `scripts/` | `eligibility.py` | 授权与审片证据门（无网络/文件副作用） |
| `scripts/` | `review.py` | 生成自包含 review.html 看板 |
| `scripts/` | `dareful.py` | Dareful 详情页适配（仅 hydration） |
| `scripts/` | `source_records.py` | 15 个手工来源的详情页 URL 模式 |
| `scripts/` | `source_refresh.py` | 交付前刷新来源事实 |
| `tests/` | `test_workflow.py` | 21 个工作流测试 |
| `tests/` | `test_reliability.py` | 22 个可靠性与安全测试 |
| `assets/` | `review.html` / `review.css` / `review.js` | 选片看板模板与前端 |
| `assets/` | `eligibility.js` | 浏览器侧证据门，与 `eligibility.py` 镜像 |

## 已知限制

- **Mixkit 自动搜索已失效（2026-12-06 实测）。** `sources.py` 的 `search_mixkit` 依赖搜索页静态 HTML 里的详情页链接；实测 Mixkit 搜索页已不含这类链接，搜索返回 `found: 0` 且无任何警告——静默空结果，不报错，用户会误以为“这个题材确实没有素材”。Mixkit 详情页 `hydrate` 实测仍可用，所以 Mixkit 目前只能走 agent 跨站找到详情页再 `hydrate` 的路线，或改用 Free Nature Stock 自动搜索。修复需改 `search_mixkit` 并给空结果加可操作提示。
- **44 个来源里只有 3 个能自动搜**（Mixkit 已失效、Free Nature Stock 可用、Pexels 需 `PEXELS_API_KEY`），Dareful 只能自动读详情页，**其余 40 个全靠 agent 人工跨站发现 + 手工记录导入**。发现清单 ≠ 自动适配器 ≠ 全部免费商用；不少来源只对子集免费、或只允许特定用途（见 `references/free-video-sources.md` 与 `references/additional-video-sources.md`，2026-10-04 核查）。
- **Pexels 需 `PEXELS_API_KEY`**，无 key 时只返回提示、不阻塞。
- **Dareful 只有 HLS，无 MP4 下载**：页面给的是 HLS（stream.mux.com），`download_url` 保持 null，须走来源下载流程 + `import-media`，不编造 MP4 地址；且排除赞助视频。
- **语义判断与审片完全依赖 agent 和人**：CLI 不做任何语义匹配；抽帧要人实际看过才算数；`evidence` 路线、事实类画面、替代画面的取舍都要 agent 按 `SKILL.md` 的规则判断。
- **文档小遗漏**（不影响运行）：`SKILL.md` 的 Commands 列表漏了 `refresh` / `import-media` / `frames`；`search --output found.json` 的文件名易误解（见上）；`assets/review.html` 顶部注释提到包里不存在的 `DESIGN.md`；`scripts/project.py` 白名单里有文档未提及的 `magnific.com`。

## License

- **MIT License**：见仓库根目录的 `LICENSE`（Copyright (c) 2026 黄佳莹）。原始 skill 包里没有附带 LICENSE 文件，现按 MIT 发布。
- **素材授权按单条计**：每个候选的授权以其单条授权 URL 为准（如 Mixkit Video Free、CC0、CC BY 4.0 等），分类页“全部免费”的说法不能代替单条授权；须署名的要附署名文本；授权须在 30 天内复核过（见“验收标准”）。
- `references/free-video-sources.md` 与 `references/additional-video-sources.md` 中的来源核查日期为 2026-10-04，来源的许可条款可能已变化，使用前请以来源页面当前条款为准。
