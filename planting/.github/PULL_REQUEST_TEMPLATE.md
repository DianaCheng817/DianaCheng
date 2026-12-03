## 改了什么

<!-- 用 1–3 条说明本次改动 -->

## 为什么改

<!-- 对应 Issue 编号：closes #xx -->

## 怎么验证

<!-- 贴命令与结果摘要，不要只写「已测试」 -->

```powershell
python tests\run_all.py
```

## 自查清单

- [ ] `python tests\run_all.py` 全绿，日志已随提交入库
- [ ] 新增接口有对应端到端用例
- [ ] 新增 Harness 规则有正负样本
- [ ] `docs/` 相关文档已同步
- [ ] `CHANGELOG.md` 已更新
- [ ] 未提交 `.env`、`data/`、`kg_store/` 等运行时产物
- [ ] 提交信息符合 Conventional Commits
