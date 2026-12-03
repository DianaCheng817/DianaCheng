# 版本记录

本项目遵循[语义化版本](https://semver.org/lang/zh-CN/)：`主版本.次版本.修订号`。
每个阶段对应一个 Git 标签，标签内容即该阶段可核验的交付物。

> 版本说明：`v0.x` 为仓库迭代版本（阶段交付），`1.0.0` 为应用产品版本（`config.yaml` 中的 `app.version`），两者独立演进。

## [v0.4.0] - 2026-12-03 · 测试与开源规范

### 新增
- `tests/` 测试套件：静态契约、领域逻辑、HTTP 端到端三层共 3 个测试模块
- `tests/run_all.py` 测试总入口，结果自动落盘 `tests/logs/run-*.log`
- `docs/06-测试/测试评估报告.md`：范围、用例、通过率、失败项与修复记录
- `docs/evidence/` 证据目录与命名规范（`ui-` / `issue-` / `pr-` 前缀）
- `LICENSE`（MIT）、`CONTRIBUTING.md`、`.github` Issue 与 PR 模板
- README 增加「测试」「已知局限」「许可证」三节

### 变更
- 测试日志加入 `.gitignore` 白名单，日志作为证据随仓库提交

## [v0.3.0] - 2026-11-19 · 可运行 MVP 与部署

### 新增
- FastAPI 服务骨架：`app/api`、`app/core`、`app/auth`、`app/rag`、`app/kg`、`app/harness`、`app/services`
- 分层权限（admin / user / guest）与审计日志
- RAG 检索 + 知识图谱 Wiki + Harness 八条规则加权校验
- `Dockerfile`、`render.yaml`、`.env.example` 与一键部署说明

## [v0.2.0] - 2026-11-12 · 调研智能体 v1.0

### 新增
- 本地 Ollama 调用通道与模板降级兜底
- 知识图谱种子数据（6 角色 / 36 事实 / 6 指标 / 4 机会）
- `scripts/verify.py` 阶段验证脚本（离线 + 在线两组断言）

## [v0.1.0] - 2026-11-05 · 业务挖掘与现场调研

### 新增
- `docs/01`–`docs/05`：业务挖掘、访谈记录、现场调研分析、项目原有资料、现状流程图
- `src/`：流程模型 JSON、SVG 渲染脚本、文档自检脚本
- 证据编号体系 `f00`–`f55` 与引用纪律

---

## 未发布

- [ ] 补充与上游开源项目交互的 Issue / PR 记录（当前仅有本地合规自查）
- [ ] 接入真实业务凭证后的基线复测
