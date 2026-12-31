# 09 Skill 清单与 Agent 编排

> 一句话：**Agent 是编排者，Skill 才是能力单元**。本文件逐个列出 9 个 Skill 的名称、输入、输出、被哪个 Agent 调用、
> 真实实现位置与权限边界，供老师与接手人直接核对。

- **唯一事实源**：`app/skills/registry.py`（本文件与 README 的表格均由它派生，不手抄）
- **在线核对入口**：`GET /api/skills`、`GET /api/skills/{name}`、`GET /api/agents`（公开只读）
- **自动断言**：`scripts/verify.py` 第 6 组「Skill 层登记」，字段缺失、调用方越界、实现文件不存在都会判失败

---

## 1 概念边界（先划清，避免把话说大）

| 概念 | 定义 | 在本项目里的具体所指 |
| --- | --- | --- |
| Skill | 单一职责的能力单元，有明确输入输出，可被多个 Agent 复用 | 9 个运行时能力，登记在 `registry.py`，如证据检索、答卷生成、合规校验 |
| Agent | 编排者，本身不做业务判断，只按固定顺序调用 Skill | 3 个服务门面：问答 Agent、答卷 Agent、维护 Agent |
| 不是 Skill 的东西 | 构建/自检脚本、一次性数据加工 | `src/tools/check_docs.py`、`src/diagram/build_flow_svg.py`、`scripts/build_docx.py`、报价包脚本 |

**说明**：本项目是**单服务内的能力分层**，不是多智能体系统。三个 Agent 共享同一份知识图谱与同一套 Harness，
区别只在「调用哪几个 Skill、按什么顺序、要求什么权限」，因此不存在 Agent 之间互相调用或协商的环节。

---

## 2 九个 Skill 总览

| # | Skill | 中文名 | 分组 | 输入（摘要） | 输出（摘要） | 被哪个 Agent 调用 | 对外入口 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `evidence_retrieve` | 证据检索 | 检索与知识 | `query`、`top_k` | `chunks`（含 `score`） | 问答 Agent | `GET /api/rag/search` |
| 2 | `fact_lookup` | 访谈事实查询 | 检索与知识 | `evidence_id`、`role`、`keyword`、`node_type` | `fact`、`facts`、`evidence_index` | 答卷 Agent、问答 Agent | `GET /api/kg/facts/{id}`、`/api/kg/roles/{name}/facts`、`/api/kg/search`、`/api/kg/evidence` |
| 3 | `kg_wiki` | 知识图谱 Wiki 视图 | 检索与知识 | `role_name`、`node_id`、`node_type` | `roles`、`related`、`stats` | 问答 Agent | `GET /api/kg/roles`、`/api/kg/stats`、`/api/kg/opportunities`、`/api/kg/metrics` |
| 4 | `qa_answer` | 知识问答 | 生成 | `question`、`force_template` | `answer`、`sources`、`source`、`harness` | 问答 Agent | `POST /api/chat` |
| 5 | `stage_answer` | 关卡答卷生成 | 生成 | `task_key`、`extra_question`、`force_template` | `content`、`source`、`length`、`harness` | 答卷 Agent | `POST /api/generate`（任务清单 `GET /api/tasks`） |
| 6 | `harness_check` | Harness 合规校验 | 生成 | `text` | `passed`、`score`、`blocked`、`results`、`suggestions` | 问答 Agent、答卷 Agent、维护 Agent | `POST /api/harness/check` |
| 7 | `fact_write` | 人工确认事实写入 | 治理 | `evidence_id`、`role`、`category`、`text`、`confirmed` | `fact` | 维护 Agent | `POST /api/kg/facts` |
| 8 | `auth_guard` | 分层权限校验 | 治理 | `authorization`、`roles` | `current`、`error` | 问答 Agent、答卷 Agent、维护 Agent | 所有受保护接口的前置依赖 |
| 9 | `audit_log` | 审计留痕 | 治理 | `username`、`action`、`detail` | `records` | 维护 Agent | `GET /api/admin/audit` |

---

## 3 三个 Agent 的 Skill 调用链

| Agent | 面向 | 入口 | 调用链 | 实现位置 |
| --- | --- | --- | --- | --- |
| 问答 Agent | 注册用户、管理员 | `POST /api/chat` | `evidence_retrieve` → `qa_answer`（内部调 `harness_check`，未通过回退证据模板）→ `harness_check` | `app/services/chat.py :: ChatService` |
| 答卷 Agent | 注册用户、管理员 | `POST /api/generate` | `fact_lookup`（取全量证据索引）→ `stage_answer`（内部调 `harness_check`）→ `harness_check` | `app/services/stage.py :: StageService` |
| 维护 Agent | 管理员 | `POST /api/kg/facts` | `auth_guard` → `harness_check`（可选自检）→ `fact_write` → `audit_log` | `app/kg/graph.py` + `app/auth/store.py`（由路由编排） |

