"""Skill 层：把智能体可复用的能力单元集中登记，供文档、接口与验证脚本共同引用。

设计动机：
    老师指出 README 没有写清 Skill。若只在文档里列一张表，Skill 仍是纸面概念，
    改代码后表格会悄悄失真。因此把 Skill（能力单元）与 Agent（编排者）的元数据
    收进本模块，作为唯一事实源：
        1. GET /api/skills 在线列出，老师可直接访问核对；
        2. docs/09-Skill清单.md 与 README 的表格均由本模块派生，不再手抄；
        3. scripts/verify.py 断言字段完整性与交叉引用，防止文档腐烂。

对外暴露：
    SKILLS   全部 Skill 的完整定义（有序列表，顺序即文档展示顺序）
    AGENTS   全部 Agent 的编排定义
    list_skills()     精简清单（名称、标题、分组、调用方、实现位置）
    list_agents()     精简 Agent 清单
    get_skill(name)   按名称取完整定义，不存在时抛 NotFoundError
"""

from __future__ import annotations   # 类型注解延迟求值

from typing import Any                                    # 标注元数据字典的任意值类型

from app.core.exceptions import NotFoundError             # 名称不存在时抛业务异常，由统一处理器转 fail 响应


# ----------------------------------------------------------------------
# Skill 定义
#
# 每个 Skill 必须写清五件事，缺一不可（verify.py 会逐项断言）：
#     1. name          机器可读名称，全局唯一，文档与接口都用它定位
#     2. inputs        输入字段：名称、类型、是否必填、含义
#     3. outputs       输出字段：名称、类型、含义
#     4. callers       被哪些 Agent 调用（必须能在 AGENTS 中找到同名 Agent）
#     5. implementation 真实实现位置，格式「文件 :: 类.方法」，便于点开核对
#
# 另外补三项说明性字段：
#     endpoint     对外 HTTP 入口（内部 Skill 可以为空，表示只被服务层调用）
#     access       访问权限要求，与代码里的 require_role 保持一致
#     guarantee    这个 Skill 保证什么、不保证什么，防止把能力说大
# ----------------------------------------------------------------------
SKILLS: list[dict[str, Any]] = [   # 顺序按「检索 → 生成 → 治理」排列，与阅读顺序一致

    # ================= 一、检索与知识 =================
    {
        "name": "evidence_retrieve",
        "title": "证据检索",
        "group": "检索与知识",
        "purpose": "按问题召回最相关的访谈事实块与调研文档块，作为后续回答的唯一证据来源。",
        "inputs": [
            {"name": "query", "type": "string", "required": True, "desc": "用户问题或检索关键词，空串直接返回空列表"},
            {"name": "top_k", "type": "integer", "required": False, "desc": "返回块数上限，1–20，缺省取 rag.top_k=5"},
        ],
        "outputs": [
            {"name": "chunks", "type": "array", "desc": "召回块列表，按得分降序；每块含 kind（fact/doc）、evidence_id、role、category、text、source、score"},
            {"name": "score", "type": "number", "desc": "块内字段，词元重合度打分，仅供排序参考，不代表置信度"},
        ],
        "callers": ["问答 Agent"],
        "implementation": "app/rag/retriever.py :: Retriever.retrieve",
        "endpoint": "GET /api/rag/search",
        "access": "公开（访客可预览召回块）",
        "guarantee": "只召回已归档语料；不保证召回完整，未命中即视为「证据不足」，由上层写为待核实。",
    },
    {
        "name": "fact_lookup",
        "title": "访谈事实查询",
        "group": "检索与知识",
        "purpose": "按证据编号、角色、关键词或节点类型读取结构化访谈事实，是答卷提示词的唯一事实源。",
        "inputs": [
            {"name": "evidence_id", "type": "string", "required": False, "desc": "证据编号，形如 f12；不存在时抛 NotFoundError"},
            {"name": "role", "type": "string", "required": False, "desc": "六个已访谈角色之一，取该角色口述的全部事实"},
            {"name": "keyword", "type": "string", "required": False, "desc": "关键词全文检索，配合 limit 限制条数"},
            {"name": "node_type", "type": "string", "required": False, "desc": "节点类型：fact / role / opportunity / metric"},
        ],
        "outputs": [
            {"name": "fact", "type": "object", "desc": "单条事实：evidence_id、role、category、text、status"},
            {"name": "facts", "type": "array", "desc": "事实列表，按角色或关键词筛选后的结果"},
            {"name": "evidence_index", "type": "object", "desc": "全量证据索引，形如 {f00: 正文, ...}，共 36 条"},
        ],
        "callers": ["答卷 Agent", "问答 Agent"],
        "implementation": "app/kg/graph.py :: KnowledgeGraph.get_fact / facts_by_role / search / evidence_index / list_by_type",
        "endpoint": "GET /api/kg/facts/{id}、/api/kg/roles/{name}/facts、/api/kg/search、/api/kg/evidence",
        "access": "公开（只读浏览）",
        "guarantee": "只返回图谱中真实存在的节点；编号越界一律报错，绝不返回近似编号。",
    },
    {
        "name": "kg_wiki",
        "title": "知识图谱 Wiki 视图",
        "group": "检索与知识",
        "purpose": "把图谱以 Wiki 形式展示：角色卡、邻居节点、机会与指标清单、规模统计，供访客只读浏览。",
        "inputs": [
            {"name": "role_name", "type": "string", "required": False, "desc": "角色姓名，取角色卡（职责、权限、否决权、痛点）"},
            {"name": "node_id", "type": "string", "required": False, "desc": "任意节点 id，取其直接邻居，用于图谱下钻"},
            {"name": "node_type", "type": "string", "required": False, "desc": "按类型列出节点，如 opportunity / metric"},
        ],
        "outputs": [
            {"name": "roles", "type": "array", "desc": "六个角色卡列表，含 name、duty、authority、veto、pain"},
            {"name": "related", "type": "array", "desc": "邻居节点列表，含关系名与目标节点属性"},
            {"name": "stats", "type": "object", "desc": "节点数、边数与按类型计数，用于确认没有空库"},
        ],
        "callers": ["问答 Agent"],
        "implementation": "app/kg/graph.py :: KnowledgeGraph.list_roles / get_role / related / list_by_type / stats",
        "endpoint": "GET /api/kg/roles、/api/kg/stats、/api/kg/opportunities、/api/kg/metrics",
        "access": "公开（访客唯一可完整浏览的入口）",
        "guarantee": "只读；不提供任何写入路径，浏览行为不改变图谱状态。",
    },

    # ================= 二、生成 =================
    {
        "name": "qa_answer",
        "title": "知识问答",
        "group": "生成",
        "purpose": "面向自由提问：检索证据 → 拼提示词 → 模型生成 → Harness 拦截 → 未通过回退证据模板。",
        "inputs": [
            {"name": "question", "type": "string", "required": True, "desc": "用户问题，去空格后截断至 500 字，空串抛 ValidationBizError"},
            {"name": "force_template", "type": "boolean", "required": False, "desc": "强制走证据模板，跳过模型；离线演示与对照测试用"},
        ],
        "outputs": [
            {"name": "answer", "type": "string", "desc": "最终回答正文，结构固定为「结论 → 依据（带编号）→ 待核实事项」"},
            {"name": "sources", "type": "array", "desc": "本次注入提示词的全部召回块，供前端做证据溯源"},
            {"name": "source", "type": "string", "desc": "生成通道：ollama / 远程兼容 / template / template(harness-fallback:通道)"},
            {"name": "harness", "type": "object", "desc": "完整校验报告：passed、score、blocked、results、suggestions"},
        ],
        "callers": ["问答 Agent"],
        "implementation": "app/services/chat.py :: ChatService.answer",
        "endpoint": "POST /api/chat",
        "access": "注册用户、管理员",
        "guarantee": "不合规内容永不出现在 answer 字段：模型输出未过 Harness 即整体丢弃并改用证据模板。",
    },
    {
        "name": "stage_answer",
        "title": "关卡答卷生成",
        "group": "生成",
        "purpose": "按六个固定关卡任务生成答卷：任务骨架 + 全量证据 → 模型生成 → Harness 校验 → 不合规则用模板。",
        "inputs": [
            {"name": "task_key", "type": "string", "required": True, "desc": "六个任务键之一：opportunity:1–3、field:1–3；其余键抛 NotFoundError"},
            {"name": "extra_question", "type": "string", "required": False, "desc": "追加写作要求，可为空"},
            {"name": "force_template", "type": "boolean", "required": False, "desc": "强制模板引擎，便于离线复现与对照"},
        ],
        "outputs": [
            {"name": "content", "type": "string", "desc": "答卷正文；模型未通过 Harness 时这里换成模板正文"},
            {"name": "source", "type": "string", "desc": "生成来源：ollama / template / template(harness-fallback)"},
            {"name": "length", "type": "integer", "desc": "正文字数，用于快速判断是否被截断"},
            {"name": "harness", "type": "object", "desc": "与正文对应的校验报告，passed 与 content 严格一致"},
        ],
        "callers": ["答卷 Agent"],
        "implementation": "app/services/stage.py :: StageService.generate",
        "endpoint": "POST /api/generate（任务清单 GET /api/tasks）",
        "access": "注册用户、管理员",
        "guarantee": "六个模板均经离线校验为 100 分；模型路径失败不影响可用性，只会降级。",
    },
    {
        "name": "harness_check",
        "title": "Harness 合规校验",
        "group": "生成",
        "purpose": "对任意文本执行 H2–H8 七条规则加权打分，是生成类 Skill 返回前的强制闸门。",
        "inputs": [
            {"name": "text", "type": "string", "required": True, "desc": "待校验正文；空串按「未通过」处理，不跳过规则"},
        ],
        "outputs": [
            {"name": "passed", "type": "boolean", "desc": "所有 block 级规则是否全部通过"},
            {"name": "score", "type": "integer", "desc": "0–100 合规得分，按 H2–H8 权重归一化，满分 100"},
            {"name": "blocked", "type": "boolean", "desc": "是否应阻断输出，由 block_on_fail 开关与结果共同决定"},
            {"name": "results", "type": "array", "desc": "H2 证据编号、H3 角色错配、H4 虚构实体、H5 方案越界、H6 自创数值、H7 边界声明、H8 数值标注的逐条结论"},
            {"name": "suggestions", "type": "array", "desc": "仅未通过项的修复建议，不通过项不产生噪声"},
        ],
        "callers": ["问答 Agent", "答卷 Agent", "维护 Agent"],
        "implementation": "app/harness/checker.py :: run_checks",
        "endpoint": "POST /api/harness/check",
        "access": "公开（可自行送检文本）",
        "guarantee": "规则词表全部来自 config.yaml，改判定不改代码；H1 响应结构另行由 check_envelope 校验，不计入文本得分。",
    },

    # ================= 三、治理 =================
    {
        "name": "fact_write",
        "title": "人工确认事实写入",
        "group": "治理",
        "purpose": "全服务唯一写入口：管理员人工确认后新增一条访谈事实，写入即落盘。",
        "inputs": [
            {"name": "evidence_id", "type": "string", "required": True, "desc": "新编号，形如 f59；格式非法或已存在一律拒绝，禁止覆盖旧证据"},
            {"name": "role", "type": "string", "required": True, "desc": "口述角色，必须在六个已访谈角色内"},
            {"name": "category", "type": "string", "required": True, "desc": "事实类型，如现状 / 异常 / 边界"},
            {"name": "text", "type": "string", "required": True, "desc": "事实正文"},
            {"name": "confirmed", "type": "boolean", "required": True, "desc": "人工确认标记；为 false 直接拒绝，接口默认值无法绕过"},
        ],
        "outputs": [
            {"name": "fact", "type": "object", "desc": "写入后的节点属性，status 标记为 confirmed_fact 以区别于种子数据"},
        ],
        "callers": ["维护 Agent"],
        "implementation": "app/kg/graph.py :: KnowledgeGraph.add_fact",
        "endpoint": "POST /api/kg/facts",
        "access": "管理员",
        "guarantee": "无自动写入路径：没有 confirmed=true 就没有新证据，防止模型编造内容污染检索。",
    },
    {
        "name": "auth_guard",
        "title": "分层权限校验",
        "group": "治理",
        "purpose": "统一解析 Bearer 令牌并校验角色，是所有受保护接口的共同入口。",
        "inputs": [
            {"name": "authorization", "type": "string", "required": False, "desc": "请求头 Authorization: Bearer <token>"},
            {"name": "roles", "type": "array", "required": True, "desc": "本接口允许的角色集合，如 [admin] 或 [admin, user]"},
        ],
        "outputs": [
            {"name": "current", "type": "object", "desc": "当前身份：username、role、display_name"},
            {"name": "error", "type": "object", "desc": "未登录返回 401、角色不足返回 403，均由统一处理器转成 ok=false"},
        ],
        "callers": ["问答 Agent", "答卷 Agent", "维护 Agent"],
        "implementation": "app/auth/deps.py :: require_role / get_current_user / get_optional_user",
        "endpoint": "所有受保护接口的前置依赖",
        "access": "本身不做角色限制，由调用方传入允许角色",
        "guarantee": "访客只能读公开 Wiki 与检索预览；问答、生成需登录；事实写入与审计仅管理员。",
    },
    {
        "name": "audit_log",
        "title": "审计留痕",
        "group": "治理",
        "purpose": "记录登录、角色调整等治理动作，保留最近 500 条，供管理员复核。",
        "inputs": [
            {"name": "username", "type": "string", "required": True, "desc": "操作人账号"},
            {"name": "action", "type": "string", "required": True, "desc": "动作标识，如 login、set_role"},
            {"name": "detail", "type": "string", "required": False, "desc": "补充说明"},
        ],
        "outputs": [
            {"name": "records", "type": "array", "desc": "最近审计记录：time、username、action、detail"},
        ],
        "callers": ["维护 Agent"],
        "implementation": "app/auth/store.py :: UserStore.audit / list_audit",
        "endpoint": "GET /api/admin/audit",
        "access": "管理员",
        "guarantee": "写入失败只记日志，不阻断主流程；记录截断至最近 500 条，不承诺永久留存。",
    },
]


