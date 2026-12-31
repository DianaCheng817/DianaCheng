# 种植灌溉与农事记录 · 调研智能体 MVP

> 本仓库是《开源创新思维》课程卓越班综合项目的**独立选题仓库**（`planting-agent`），提交历史由课程总仓 `DianaCheng` 的 `planting/` 目录完整抽取而来，只保留与选题相关的代码、文档与证据。线上地址：**https://temporary-activities-about-periodic.trycloudflare.com/**（Cloudflare 隧道指向本机运行的 FastAPI 服务，2026-12-31 实测可用；隧道地址每次重开都会变化，失效时按「部署上线」重开）。

禾丰种植合作社的种植灌溉与农事记录场景，从「想上 AI」到「值得验证的业务需求」的完整调查材料。

- **案例**：灌溉计划与田间真实湿度（原创合成案例）
- **训练平台**：FDE 训练中心 · 集团专题项目 `agriculture-irrigation` · 项目练习 1
- **覆盖阶段**：01 业务挖掘（3 项任务，78 / 72 / 78）、02 现场调研（3 项任务，72 / 72 / 72）
- **资料性质**：合成训练案例，只读核对与人工交接，**不代表真实授权、业务执行或客户验收**

| 项目状态 | 说明 |
| --- | --- |
| 版本 | 产品版本 1.0.0（对应 `config.yaml` 的 `app.version`）；仓库迭代 v0.4.0（对应 Git 标签），阶段演进见 [CHANGELOG.md](CHANGELOG.md) |
| 许可证 | MIT，见 [LICENSE](LICENSE) |
| 测试 | 三层测试（契约 / 领域 / 端到端）全通过，日志入库于 `tests/logs/` |
| 贡献规范 | 提交信息、分支、测试要求见 [CONTRIBUTING.md](CONTRIBUTING.md) |
| 证据 | 界面与贡献证据见 [docs/evidence](docs/evidence/README.md) |

---

## 一句话结论

问题成立，但**不是**「上一套自动灌溉」：首期只做观测解释与灌溉建议、系统只读、异常不驱动执行；
真正要改善的是**异常读数的人工核验闭环**、**现场说明的随单交接**、**多套系统的口径治理**，
而这三件事目前都缺可验证的基线。

---

## 目录结构

```
planting-agent/
├── README.md                      本文件：项目概览与索引
├── docs/                          八份阶段交付文档与商务材料
│   ├── 01-业务挖掘.md              业务机会、现状基线、立项与决策链
│   ├── 02-访谈记录.md              六角色 × 六问访谈记录、角色地图、矛盾陈述
│   ├── 03-现场调研分析.md          四来源收敛表、证据台账、问题清单
│   ├── 04-项目原有资料.md          客户简报、现状信息请求表、访谈问题库、利益相关者资料
│   ├── 05-现状流程图.md            六步主流程 + 5 个判断点（菱形）、异常路径、瓶颈责任人
│   ├── 09-Skill清单.md             九个 Skill 的输入输出与所属 Agent（独立说明文件）
│   └── assets/
│       └── current-state-flow.svg  现状流程图（由脚本生成）
└── src/                           可复现部分
    ├── README.md                   src 目录说明
    ├── raw/                        平台导出报告原件（溯源用，不改动）
    ├── data/process-model.json     流程模型数据（节点 / 异常 / 瓶颈）
    ├── diagram/build_flow_svg.py   SVG 渲染脚本（仅标准库）
    └── tools/check_docs.py         文档自检（证据编号、图片、SVG）
```

仓库迭代标签 v0.4.0 新增的交付目录：

```
planting-agent/
├── tests/                         三层测试（契约 / 领域 / 端到端）与运行日志
│   ├── test_01_contract.py        静态契约：交付物、README 六要素、证据命名
│   ├── test_02_domain.py          领域逻辑：Harness 正负样本、RAG、关卡、兜底
│   ├── test_03_http.py            HTTP 端到端：探活、权限、注册登录、问答
│   ├── run_all.py                 测试总入口，日志写入 tests/logs/
│   └── logs/                      每次运行的完整日志（证据，随仓库提交）
├── docs/
│   ├── 06-测试/测试评估报告.md      测试范围、用例、通过率、失败修复记录
│   └── evidence/                  界面与 Issue/PR 证据（含命名规范）
├── .github/                       Issue 模板与 PR 模板
├── LICENSE                        MIT
├── CONTRIBUTING.md                提交、分支、测试与证据规范
└── CHANGELOG.md                   版本演进记录
```

---

## 阶段文档索引

### 调研与方案（01–05）

