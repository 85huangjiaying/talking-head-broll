# talking-head-broll

口播 B-roll 选片 skill：给一份口播逐字稿，找出真实存在的免费视频素材，按口播时间码对齐，人工审片后交付一个本地可打开的选片看板 + 剪辑清单。

它找的是**真实素材**，不是生成视频，也不是生成 MiniMax 提示词。

## 仓库内容

- `skills/talking-head-broll/` — 完整的 skill：`SKILL.md`、9 个 Python 脚本（零第三方包）、6 份 references、2 份测试（43 个测试全部通过）、本地选片看板（`assets/review.html`）。

完整介绍、适用范围、核心流程、验收标准、安装与使用、文件说明，见 skill 自述：[`skills/talking-head-broll/README.md`](skills/talking-head-broll/README.md)。

## 安装

```sh
npx skills add 85huangjiaying/talking-head-broll
```

或把 `skills/talking-head-broll/` 文件夹放到你的 skills 目录下（如 `~/.codex/skills/`）。

## 已知限制（摘要）

- **Mixkit 自动搜索已失效**（2026-12-06 实测：返回 0 条且无警告）；Mixkit 详情页 `hydrate` 仍可用，Free Nature Stock 自动搜索可用。
- 44 个来源里只有 3 个能自动搜，其余 40 个靠人工跨站发现 + 手工记录导入。
- Pexels 需 `PEXELS_API_KEY`；Dareful 只有 HLS，无 MP4 下载。
- 仓库按 MIT License 发布（见根目录 `LICENSE`）；素材授权按单条计，须在 30 天内复核。

详情见 skill 自述的“已知限制”与“License”两节。