# ----------------------------------------------------------------------
# Agent 定义
#
# Agent 是「编排者」：它自己不做判断，只按固定顺序调用上面登记的 Skill。
# 三个 Agent 与代码中的三个服务门面一一对应，没有额外的虚构角色。
# ----------------------------------------------------------------------
AGENTS: list[dict[str, Any]] = [

    {
        "name": "问答 Agent",
        "audience": "注册用户、管理员",
        "entry": "POST /api/chat",
        "implementation": "app/services/chat.py :: ChatService",
        "skills": ["evidence_retrieve", "qa_answer", "harness_check"],
        "chain": "evidence_retrieve → qa_answer（内部调 harness_check，未通过回退证据模板）→ harness_check",
        "note": "面向自由提问，不绑定固定任务骨架；访客止步于 evidence_retrieve 的公开预览。",
    },
    {
        "name": "答卷 Agent",
        "audience": "注册用户、管理员",
        "entry": "POST /api/generate",
        "implementation": "app/services/stage.py :: StageService",
        "skills": ["fact_lookup", "stage_answer", "harness_check"],
        "chain": "fact_lookup（取全量证据索引）→ stage_answer（内部调 harness_check）→ harness_check",
        "note": "只认六个固定任务键，不允许任意字符串进提示词，避免被当成通用写作工具。",
    },
    {
        "name": "维护 Agent",
        "audience": "管理员",
        "entry": "POST /api/kg/facts",
        "implementation": "app/kg/graph.py + app/auth/store.py（由路由编排）",
        "skills": ["auth_guard", "harness_check", "fact_write", "audit_log"],
        "chain": "auth_guard → harness_check（可选自检）→ fact_write → audit_log",
        "note": "唯一具备写能力的 Agent；写入前必须人工确认，写入后立即落盘并留痕。",
    },
]