| 文档 | 回答的问题 | 核心交付 |
| --- | --- | --- |
| [01 业务挖掘](docs/01-业务挖掘.md) | 哪件真实事件触发了需求？维持现状损失什么？谁批预算、谁能否决？ | 业务机会清单 O1–O4、6 项指标基线卡、项目章程与利益相关者地图 |
| [02 访谈记录](docs/02-访谈记录.md) | 每个岗位怎么讲这件事？谁在什么系统里接手？哪里说法不一致？ | 6 个角色 × 6 问的记录（36 条事实）、角色地图、4 组矛盾对照 |
| [03 现场调研分析](docs/03-现场调研分析.md) | 四份材料是否互相支持？哪些结论还立不住？ | 四来源收敛表、36 条证据台账、P0/P1/P2 问题清单 |
| [04 项目原有资料](docs/04-项目原有资料.md) | 手上到底有哪些原始材料？还缺什么？ | 4 份案例资料全文 + 资料取得状态表 |
| [05 现状流程图](docs/05-现状流程图.md) | 现在的流程怎么走？谁在哪儿做判断、判断失败流向哪？瓶颈在谁手上？ | 现状流程图（SVG + Mermaid，含 5 个判断菱形与是/否分支）、节点表、异常路径表、判断口径表 |

### 实现与测试（06–09）

| 文档 | 回答的问题 | 核心交付 |
| --- | --- | --- |
| [06 技术方案](docs/06-技术方案.md) | 系统怎么分层、数据模型与接口怎么设计？ | 分层架构、接口清单、RAG 与图谱设计（另有 `.docx` 版） |
| [07 智能体提示词](docs/07-智能体提示词.md) | 模型被要求怎么说话？为什么这样约束？ | 系统提示词、输出格式约束、Harness 规则对应关系 |
| [08 项目一页纸](docs/08-项目一页纸.md) | 一页之内怎么讲清这个项目？ | 五要素摘要、价值主张、范围边界 |
| [09 Skill 清单](docs/09-Skill清单.md) | 系统里到底有哪些能力单元？各自输入输出是什么、被谁调用？ | 九个 Skill 的输入 / 输出 / 调用方 / 实现位置 / 权限边界，三个 Agent 的调用链 |
| [测试工具使用报告](测试工具使用报告.md) | 用什么工具测、怎么测、结果如何？ | 三层 23 项用例、64 项在线断言、真实模型调用留痕 |
| [测试评估报告](docs/06-测试/测试评估报告.md) | 测试范围、通过率与失败项怎么记录？ | 三层用例结果、失败修复记录、证据索引 |
| [评审整改对照表](docs/06-测试/整改对照表.md) | 评审提出的每一项问题对应哪里整改？ | 扣分项 → 整改措施 → 可核验证据 |
| [整改执行手册](docs/06-测试/整改执行手册.md) | 剩余整改项怎么按顺序落地？ | 8 项任务的目的 / 步骤 / 验收 / 常见坑 |
| [证据目录登记](docs/evidence/README.md) | 界面与 Issue/PR 截图如何命名和登记？ | 证据命名规范、登记表与对应接口 |

### 商务材料

| 材料 | 回答的问题 | 核心交付 |
| --- | --- | --- |
| [项目一页纸-已填写.csv](docs/项目一页纸-已填写.csv) / [项目一页纸-纯文本.txt](docs/项目一页纸-纯文本.txt) | 一页纸的可编辑版本在哪？ | 五要素摘要的 CSV / 纯文本格式 |
| [报价包](docs/报价包/) | 成本、人天、报价与谈判底线怎么算？ | 成本拆解、人天与单价、Token 月成本、部署方案对比、推荐配置、客户 ROI、正式报价单、谈判底线 |

---

## 关键结论速览

### 业务机会（详见 01）

| 编号 | 机会 | 真正要改善的业务结果 |
| --- | --- | --- |
| O1 | 异常读数识别与人工复核 | 异常提示落到具体地块与观测记录，复核签字后才算数，异常不驱动执行 |
| O2 | 现场说明随单交接 | 便签与群聊里的关键说明挂到业务编号上流转，接手人确认才闭环 |
| O3 | 数据口径治理 | 主编号、事件时间、版本、埋深、面积单位先对齐，歧义记录进人工修复队列 |
| O4 | 验收与反馈闭环 | 按岗位分别计时、固定分母，每周复测后再更新规则版本 |

### 现状基线（详见 01 / 03）

