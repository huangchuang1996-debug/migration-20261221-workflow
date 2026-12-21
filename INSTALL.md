# 工作流迁移包 2026-12-21 安装说明

完整工作流资产：2,294 件技能（含 kavi-all-workbench 34 链/12 专家团/catalog、codex-workbench）、
CreativeDR DR-1217（media-production-runtime，含 DR-1216.1 回落原版）、PRISM-1217 M01、
AGENTS/SOUL/IDENTITY 工作流纪律与人设、技能验证台账、34 链终表、benchmark 冻结考卷。

## 1. 合并分卷并校验

分卷是 GitHub 单文件 100MB 上限强制的；本地合并后是一个完整 tar.zst。

```bash
cat workflow-migration-20261221.part* > workflow-migration-20261221.tar.zst
sha256sum workflow-migration-20261221.tar.zst   # 与 MANIFEST.md 中整包 sha256 比对
# 或逐卷校验：sha256sum -c SHA256SUMS.txt
```

## 2. 解包放回路径

包内结构：`home/` → `~/`，`workspace/` → `~/workspace/`。

```bash
mkdir -p /tmp/wf && tar --zstd -xf workflow-migration-20261221.tar.zst -C /tmp/wf
cp /tmp/wf/home/AGENTS.md /tmp/wf/home/SOUL.md /tmp/wf/home/IDENTITY.md ~/
rsync -a /tmp/wf/workspace/ ~/workspace/
```

## 3. 重建索引（顺序不可换）

```bash
cd ~/workspace/custom-skills/kavi-all-workbench
python3 scripts/rebuild_index.py    # 无参数；重建 catalog/installed.tsv + stats.json（installed_total 为权威计数）
python3 scripts/build_routing.py    # 无参数；重建 catalog/routing-catalog.tsv + team-dossiers.md
```

注意：这两个脚本没有 `--help`，跑 `--help` 会直接执行写文件。
`catalog/all-catalog.tsv`（8,960 条全量登记）、`chains/chains.jsonl`、`teams/teams.json`、
`skill-router/catalog.yaml` 是输入源，已随包带走，不要删。

## 4. 验证

```bash
cd ~/workspace/custom-skills/kavi-all-workbench
python3 scripts/search_catalog.py --route "把这个视频字幕改一下"   # 应走 subtitle-motion 主链
python3 scripts/search_catalog.py --route "做一张菜品GIF"          # 应走 dish-gif，带 ≤2M 停点
# benchmark 回归：~/workspace/goals/no-api-skills-and-agent-workflow/hidden_files/benchmark/
#   benchmark.tsv 冻结（100 真实+50 留出），run_fixed30.py 跑固定组，期望主链/停点双 100%
```

## 5. 运行时依赖（未打包，按清单重装）

`~/workspace/tools/` 约 33.5G 运行时未进包（venv/模型/二进制大包），重装要点：

| 运行时 | 重装方式 |
|---|---|
| HyperFrames 0.10.55 | npm 装 `hyperframes`，入口走 `hyperframes.sh` 包装；首渲前 `hyperframes.sh browser ensure` |
| Remotion 4.0.550 | npm remotion/@remotion/* 4.0.550 + react 19；`remotion browser ensure`。免费许可仅个人/≤3 人营利/评估 |
| Blender 4.2.9 LTS | 官方 linux-x64 解包；EEVEE 缺 libEGL 时渲染走 Cycles CPU |
| skill-deps-venv | pip：ddddocr 1.6.1、captcha_recognizer 1.0.2、manim 0.22.1、duckdb、pymupdf、opencv-headless、playwright、sherpa-onnx、skia-python、reportlab 等 |
| install52 仓 | scriptreel（上游 muhammad-hassan-ahmad/scriptreel，setup.sh 隔离装，约 10G）、rag-venv（torch CPU + sentence-transformers + all-MiniLM-L6-v2）、mdpr（@mdpresent/cli 0.1.0 本地装 --ignore-scripts）、motion-prompt（浅克隆 showheyohtaki/motion-prompt，离线带 MOTION_PROMPT_BASE=…/api/v1）、motion-canvas/prisma/crucible/exiftool/ImageMagick/PocketBase/pnpm 等按版本 npm/官方包重装 |
| GPT-SoVITS | 克隆 RVC-Boss/GPT-SoVITS + req-cpu 建 venv（torch 2.5.1+cpu），模型另下 |
| Kokoro / pose / video-edit 等 venv | pip 按原版本重装 |
| media-production-runtime 内 venv 与模型 | runtime/dr1217/venv、v1/tools/python-media/venv、faster-whisper-small 模型、piper zh_CN-huayan 模型未打包，按 DR-1217 START_HERE.md 重建 |
| platform-login | douyin/xiaohongshu 登录类运行时未打包且不带登录态，新机重新登录（cookie 不迁移） |
| interest-card CLI 0.1.16 | npm 公共源装不到，须保留本地 tgz 另行迁移 |
| cobalt keys.json | 不迁移，新机自生成 |

## 6. 排除与脱敏（见 MANIFEST.md）

凭据/密钥/cookie/token、五店经营数据、brain 蒸馏包、媒体素材、tools 运行时大包、
node_modules/__pycache__/.git/venv/模型 均未进包。
remotion 文档示例 api-key 与 video-shotcraft README sealed_token 在包内已脱敏为 REDACTED。
gsap-explainer 现存文件只有占位符，无真实 key。
