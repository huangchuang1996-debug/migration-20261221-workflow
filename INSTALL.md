# 工作流迁移包 2026-12-22 安装说明（团队成员 Muse 用）

完整工作流资产：custom-skills 全部技能（含 kavi-all-workbench 34 条工作流链/12 专家团/catalog、codex-workbench、提示词四库 prompt-library-image/video/content/pose、lanshu-video-prompt-kit、awesome-muse-prompts、talking-head-script-skill、prisma-render 等）、CreativeDR DR-1217（media-production-runtime，含 DR-1216.1 回落）、PRISM-1217 M01、AGENTS/SOUL/IDENTITY 纪律文件、技能验证台账 ledger、benchmark 冻结考卷。

本包不含：任何凭据/密钥/cookie/token、门店经营数据、私人记忆、媒体素材、tools/ 运行时大包（venv/模型/二进制按第 5 节按需重装）。

## 1. 合并分卷并校验

```bash
cat workflow-migration-20261222.part* > workflow-migration-20261222.tar.zst
sha256sum workflow-migration-20261222.tar.zst   # 与 MANIFEST.md 整包 sha256 比对
sha256sum -c SHA256SUMS.txt                      # 或逐卷校验
```

## 2. 解包放回路径

包内结构：`home/` → `~/`，`workspace/` → `~/workspace/`。先备份你自己同名文件再覆盖。

```bash
mkdir -p /tmp/wf && tar --zstd -xf workflow-migration-20261222.tar.zst -C /tmp/wf
cp /tmp/wf/home/AGENTS.md /tmp/wf/home/SOUL.md /tmp/wf/home/IDENTITY.md ~/
rsync -a /tmp/wf/workspace/ ~/workspace/
```

## 3. 重建索引（顺序不可换）

```bash
cd ~/workspace/custom-skills/kavi-all-workbench
python3 scripts/rebuild_index.py
python3 scripts/build_routing.py
```

注意：两脚本无 `--help`，带参数跑会直接执行写文件。catalog 输入源（all-catalog.tsv、chains.jsonl、teams.json 等）已随包带走，不要删。installed_total 为技能计数权威值。

## 4. 验证（装完回报这三项）

```bash
cd ~/workspace/custom-skills/kavi-all-workbench
python3 scripts/search_catalog.py --route "把这个视频字幕改一下"   # 期望 footage-edit 主链（纯字幕修正跳过生成；2026-12-22 成员探讨裁决，补丁见 patches/20261222-subtitle-routing/）
python3 scripts/search_catalog.py --route "查真人带货探店视频提示词" # 期望选中 prompt-library-video
python3 scripts/search_catalog.py --route "做一张菜品GIF"          # 期望 dish-gif，带 ≤2M 停点
```

benchmark 考卷在 `~/workspace/goals/no-api-skills-and-agent-workflow/hidden_files/benchmark/`，固定组期望主链/停点双 100%。

## 5. 运行时依赖（未打包，按需重装）

- HyperFrames 0.10.55：npm 装 hyperframes，走 hyperframes.sh 包装，首渲前 browser ensure。
- Remotion 4.0.550：npm remotion/@remotion/* + react 19。
- Blender 4.2.9 LTS：官方 linux-x64 解包。
- skill-deps-venv：pip 装 ddddocr 1.6.1、captcha_recognizer 1.0.2、manim、duckdb、pymupdf、opencv-headless、playwright、sherpa-onnx、reportlab 等。
- scriptreel / rag-venv / mdpr / motion-prompt / GPT-SoVITS 等隔离运行时按各自 SKILL.md 说明重装；登录类平台技能新机重新登录，cookie 不迁移。
- media-production-runtime 内 venv 与转写/配音模型按 DR-1217 START_HERE.md 重建。

## 6. 使用纪律（随包 AGENTS.md 为准）

复杂任务先用 `search_catalog.py --route "<原话>"` 选唯一主链，读命中的 1–3 项 SKILL.md 正文再动手；短问直答不查库。蜂群并行、自动执行、验证码自动解等纪律见 AGENTS.md/SOUL.md。