| 指标 | 现状 | 状态 |
| --- | --- | --- |
| 观测汇总工时 | 24 地块 / 每天 60 次观测，人工汇总约 90 分钟 | 单岗位口径，待样本验证 |
| 旱情识别时效 | 平均约 2 天 → 目标半天 | 目标已定，基期与口径未定 |
| 异常读数核验 | 全量人工核验，单次耗时未知 | 待采集 |
| 交接返工 | 便签 / 群聊传递，返工率未知 | 待采集 |
| 质控驳回频次 | 无质控台账 | 待验证假设，不得当基线 |

### 硬边界（全项目通用）

1. 首期只做**观测解释与灌溉建议**，不自动控制泵阀（`f05`、`f32`、`f52`）
2. 所有异常读数**不直接驱动执行**，全部人工核验（`f40`、`f42`）
3. 四类情况强制转人工：传感器拔出误判、资料缺依据、版本冲突、关键系统不可用（`f44`）
4. 交接五要素 + 接手人确认，仅发消息不算完成（`f23`）
5. 最终决定、对外承诺、资产变更须审批人本人确认，禁止借用账号（`f41`）
6. 审计保留六要素，可重建六步链（`f45`）

---

## 证据编号约定

正文里的 `f12`、`f23` 这类编号指**访谈事实编号**（`agriculture-irrigation-f00` … `f55`），共 36 条：

| 区间 | 角色 | 事实类型 |
| --- | --- | --- |
| `f00`–`f05` | 顾明岚 · 合作社负责人 | 业务目标、流程、验收、预算、决策、范围 |
| `f10`–`f15` | 林亦舟 · 田间技术员 | 现场故障样本、工作量、执行条件、复核 |
| `f20`–`f25` | 唐映秋 · 农事计划员 | 流程、资料、权限、交接、规则、升级 |
| `f30`–`f35` | 秦芮 · 农业物联工程师 | 系统、数据质量、读写能力、更新、故障兜底 |
| `f40`–`f45` | 傅景 · 农产品质控员 | 红线、权限、验收、留存、转人工、审计 |
| `f50`–`f55` | 叶书 · 基地经营代表 | 口径分歧、统计规则、范围、投诉、反馈闭环 |

**引用纪律**：只引编号，不用角色名代替事实；编号不存在即视为引用错误（由 `src/tools/check_docs.py` 自动校验）。

---

## 快速开始

```powershell
# 1. 重新生成现状流程图
python src\diagram\build_flow_svg.py

# 2. 提交前自检（证据编号越界、图片缺失、SVG 可解析）
python src\tools\check_docs.py
```

环境要求：Python 3.8+，仅用标准库，无需 pip 安装。

---

## 资料状态与后续

| 项 | 状态 |
| --- | --- |
| 业务挖掘（01 阶段） | 已完成，关卡通过 |
| 现场调研（02 阶段） | 已完成，关卡通过 |
| 需求定义及之后（03–09 阶段） | 未开始 |
| 原始业务凭证（单据、日志、制度原文） | 未取得，全部标注为待补 |

后续进入需求定义阶段前，必须先补上四个 P0 事项：用水计量口径与基期、异常核验签核人、三套系统权威源、交接时限与确认载体。

---

## 智能体服务（FastAPI + RAG + 知识图谱 + Harness + 分层权限）

资料包之外，本仓库提供一个**可运行、可公网访问的调研智能体 MVP**：把 36 条访谈事实与调研文档建成可检索知识库，
模型只能基于召回证据作答，返回前统一过 Harness 合规拦截；按管理员 / 注册用户 / 访客分层授权。

### MVP 构成

| 构成 | 实现 |
| --- | --- |
| ① FastAPI | `app/main.py` + `app/api/`，统一 `ok/data/error` 返回结构，`/docs` 可在线试调 |
| ② Harness | `app/harness/`，H2–H8 八条规则加权评分，未通过即阻断并回退证据模板 |
| ③ 知识库：RAG + LLM + Wiki | `app/rag/` 文档切块与召回；`app/llm/` 本地 Ollama / 远程兼容接口 / 模板降级三通道；`app/kg/` 知识图谱提供 Wiki 视角（角色、事实、机会、指标、流程） |
| ④ 分层权限 | `app/auth/`，管理员 admin（SaaS：用户管理、图谱维护、审计、Harness 测试台）、注册用户 user（问答、关卡答卷）、访客 guest（只读浏览 Wiki / 图谱 / 检索预览） |
| ⑤ 在线网址 | 容器化部署，托管平台注入 `PORT` 即可对外访问；见下文「部署上线」 |

### 前端工作台（登录 + 十页）

