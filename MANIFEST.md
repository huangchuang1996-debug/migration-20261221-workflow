# MANIFEST — 工作流迁移包 2026-12-21

整包：workflow-migration-20261221.tar.zst，715 MB，sha256 `2a7caf72eca18d5e0754afb30ab1447a05b2a9366d0abcad667ddea5bcb9f03e`
分卷 8 卷（每卷 ≤90MB，GitHub 单文件上限 100MB 强制分卷），合并：`cat workflow-migration-20261221.part* > workflow-migration-20261221.tar.zst`
包内条目 61,287（含目录），文件 53,219 个。

## 内容
| 部分 | 文件数 | 原始大小 |
|---|---|---|
| workspace/custom-skills/（2,294 件技能，含 kavi-all-workbench 34 链/12 专家团/catalog、codex-workbench） | 48,471 | 1,160 MB |
| workspace/media-production-runtime/（CreativeDR DR-1217 + DR-1216.1） | 4,728 | 112 MB |
| workspace/prism-1217-m01/ | 9 | 15 KB |
| home/AGENTS.md、SOUL.md、IDENTITY.md | 3 | — |
| 台账 ledger.jsonl、34 链终表、benchmark 考卷、INSTALL.md | 8 | — |

## 分卷 sha256
| 卷 | 大小 | sha256 |
|---|---|---|
| workflow-migration-20261221.part00 | 94.4 MB | 4590668ad267f22f3fc3d421941dd4eedc08e6418c09b1dae934e454525b0389 |
| workflow-migration-20261221.part01 | 94.4 MB | 318a60dc49fc7ac0e227688c8012b5ba169d6bad94de2379b630d478a9e545b6 |
| workflow-migration-20261221.part02 | 94.4 MB | 6cf083b3faa354e54d4fbb72e9ad4d3ec3542b55fbb7d042e798a947b66e4f96 |
| workflow-migration-20261221.part03 | 94.4 MB | 4cd6444faf8923f89c56c772d0fdfe9e7ab716bb0e57bf6629cafbab165a8f92 |
| workflow-migration-20261221.part04 | 94.4 MB | c7a35f68bf568466ff24db6df294ca4c46d63c86e869954afdd574f81138ac4e |
| workflow-migration-20261221.part05 | 94.4 MB | 63f499d37cf77e5ab5de2d9e8751f0b981c5353f2a2e8e1d647382da4bda4eb5 |
| workflow-migration-20261221.part06 | 94.4 MB | b818455eaf88727a68c17d87f171d63a002413a2f4ff62401443ccdd369b1405 |
| workflow-migration-20261221.part07 | 88.3 MB | 944a35b84c46e77b6d44c7f5db2a0ba7b3ed9800f105e37e00800eef820b5333 |

## 排除（未进包）
- 凭据/密钥/cookie/token：扫描 62,582 文件，无真实私钥/AWS/GitHub PAT；gsap-explainer 现存仅占位符
- 脱敏：remotion 文档示例 api-key（32 位 hex）、video-shotcraft README sealed_token 包内改为 REDACTED
- 五店经营数据、brain 蒸馏包、媒体素材
- ~/workspace/tools/ 运行时大包约 33.5G（venv/模型/二进制）：只在 INSTALL.md 写重装清单
- media-production-runtime 内 venv 与模型（faster-whisper/piper 等约 2G）
- node_modules/__pycache__/.git/venv/*.pyc 缓存
- platform-login 登录态、cobalt keys.json（不在打包范围内，未触碰）