# ----------------------------------------------------------------------
# 查询接口
# ----------------------------------------------------------------------
def list_skills() -> list[dict[str, Any]]:
    """返回精简 Skill 清单，供 README 表格与 /api/skills 使用。

    入参：无。
    出参：列表，每项含 name、title、group、purpose、callers、implementation、endpoint。
    失败行为：不抛异常。
    """
    return [                                  # 逐项裁剪，只保留清单需要的字段
        {
            "name": item["name"],                          # 机器名
            "title": item["title"],                        # 中文名
            "group": item["group"],                        # 分组
            "purpose": item["purpose"],                    # 一句话职责
            "callers": item["callers"],                    # 调用方 Agent
            "implementation": item["implementation"],      # 实现位置
            "endpoint": item["endpoint"],                  # 对外入口
        }
        for item in SKILLS                        # 保持 SKILLS 的定义顺序
    ]


def list_agents() -> list[dict[str, Any]]:
    """返回精简 Agent 清单。

    入参：无。
    出参：Agent 列表，含 name、audience、entry、skills、chain。
    失败行为：不抛异常。
    """
    return [{"name": a["name"], "audience": a["audience"], "entry": a["entry"],
             "skills": a["skills"], "chain": a["chain"]}
            for a in AGENTS]   # 逐项裁剪


def get_skill(name: str) -> dict[str, Any]:
    """按名称取单个 Skill 的完整定义。

    入参：name Skill 机器名。
    出参：完整定义字典。
    失败行为：名称不存在时抛 NotFoundError，由统一异常处理器转成 ok=false。
    """
    for item in SKILLS:                        # 线性查找即可，共 9 项，无需建索引
        if item["name"] == name:               # 命中
            return item                        # 返回完整定义，含 inputs / outputs
    raise NotFoundError(f"Skill 不存在：{name}，可选：{[s['name'] for s in SKILLS]}")   # 附带可选值，便于自查
