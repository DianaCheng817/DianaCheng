# 贡献指南

本仓库是单人课程项目，但仍按开源项目的最小协作规范组织，便于第三方核验与后续接手。

## 一、目录约定

| 目录 | 放什么 | 不放什么 |
| --- | --- | --- |
| `app/` | 可运行的服务代码，按 api / core / auth / rag / kg / harness / services 分层 | 一次性脚本、实验代码 |
| `docs/` | 01–07 阶段交付文档、`06-测试/` 测试报告、`evidence/` 证据图片 | 草稿、截图原图 |
| `tests/` | 三层测试与运行日志 | 手工临时验证脚本 |
| `scripts/` | 阶段验证、文档构建等可复现脚本 | 业务逻辑 |
| `src/` | 资料溯源用的原始导出件与图表生成脚本 | 服务运行时依赖 |

新增文件先问一句：它属于「可运行代码」「可核验文档」还是「证据」？三者之外的内容不进本仓库。

## 二、提交规范

采用 Conventional Commits，格式：`类型(范围): 做了什么`。

| 类型 | 用途 | 示例 |
| --- | --- | --- |
| `feat` | 新增功能 | `feat(rag): 增加关键词权重可配置` |
| `fix` | 修复缺陷 | `fix(auth): 修复过期令牌仍可解码` |
| `docs` | 文档变更 | `docs(06-测试): 补充失败项修复记录` |
| `test` | 测试相关 | `test(http): 增加未登录拦截用例` |
| `chore` | 构建、依赖、配置 | `chore: 锁定 requirements 版本` |
| `refactor` | 不改变行为的重构 | `refactor(harness): 抽出规则注册表` |

硬性要求：

1. 一次提交只做一件事，禁止 `Add files via upload` 这类无信息提交；
2. 提交前必须通过 `python tests/run_all.py`；
3. 涉及评分维度的改动（业务文档、架构、部署）单独提交，便于回溯；
4. 每个阶段结束打标签，见 `CHANGELOG.md`。

## 三、分支策略

- `main`：始终可运行，受保护，不直接推送大改动；
- `feat/<主题>`：功能开发，完成后合并回 `main`；
- `fix/<主题>`：缺陷修复，合并前补齐回归用例。

## 四、测试要求

```powershell
python tests\run_all.py                 # 全部用例，日志写入 tests/logs/
python tests\run_all.py -p "test_03*"   # 只跑 HTTP 端到端
python scripts\verify.py --online       # 服务已启动时的接口验证
```

- 新增接口必须同时补一条端到端用例；
- 修改 Harness 规则必须补正负样本各一条；
- 测试日志随提交入库，作为「真实运行过」的证据。

## 五、Issue 与 PR

- 缺陷用 `.github/ISSUE_TEMPLATE/bug_report.md`，功能用 `feature_request.md`；
- PR 描述需写清：改了什么、为什么改、怎么验证、影响哪些文档；
- PR 合并前自查清单见 `.github/PULL_REQUEST_TEMPLATE.md`。

## 六、文档与证据

- 阶段文档命名 `编号-主题.md`，编号不跳号；
- 截图统一放 `docs/evidence/`，命名规则见该目录 README；
- 引用访谈事实只写编号（`f12`），不得用角色名替代，`src/tools/check_docs.py` 会自动校验。