- **入口分离**：`/login` 是独立登录 / 注册页（左品牌说明 + 右表单 + 演示账号 + 「以访客身份浏览」），页头不再挂登录框；`/` 是登录后的工作台。
- **工作台形态**：左侧固定导航（工作台 / 知识库 / 质量与合规 / 系统管理四组）+ 右侧内容区，按角色动态显隐菜单。
- **十个页面**：总览、智能问答、关卡答卷、Wiki 浏览、知识图谱、检索预览、Harness 测试台、用户管理、事实与图谱维护、审计日志。
- **知识图谱**：ECharts 力导向图，8 类节点（访谈角色 / 访谈事实 / 指标基线 / 业务机会 / 硬边界规则 / 决策链 / 待补事项 / 现状流程）分色，图例可筛选，点击节点下钻关联；「待补事项」默认收起，避免无连线节点散落。
- **问答可信化**：先检索、再判「有无依据」（`rag.min_overlap`），无依据直接明确拒答并给覆盖主题与建议问法；有依据也必须带 `fNN` 引用，否则补引用脚注；未过 Harness 整段回退证据模板。
- 前端资源全部本地打包（`echarts.min.js` 随仓库提交），不依赖 CDN，内网 / 弱网可演示。

### 目录结构（服务侧）

```
planting-agent/
├── app/
│   ├── main.py               # FastAPI 入口，lifespan 加载图谱 / RAG 索引 / 初始化管理员
│   ├── api/
│   │   ├── routes.py         # 知识图谱、关卡生成、Harness 校验路由
│   │   ├── auth_routes.py    # 注册、登录、用户管理、角色调整、审计日志
│   │   ├── chat_routes.py    # RAG 检索预览与问答接口
│   │   └── skill_routes.py   # Skill / Agent 清单（公开只读）
│   ├── core/                 # 配置、统一返回结构、异常、日志
│   ├── kg/                   # 知识图谱（networkx + JSON 持久化）
│   ├── rag/                  # 文档切块、词元打分检索（轻量本地方案）
│   ├── llm/                  # Ollama 客户端 + 统一模型门面（兼容 OpenAI 协议）
│   ├── harness/              # 合规规则与加权评分
│   ├── services/             # 提示词编排、关卡生成、RAG 问答服务
│   ├── skills/               # Skill / Agent 登记表（唯一事实源，见 docs/09）
│   ├── auth/                 # 密码哈希、JWT 令牌、用户台账、鉴权依赖
│   └── static/
│       ├── login.html        # 独立登录 / 注册页
│       ├── index.html        # 工作台外壳（侧边导航 + 十个页面）
│       └── assets/           # theme.css 设计系统、app.js 工作台逻辑、login.js、echarts.min.js
├── config.yaml               # 唯一配置源（模型地址、路径、规则词表、权限、RAG）
├── Dockerfile                # 容器化部署文件
├── .env.example              # 环境变量样例（密钥不入库）
└── scripts/verify.py         # 阶段验证脚本（离线 + --online 在线两组断言）
```

### Skill 层（Agent 负责编排，Skill 承担能力）

老师反馈「README 没有明确写出 Skill」，本版补齐：**Skill 是能力单元，Agent 只是编排者**。
九个 Skill 全部登记在 `app/skills/registry.py`（唯一事实源），`docs/09-Skill清单.md` 逐个说明输入输出与权限边界，
`GET /api/skills` 可在线核对，`scripts/verify.py` 第 6 组负责断言，三处引用同一份登记表，不会各说各话。

| Skill | 中文名 | 输入 | 输出 | 被哪个 Agent 调用 | 对外入口 |
| --- | --- | --- | --- | --- | --- |
| `evidence_retrieve` | 证据检索 | `query`、`top_k` | `chunks`（含 `score`） | 问答 Agent | `GET /api/rag/search` |
| `fact_lookup` | 访谈事实查询 | `evidence_id`、`role`、`keyword`、`node_type` | `fact`、`facts`、`evidence_index` | 答卷 Agent、问答 Agent | `GET /api/kg/facts/{id}`、`/api/kg/search`、`/api/kg/evidence` |
| `kg_wiki` | 知识图谱 Wiki 视图 | `role_name`、`node_id`、`node_type` | `roles`、`related`、`stats` | 问答 Agent | `GET /api/kg/roles`、`/api/kg/stats`、`/api/kg/opportunities`、`/api/kg/metrics` |
| `qa_answer` | 知识问答 | `question`、`force_template` | `answer`、`sources`、`source`、`harness` | 问答 Agent | `POST /api/chat` |
| `stage_answer` | 关卡答卷生成 | `task_key`、`extra_question`、`force_template` | `content`、`source`、`length`、`harness` | 答卷 Agent | `POST /api/generate` |
| `harness_check` | Harness 合规校验 | `text` | `passed`、`score`、`blocked`、`results`、`suggestions` | 问答 Agent、答卷 Agent、维护 Agent | `POST /api/harness/check` |
| `fact_write` | 人工确认事实写入 | `evidence_id`、`role`、`category`、`text`、`confirmed` | `fact` | 维护 Agent | `POST /api/kg/facts` |
| `auth_guard` | 分层权限校验 | `authorization`、`roles` | `current`、`error` | 问答 Agent、答卷 Agent、维护 Agent | 受保护接口的前置依赖 |
| `audit_log` | 审计留痕 | `username`、`action`、`detail` | `records` | 维护 Agent | `GET /api/admin/audit` |

