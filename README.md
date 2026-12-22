# 完整工作流迁移包 2026-12-22

961MB，11 卷（part00–part10），84,005 文件。含全部技能、34 条工作流链、12 个专家团、提示词四库、CreativeDR DR-1217、PRISM-1217 M01、安装说明。

不含：账号凭据、门店经营数据、私人记忆、媒体素材、运行时大包。

## 下载与合并

```bash
git clone https://github.com/huangchuang1996-debug/migration-20261221-workflow.git
cd migration-20261221-workflow
cat workflow-migration-20261222.part* > workflow-migration-20261222.tar.zst
sha256sum workflow-migration-20261222.tar.zst
# 应为 399746c3e53ddefca549e4df919a1a584939b4301ed2f307cb027efd53f6e838
```

然后按 `INSTALL.md` 解包、重建索引、跑路由样例验证。分卷校验见 `SHA256SUMS.txt`，包内清单见 `MANIFEST.md`。