三条链的共同点：**任何产出文本的 Skill 都必须经过 `harness_check`**，未通过即丢弃模型输出、改用证据模板。
不同点：只有维护 Agent 具备写能力，且写入前必须 `confirmed=true`（人工确认），写入后立即落盘并留痕。

### 一次问答请求的调用时序

```text
调用方 ──POST /api/chat──▶ 问答 Agent
                            │
                            ├─① auth_guard        解析 Bearer 令牌，校验 user / admin
                            ├─② evidence_retrieve  召回事实块与文档块（只读已归档语料）
                            ├─③ qa_answer          拼提示词 → 模型三通道 → 兜底
                            │     └─ 内部调 harness_check（H2–H8 加权打分）
                            └─④ 返回 answer / sources / source / harness
                                 未通过 → source 记为 template(harness-fallback:通道)
```

---

## 4 逐个 Skill 定义

### 4.1 `evidence_retrieve` 证据检索

**职责**：按问题召回最相关的访谈事实块与调研文档块，作为后续回答的唯一证据来源。

| 输入 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `query` | string | 是 | 用户问题或检索关键词；空串直接返回空列表 |
| `top_k` | integer | 否 | 返回块数上限，1–20，缺省取 `rag.top_k=5` |

| 输出 | 类型 | 说明 |
| --- | --- | --- |
| `chunks` | array | 召回块列表，按得分降序；每块含 `kind`（fact/doc）、`evidence_id`、`role`、`category`、`text`、`source`、`score` |
| `score` | number | 块内字段，词元重合度打分，仅供排序参考，**不代表置信度** |

- **被调用**：问答 Agent
- **实现**：`app/rag/retriever.py :: Retriever.retrieve`
- **入口**：`GET /api/rag/search`
- **权限**：公开（访客可预览召回块）
- **保证与不做**：只召回已归档语料；不保证召回完整，未命中即视为「证据不足」，由上层写为待核实。

### 4.2 `fact_lookup` 访谈事实查询

**职责**：按证据编号、角色、关键词或节点类型读取结构化访谈事实，是答卷提示词的唯一事实源。

| 输入 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `evidence_id` | string | 否 | 证据编号，形如 `f12`；不存在时抛 `NotFoundError` |
| `role` | string | 否 | 六个已访谈角色之一，取该角色口述的全部事实 |
| `keyword` | string | 否 | 关键词全文检索，配合 `limit` 限制条数 |
| `node_type` | string | 否 | 节点类型：fact / role / opportunity / metric |

| 输出 | 类型 | 说明 |
| --- | --- | --- |
| `fact` | object | 单条事实：`evidence_id`、`role`、`category`、`text`、`status` |
| `facts` | array | 事实列表，按角色或关键词筛选后的结果 |
| `evidence_index` | object | 全量证据索引，形如 `{f00: 正文, ...}`，共 36 条 |

- **被调用**：答卷 Agent、问答 Agent
- **实现**：`app/kg/graph.py :: KnowledgeGraph.get_fact / facts_by_role / search / evidence_index / list_by_type`
- **入口**：`GET /api/kg/facts/{id}`、`/api/kg/roles/{name}/facts`、`/api/kg/search`、`/api/kg/evidence`
- **权限**：公开（只读浏览）
- **保证与不做**：只返回图谱中真实存在的节点；编号越界一律报错，**绝不返回近似编号**。

### 4.3 `kg_wiki` 知识图谱 Wiki 视图

**职责**：把图谱以 Wiki 形式展示：角色卡、邻居节点、机会与指标清单、规模统计，供访客只读浏览。

| 输入 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `role_name` | string | 否 | 角色姓名，取角色卡（职责、权限、否决权、痛点） |
| `node_id` | string | 否 | 任意节点 id，取其直接邻居，用于图谱下钻 |
| `node_type` | string | 否 | 按类型列出节点，如 opportunity / metric |

| 输出 | 类型 | 说明 |
| --- | --- | --- |
| `roles` | array | 六个角色卡列表，含 `name`、`duty`、`authority`、`veto`、`pain` |
| `related` | array | 邻居节点列表，含关系名与目标节点属性 |
| `stats` | object | 节点数、边数与按类型计数，用于确认没有空库 |

- **被调用**：问答 Agent
- **实现**：`app/kg/graph.py :: KnowledgeGraph.list_roles / get_role / related / list_by_type / stats`
- **入口**：`GET /api/kg/roles`、`/api/kg/stats`、`/api/kg/opportunities`、`/api/kg/metrics`
- **权限**：公开（访客唯一可完整浏览的入口）
- **保证与不做**：只读；不提供任何写入路径，浏览行为不改变图谱状态。