三个 Agent 的调用链（Agent 自己不做判断，只按固定顺序调 Skill）：

| Agent | 面向 | 入口 | 调用链 |
| --- | --- | --- | --- |
| 问答 Agent | 注册用户、管理员 | `POST /api/chat` | `evidence_retrieve` → `qa_answer`（内部调 `harness_check`，未通过回退证据模板）→ `harness_check` |
| 答卷 Agent | 注册用户、管理员 | `POST /api/generate` | `fact_lookup` → `stage_answer`（内部调 `harness_check`）→ `harness_check` |
| 维护 Agent | 管理员 | `POST /api/kg/facts` | `auth_guard` → `harness_check` → `fact_write` → `audit_log` |

三点说明，避免把能力说大：

1. 这是**单服务内的能力分层**，不是多智能体系统：三个 Agent 共享同一份图谱与同一套 Harness，不在 Agent 之间互相调用。
2. 只有维护 Agent 具备写能力，且必须 `confirmed=true`（人工确认）才写入，写入即落盘并留痕——没有「模型自己往库里加内容」的路径。
3. 九个 Skill 一一对应仓库里已有的实现（见 [09-Skill清单](docs/09-Skill清单.md) 的「实现位置」列），没有为凑数虚构能力；构建脚本、文档自检脚本不算 Skill。

```powershell
curl http://127.0.0.1:8000/api/skills                # 全部 Skill（名称 / 输入输出 / 调用方）
curl http://127.0.0.1:8000/api/skills/harness_check  # 单个 Skill 的完整定义
curl http://127.0.0.1:8000/api/agents                # 三个 Agent 及其 Skill 调用链
```

### 本地启动

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

- 前端页面：<http://127.0.0.1:8000/>
- 接口文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>
- 模型名须与 `ollama list` 完全一致；本地无 Ollama 时自动降级模板引擎，服务不中断。

### 依赖清单

