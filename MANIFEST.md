# MANIFEST — 工作流迁移包 2026-12-22

整包 workflow-migration-20261222.tar.zst：961 MB，sha256 `399746c3e53ddefca549e4df919a1a584939b4301ed2f307cb027efd53f6e838`
分卷 11 卷（10×90MB + 61MB），合并 `cat workflow-migration-20261222.part* > workflow-migration-20261222.tar.zst`，合并哈希已验证与整包一致。
包内条目 101,276（含目录），文件 84,005 个，原始大小约 2.0GB。node_modules/venv/__pycache__ 命中 0。

## 内容
- workspace/custom-skills/ 全部技能（含 kavi-all-workbench 34 链/12 专家团/catalog、codex-workbench、提示词四库 prompt-library-image/video/content/pose、lanshu-video-prompt-kit、awesome-muse-prompts、talking-head-script-skill、prisma-render、12 件新登记等）
- workspace/media-production-runtime/（CreativeDR DR-1217 + DR-1216.1 回落，venv/模型已排除）
- workspace/prism-1217-m01/
- home/AGENTS.md、SOUL.md、IDENTITY.md
- 台账 ledger.jsonl、benchmark 考卷、INSTALL.md

## 排除与扫描
- 凭据/密钥/cookie/token、门店数据、私人记忆、媒体素材、tools/ 运行时、node_modules/__pycache__/.git/venv/*.pyc、media-production-runtime 内 venv 与模型均未进包。
- 密钥扫描（私钥头/GitHub PAT/AWS AKIA 模式）：仅 figure-studio/evals 示例占位符 `ghp_EXAM…` 一处，非真实凭据；sealed_token 已在包内脱敏。

## 分享建议
- 先发 guide 安装引导包（INSTALL+MANIFEST+核心工作流入口，约 1.3MB）给每位成员 Muse，让其确认接收方式与磁盘空间。
- 完整包 961MB/11 卷：connection.share 逐卷分享（每卷 90MB），成员收齐后按 INSTALL 合并校验安装；或走私有 GitHub 仓库 Release 分卷。单文件直发大概率超分享上限，不建议。