### 4.4 `qa_answer` 知识问答

**职责**：面向自由提问：检索证据 → 拼提示词 → 模型生成 → Harness 拦截 → 未通过回退证据模板。

| 输入 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `question` | string | 是 | 用户问题，去空格后截断至 500 字；空串抛 `ValidationBizError` |
| `force_template` | boolean | 否 | 强制走证据模板，跳过模型；离线演示与对照测试用 |

| 输出 | 类型 | 说明 |
| --- | --- | --- |
| `answer` | string | 最终回答正文，结构固定为「结论 → 依据（带编号）→ 待核实事项」 |
| `sources` | array | 本次注入提示词的全部召回块，供前端做证据溯源 |
| `source` | string | 生成通道：`ollama` / 远程兼容 / `template` / `template(harness-fallback:通道)` |
| `harness` | object | 完整校验报告：`passed`、`score`、`blocked`、`results`、`suggestions` |

- **被调用**：问答 Agent
- **实现**：`app/services/chat.py :: ChatService.answer`
- **入口**：`POST /api/chat`
- **权限**：注册用户、管理员
- **保证与不做**：不合规内容永不出现在 `answer` 字段：模型输出未过 Harness 即整体丢弃并改用证据模板。

### 4.5 `stage_answer` 关卡答卷生成

**职责**：按六个固定关卡任务生成答卷：任务骨架 + 全量证据 → 模型生成 → Harness 校验 → 不合规则用模板。

| 输入 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `task_key` | string | 是 | 六个任务键之一：`opportunity:1–3`、`field:1–3`；其余键抛 `NotFoundError` |
| `extra_question` | string | 否 | 追加写作要求，可为空 |
| `force_template` | boolean | 否 | 强制模板引擎，便于离线复现与对照 |

| 输出 | 类型 | 说明 |
| --- | --- | --- |
| `content` | string | 答卷正文；模型未通过 Harness 时这里换成模板正文 |
| `source` | string | 生成来源：`ollama` / `template` / `template(harness-fallback)` |
| `length` | integer | 正文字数，用于快速判断是否被截断 |
| `harness` | object | 与正文对应的校验报告，`passed` 与 `content` 严格一致 |

- **被调用**：答卷 Agent
- **实现**：`app/services/stage.py :: StageService.generate`
- **入口**：`POST /api/generate`（任务清单 `GET /api/tasks`）
- **权限**：注册用户、管理员
- **保证与不做**：六个模板均经离线校验为 100 分；模型路径失败不影响可用性，只会降级。

### 4.6 `harness_check` Harness 合规校验

**职责**：对任意文本执行 H2–H8 七条规则加权打分，是生成类 Skill 返回前的强制闸门。

| 输入 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `text` | string | 是 | 待校验正文；空串按「未通过」处理，不跳过规则 |

| 输出 | 类型 | 说明 |
| --- | --- | --- |
| `passed` | boolean | 所有 block 级规则是否全部通过 |
| `score` | integer | 0–100 合规得分，按 H2–H8 权重归一化，满分 100 |
| `blocked` | boolean | 是否应阻断输出，由 `block_on_fail` 开关与结果共同决定 |
| `results` | array | H2 证据编号、H3 角色错配、H4 虚构实体、H5 方案越界、H6 自创数值、H7 边界声明、H8 数值标注的逐条结论 |
| `suggestions` | array | 仅未通过项的修复建议，通过项不产生噪声 |

- **被调用**：问答 Agent、答卷 Agent、维护 Agent
- **实现**：`app/harness/checker.py :: run_checks`
- **入口**：`POST /api/harness/check`
- **权限**：公开（可自行送检文本）
- **保证与不做**：规则词表全部来自 `config.yaml`，改判定不改代码；H1 响应结构另行由 `check_envelope` 校验，不计入文本得分。

> 权重口径：H2 15、H3 15、H4 10、H5 15、H6 5、H7 20、H8 10，合计 90 再归一化到 100 分。

### 4.7 `fact_write` 人工确认事实写入

**职责**：全服务唯一写入口：管理员人工确认后新增一条访谈事实，写入即落盘。

| 输入 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `evidence_id` | string | 是 | 新编号，形如 `f59`；格式非法或已存在一律拒绝，**禁止覆盖旧证据** |
| `role` | string | 是 | 口述角色，必须在六个已访谈角色内 |
| `category` | string | 是 | 事实类型，如现状 / 异常 / 边界 |
| `text` | string | 是 | 事实正文 |
| `confirmed` | boolean | 是 | 人工确认标记；为 `false` 直接拒绝，接口默认值无法绕过 |