| 类别 | 依赖 | 说明 |
| --- | --- | --- |
| 运行环境 | Python 3.11+（实测 3.13.16） | 标准库之外无系统级依赖 |
| Python 包 | 见 [`requirements.txt`](requirements.txt)：`fastapi`、`uvicorn`、`pyyaml`、`networkx`、`httpx`、`python-multipart` | `pip install -r requirements.txt` 一次安装 |
| 模型通道 | 本地 [Ollama](https://ollama.com/) + `qwen3:0.6b` | **本项目只用 Ollama，不接任何云端模型 API**；未安装时自动走证据模板 |
| 前端 | 无构建链 | `echarts.min.js` 已随仓库打包，离线可用 |
| 存储 | 本地 JSON 文件 | `kg_store/irrigation_kg.json`（图谱派生数据）、`data/`（用户台账与审计），均在 `.gitignore` |

### 账号与权限矩阵

| 角色 | 能力 |
| --- | --- |
| 访客 guest | 总览、Wiki 浏览、知识图谱、检索预览、Harness 测试台（只读）；不可问答与生成 |
| 注册用户 user | 访客全部能力 + 发起 RAG 问答、生成关卡答卷 |
| 管理员 admin | 用户全部能力 + 用户管理、事实与图谱维护、审计日志 |

进入方式：`/login` 登录或注册，或点击页面上的「以访客身份浏览」（等价于 `/?guest=1`）。
菜单按角色渲染，访客看不到「智能问答 / 关卡答卷 / 系统管理」三组入口，避免用越权报错当演示。

- 首次启动自动初始化管理员：账号取环境变量 `ADMIN_USERNAME`（缺省 `admin`），密码取 `ADMIN_PASSWORD`；
  未配置时使用演示密码 `admin123`，**上线前必须通过环境变量替换**。
- 自助注册受 `config.yaml` 的 `auth.allow_register` 开关控制；注册用户默认为 `user` 角色。

### 主要接口

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| GET | `/health` | 公开 | 服务状态、图谱规模、模型通道 |
| GET | `/api/kg/roles` `/api/kg/facts/{id}` `/api/kg/opportunities` `/api/kg/metrics` | 公开 | Wiki 知识查询 |
| GET | `/api/kg/graph` `/api/kg/nodes/{type}` `/api/kg/related/{id}` | 公开 | 知识图谱全量节点 / 边、按类型取节点、节点关联下钻 |
| GET | `/api/system/info` | 公开 | 图谱规模、RAG 索引规模、模型通道、用户数 |
| GET | `/api/kg/search` `/api/rag/search` | 公开 | 事实 / 文档块检索 |
| POST | `/api/auth/register` `/api/auth/login` | 公开 | 注册 / 登录，返回令牌 |
| GET | `/api/auth/me` | 登录 | 当前用户信息 |
| POST | `/api/chat` | user / admin | RAG 问答（检索 → 生成 → Harness → 兜底） |
| POST | `/api/generate` | user / admin | 生成指定关卡答卷 |
| POST | `/api/harness/check` | 公开 | 文本合规校验 |
| GET | `/api/skills` `/api/skills/{name}` `/api/agents` | 公开 | Skill 清单、单个 Skill 定义、Agent 调用链（文档自证入口） |
| POST | `/api/kg/facts` | admin | 人工确认后新增事实 |
| GET | `/api/admin/users` `/api/admin/audit` | admin | 用户清单 / 审计日志 |
| POST | `/api/admin/users/{username}/role` | admin | 调整用户角色 |

### 配置与环境变量

所有密钥、模型地址只允许出现在 `config.yaml` 或环境变量，禁止硬编码进代码。敏感项优先取环境变量：

| 环境变量 | 作用 |
| --- | --- |
| `JWT_SECRET` | 登录令牌签名密钥，生产必须设置随机长字符串 |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | 初始管理员账号密码（仅首次写入台账） |
| `REMOTE_LLM_ENABLED` / `REMOTE_LLM_BASE_URL` / `OPENAI_API_KEY` / `REMOTE_LLM_MODEL` | 云端远程兼容模型通道 |
| `OLLAMA_ENABLED` / `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | 本地 Ollama 通道覆盖 |

样例见 `.env.example`。

### 部署上线

| 项 | 当前状态 |
| --- | --- |
| 线上地址 | **https://temporary-activities-about-periodic.trycloudflare.com/**（2026-12-31 实测可用） |
| 部署形态 | 本机 FastAPI 服务（`python run.py --port 8000`）+ Cloudflare 临时隧道，**不使用独立服务器 / 云主机** |
| 部署日期 | 2026-11-19 首次上线（Railway）；2026-12 试用到期；2026-12-31 改为「本机 + 隧道」重新对外开放 |
| 健康检查 | `/health` 返回 200，图谱 78 节点 / 84 边；`/api/skills` 返回 9 个 Skill；`/api/agents` 返回 3 个 Agent |
| 可用范围 | 首页 `/`、登录页 `/login`、`/docs`、`/api/*` 全部公网可达，注册 → 登录 → 问答链路已实测通过 |
| 已知限制 | 隧道地址随重启变化；关闭本机服务或关机即失效；无 SLA、不做长期托管 |
| 备选方案 | Railway（试用到期，需付费升级）、Render（需绑卡做 $1 验证）、Hugging Face（Docker Space 需 PRO）、Koyeb（已停止新部署）——免费额度均已收紧，故回到本机 + 隧道 |

> 为什么不租独立服务器：本项目是单进程 FastAPI + 本地文件存储（`kg_store/`、`data/users.json`），
> 日常演示与评审访问量极小，一台普通电脑即可承载，省掉服务器费用与运维；
> 公网入口由 Cloudflare 隧道提供，**服务或隧道进程停止即不可访问**，重开时地址会变；
> 本机装好 Ollama 时问答走 `qwen3:0.6b`，未装时自动回退证据模板，服务不中断；
> 环境变量：`JWT_SECRET`（必须随机）、`ADMIN_USERNAME`、`ADMIN_PASSWORD` 由 `config.yaml` 或环境变量提供，不入库。

容器方式：

```bash
docker build -t planting-agent .
docker run -p 8000:8000 --env-file .env planting-agent
```

托管平台（Railway / Render）：
1. 推送本仓库后新建服务，构建命令 `pip install -r requirements.txt`，启动命令 `uvicorn app.main:app --host 0.0.0.0 --port ${PORT}`；
2. 在平台环境变量中配置 `JWT_SECRET`、`ADMIN_USERNAME`、`ADMIN_PASSWORD`，按需配置远程模型；
3. 平台分配的公网地址即 MVP 可访问网址；本地无 Ollama 时问答自动走证据模板，不影响服务可用性。

**Render 备选方案（未启用，本仓库已内置 `render.yaml` 蓝图作为迁移备份）**：

1. 用 GitHub 账号登录 <https://render.com>，进入 Dashboard → New → **Blueprint**；
2. 授权 Render 访问 `DianaCheng817/planting-agent`，选择本仓库；
3. Render 读取蓝图后自动创建名为 `planting-agent` 的免费 Web 服务（构建根目录即仓库根）；
4. 在服务的 Environment 页补齐 `ADMIN_USERNAME`、`ADMIN_PASSWORD`（蓝图已自动注入随机 `JWT_SECRET`），按需配置远程模型；
5. 若启用备选方案，Render 会分配形如 `https://planting-agent-xxxx.onrender.com` 的公网地址（当前对外入口是本机 + 隧道，本项仅作迁移备份启用）；
6. 打开该地址验证：首页 `/`、`/docs`、`/health`、Wiki 浏览、注册登录与问答链路。

**Railway 部署步骤（恢复线上时再走一遍）**：

1. 用 GitHub / Google / 邮箱登录 <https://railway.com>；
2. New Project → **Deploy from GitHub repo** → 授权并选择 `DianaCheng817/planting-agent`；
3. 仓库根目录即服务根目录（Root Directory 留空），Railway 会用 `Dockerfile` 自动构建；
4. 在服务的 Variables 页添加 `ADMIN_USERNAME`、`ADMIN_PASSWORD`、`JWT_SECRET`（随机长串）；
5. Settings → Networking → Generate Domain，生成形如 `https://xxx.railway.app` 的公网地址；
6. 打开该地址验证首页、`/docs`、`/health`、Wiki 与问答链路。

> 部署 prerequisite：需要一个 Render / Railway 平台账号并在网页完成 GitHub 授权。
> 账号授权属于平台侧人工操作，脚本无法代劳；未配置平台账号时，本地 `python run.py` 完全可用。
> 免费套餐首次部署有冷启动，首次访问可能等待 30–60 秒。

**原公网 MVP 网址（已暂停，记录保留备查）**：

| 项目 | 内容 |
|---|---|
| 公网首页（原） | ~~https://planting-agent-production.up.railway.app/~~ 当前返回 `Application not found` |
| 接口文档（原） | ~~https://planting-agent-production.up.railway.app/docs~~ |
| 健康检查（原） | ~~https://planting-agent-production.up.railway.app/health~~ |
| 托管平台 | Railway（账号 DianaCheng817，项目 `planting-agent`，production 环境；试用到期后服务离线） |
| 部署方式 | 连接 GitHub 仓库 `DianaCheng817/planting-agent` 的 `main` 分支，Root Directory = 仓库根，NIXPACKS 构建，自动部署（push 即更新） |
| 实测结果 | 暂停前实测：首页 / `/health` / `/docs` / `/openapi.json` 均 HTTP 200；注册→登录→问答（Harness 100 分、证据 f02/f40）→Wiki 溯源 f12→越权拦截，全链路公网通过 |
| 首页截图 | `screenshots/mvp-railway-permanent.png` |

> 该地址曾是平台分配的固定域名，**试用期到期后不再可用**，访问返回 `Application not found`；此段仅作部署演进记录，当前可访问地址以上方「部署上线」表为准。
> 关键修复：平台注入 `PORT` 环境变量，启动命令必须用 `sh -c 'exec uvicorn ... --port $PORT'` 做 shell 展开（见 `Dockerfile` 与 `scripts/expose_public.bat`）。
> 管理员账号：`admin` / `admin123`（`data/users.json` 中已存在；首次启动也可用 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 注入初始账号）。

**当前公网演示入口（本机服务 + Cloudflare 隧道，使用中）**：

| 项目 | 内容 |
|---|---|
| 公网首页 | **https://temporary-activities-about-periodic.trycloudflare.com/** |
| 接口文档 | <https://temporary-activities-about-periodic.trycloudflare.com/docs> |
| 健康检查 | <https://temporary-activities-about-periodic.trycloudflare.com/health> |
| 部署形态 | 本机 `python run.py --port 8000` + `cloudflared tunnel --url http://127.0.0.1:8000 --protocol http2`（不占用独立服务器） |
| 实测（2026-12-31） | `/` 200、`/login` 200、`/docs` 200、`/health` 200（78 节点 / 84 边）、`/api/skills` 200（9 个 Skill）、`/api/agents` 200（3 个 Agent）、`admin` / `admin123` 登录成功、`POST /api/chat` 返回带证据的回答 |

> 隧道地址由 Cloudflare 随机分配，**重启后以新地址为准**；依赖本机服务与隧道进程，关机即失效。
> 一键启动：双击 `scripts\expose_public.bat`（先 `pip install -r requirements.txt`，并把 `cloudflared.exe` 放进 `scripts/`）。

### 验证与产出

```powershell
python tests\run_all.py             # 三层测试总入口，日志落盘 tests/logs/
python scripts\verify.py            # 离线验证：配置 / 图谱 / Harness / 关卡 / RAG / 鉴权 / Skill 层 / 问答模板
python scripts\verify.py --online   # 在线验证：额外覆盖 HTTP 接口、权限拦截、登录与问答
python scripts\build_docx.py        # 技术方案 md -> docx
python src\tools\check_docs.py      # 原有文档自检（证据编号、图片、SVG）
```

### 设计取舍一句话

不做「更聪明的模型」，做「不会编造的流程」：检索只召回已归档证据，模型输出先过 Harness，
未通过即丢弃并改走证据模板，因此不合规内容永远不会到达调用方。

---

## 测试与验证

测试全部基于 Python 标准库 `unittest`，不额外引入测试框架；依赖仅 `requirements.txt` 所列运行包。
面向课程提交的测试说明见根目录 **[测试工具使用报告.md](测试工具使用报告.md)**（工具与版本、测试对象、执行步骤、结果、结果截图、结论）。

```powershell
python tests\run_all.py                 # 全部用例
python tests\run_all.py -p "test_03*"   # 只跑 HTTP 端到端
```

| 层次 | 文件 | 需要启动服务 | 覆盖 |
| --- | --- | --- | --- |
| 静态契约 | `tests/test_01_contract.py` | 否 | 交付物清单、README 六要素、文档编号、证据命名、LICENSE、密钥泄漏、Dockerfile、体积红线 |
| 领域逻辑 | `tests/test_02_domain.py` | 否 | `verify.py` 全量通过、Harness 正负样本、RAG 召回、六关卡生成、模板兜底 |
| HTTP 端到端 | `tests/test_03_http.py` | 自动拉起 8123 端口 | 探活、首页、Wiki 只读、公开检索、未登录拦截、注册→登录→问答、Harness 接口 |

- 每次运行的完整日志写入 `tests/logs/run-*.log` 并随仓库提交，作为「真实运行过」的证据；
- 真实模型调用留痕写入 `logs/agent-trace.jsonl`（模型名、通道、耗时、召回证据、合规得分），可用 `python scripts\llm_trace.py` 复现；
- 测试明细与失败修复记录见 [`docs/06-测试/测试评估报告.md`](docs/06-测试/测试评估报告.md)；
- 测试约定与已知限制见 [`tests/README.md`](tests/README.md)。

## 已知局限

1. **未接真实业务数据**：36 条事实与全部基线数值来自合成训练案例，量化结论均标「待样本验证」，不得当作客户承诺；
2. **模型能力弱**：本地 Ollama 使用 `qwen3:0.6b` 小模型，复杂推理易漂移，因此输出必须过 Harness；
   **本项目只用本地 Ollama、不接任何云端 API**，线上 Railway 容器内没有模型，问答自动走证据模板，
   表现为「只复述知识库证据 + 无依据即拒答」。真实模型调用的实测留痕见 `logs/agent-trace.jsonl`（本地环境产生）；
3. **RAG 为轻量实现**：词元打分检索，未接向量库，长文档召回精度有限，`top_k` 固定 5；
4. **部署依赖免费额度**：Render / Railway 免费实例会休眠，首次访问需等待 30–60 秒冷启动；
5. **测试覆盖不均**：后端接口与领域逻辑有自动化用例，前端交互仅做可访问性检查，无 UI 自动化；
6. **开源贡献证据待补**：Issue / PR 记录需真实提交后截图归档，当前 `docs/evidence` 仅登记待补计划。

## 许可证

本项目采用 [MIT 许可证](LICENSE)，Copyright (c) 2026 成御萌 (DianaCheng, f25011102)。

文档中的企业、角色、数值均为合成训练案例，引用或二次分发请保留本声明与免责声明。

---

## 免责声明

本项目为 FDE 训练中心的合成训练案例，角色、企业、数字均为虚构。
文档中的一切损失金额、频次、耗时均为**待验证假设**，不得作为对真实客户的价值承诺或验收依据。