| 输出 | 类型 | 说明 |
| --- | --- | --- |
| `fact` | object | 写入后的节点属性，`status` 标记为 `confirmed_fact` 以区别于种子数据 |

- **被调用**：维护 Agent
- **实现**：`app/kg/graph.py :: KnowledgeGraph.add_fact`
- **入口**：`POST /api/kg/facts`
- **权限**：管理员
- **保证与不做**：无自动写入路径：没有 `confirmed=true` 就没有新证据，防止模型编造内容污染检索。

### 4.8 `auth_guard` 分层权限校验

**职责**：统一解析 Bearer 令牌并校验角色，是所有受保护接口的共同入口。

| 输入 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `authorization` | string | 否 | 请求头 `Authorization: Bearer <token>` |
| `roles` | array | 是 | 本接口允许的角色集合，如 `[admin]` 或 `[admin, user]` |

| 输出 | 类型 | 说明 |
| --- | --- | --- |
| `current` | object | 当前身份：`username`、`role`、`display_name` |
| `error` | object | 未登录返回 401、角色不足返回 403，均由统一处理器转成 `ok=false` |

- **被调用**：问答 Agent、答卷 Agent、维护 Agent
- **实现**：`app/auth/deps.py :: require_role / get_current_user / get_optional_user`
- **入口**：所有受保护接口的前置依赖
- **权限**：本身不做角色限制，由调用方传入允许角色
- **保证与不做**：访客只能读公开 Wiki 与检索预览；问答、生成需登录；事实写入与审计仅管理员。

### 4.9 `audit_log` 审计留痕

**职责**：记录登录、角色调整等治理动作，保留最近 500 条，供管理员复核。

| 输入 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `username` | string | 是 | 操作人账号 |
| `action` | string | 是 | 动作标识，如 `login`、`set_role` |
| `detail` | string | 否 | 补充说明 |

| 输出 | 类型 | 说明 |
| --- | --- | --- |
| `records` | array | 最近审计记录：`time`、`username`、`action`、`detail` |

- **被调用**：维护 Agent
- **实现**：`app/auth/store.py :: UserStore.audit / list_audit`
- **入口**：`GET /api/admin/audit`
- **权限**：管理员
- **保证与不做**：写入失败只记日志，不阻断主流程；记录截断至最近 500 条，不承诺永久留存。

---

## 5 一致性怎么保证

三处引用同一份登记表，任一处改动都会被另外两处发现：

| 环节 | 做法 | 失败表现 |
| --- | --- | --- |
| 代码 | `app/skills/registry.py` 是唯一事实源 | — |
| 接口 | `GET /api/skills` 直接输出登记表 | 打开接口即可对比文档 |
| 文档 | 本文件与 README 的表格从登记表派生 | 与接口内容不一致即文档腐烂 |
| 自检 | `scripts/verify.py` 第 6 组断言 | 字段缺失、名称重复、调用方不在 Agent 清单、实现文件不存在、未知名称未抛异常 → 判失败 |

`scripts/verify.py` 第 6 组具体断言（共 5 类）：

1. Skill 数量为 9，名称唯一；
2. 每个 Skill 的 11 个必填字段齐备（name / title / group / purpose / inputs / outputs / callers / implementation / endpoint / access / guarantee）；
3. 每个输入项与输出项都带 `name`、`type`、`desc` 三要素；
4. 每个 `callers` 都能在 `AGENTS` 找到同名 Agent，且每个 Agent 引用的 Skill 都存在；
5. `implementation` 里的文件在仓库中真实存在，`GET /api/skills/{name}` 对未知名称抛 `NotFoundError`。

---

## 6 核对方式

```powershell
# 接口自证（服务启动后）
curl http://127.0.0.1:8000/api/skills
curl http://127.0.0.1:8000/api/skills/harness_check
curl http://127.0.0.1:8000/api/agents

# 离线断言
python scripts\verify.py
```

返回结构与其他接口一致，形如：

```json
{
  "ok": true,
  "data": {
    "count": 9,
    "skills": [
      {"name": "evidence_retrieve", "title": "证据检索", "group": "检索与知识", "callers": ["问答 Agent"], "endpoint": "GET /api/rag/search"}
    ]
  },
  "error": null
}
```

---

## 7 边界声明

1. 本文件登记的是**运行时能力**，不含构建脚本、文档自检脚本与报价包脚本；后者不参与服务运行，不构成 Skill。
2. 9 个 Skill 全部对应仓库中已存在的实现，**没有为凑数虚构的能力**；删掉任何一个都会导致某条链路断掉。
3. Skill 的 `endpoint` 只表示「对外可由 HTTP 触达」，内部复用（如 `harness_check` 被两个生成 Skill 内部调用）不改变其入口。
4. 能力边界以各 Skill 的「保证与不做」为准；任何超出该段描述的效果承诺都不成立。
