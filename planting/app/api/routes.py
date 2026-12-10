"""HTTP 路由定义。

约定：
    1. 所有接口返回统一结构，成功用 ok()，业务异常由全局处理器转 fail()；
    2. 路径统一挂在 /api 下，/health 单独放在根路径便于探活；
    3. 写操作必须携带人工确认标记，不提供默认放行。
"""

from __future__ import annotations   # 类型注解延迟求值

from fastapi import APIRouter, Depends, Query   # 路由容器、依赖注入与查询参数校验
from pydantic import BaseModel, Field  # 请求体模型与字段说明

from app.auth.deps import require_role          # 角色校验依赖
from app.auth.store import ADMIN, USER          # 角色常量
from app.core.config import config              # 健康检查要回显服务名与版本
from app.core.response import ok                # 成功响应统一构造
from app.harness.checker import run_checks      # 文本合规校验入口
from app.kg.graph import kg                     # 知识图谱单例
from app.llm.provider import provider           # 统一模型门面状态
from app.services.stage import stage_service    # 关卡生成服务

router = APIRouter()   # 路由容器，最终在 app/main.py 挂载


# ------------------------------------------------------------------
# 请求模型
# ------------------------------------------------------------------
class GenerateRequest(BaseModel):
    """关卡生成请求。"""

    task_key: str = Field(..., description="任务键，如 opportunity:1")                    # 必填，决定走哪套任务骨架
    extra_question: str = Field("", description="追加要求，可为空")                        # 可选，用户临时补充的写作要求
    force_template: bool = Field(False, description="是否强制走模板引擎（离线 / 对照测试用）")  # 跳过模型直接出模板


class NewFactRequest(BaseModel):
    """新增事实请求。"""

    evidence_id: str = Field(..., description="证据编号，形如 f59")                 # 必填，且不允许与已有编号重复
    role: str = Field(..., description="口述角色，必须是六个已访谈角色之一")         # 必填，服务端还会二次校验白名单
    category: str = Field(..., description="事实类型")                             # 必填，如现状/异常/边界
    text: str = Field(..., description="事实正文")                                 # 必填，事实内容
    confirmed: bool = Field(False, description="人工确认标记，必须显式为 true")     # 默认 false，必须显式确认才写入


class HarnessRequest(BaseModel):
    """校验请求。"""

    text: str = Field(..., description="待校验文本")   # 必填，单段文本即可校验


# ------------------------------------------------------------------
# 健康检查
# ------------------------------------------------------------------
@router.get("/health")
async def health() -> dict:
    """服务健康检查。

    入参：无。
    出参：统一结构，data 含服务名、版本、图谱规模与模型状态。
    失败行为：模型探测失败不影响本接口可用性。
    """
    return ok({                                  # 统一成功结构
        "service": config.app.name,              # 服务名，便于确认起的是哪个服务
        "version": config.app.version,           # 版本号
        "knowledgeGraph": kg.stats(),            # 图谱规模，空库能立刻看出来
        "llm": provider.describe(),              # 模型接入状态（多通道），含在线与否
    })


# ------------------------------------------------------------------
# 知识库
# ------------------------------------------------------------------
@router.get("/api/kg/stats")
async def kg_stats() -> dict:
    """返回知识图谱规模统计。

    入参：无。
    出参：统一结构，data 为节点数、边数与按类型计数。
    失败行为：不抛异常。
    """
    return ok(kg.stats())   # 只读接口，直接回传统计


@router.get("/api/kg/roles")
async def kg_roles() -> dict:
    """列出六个访谈角色。

    入参：无。
    出参：统一结构，data 为角色列表。
    失败行为：不抛异常。
    """
    return ok(kg.list_roles())   # 按种子数据固定顺序返回，便于前端稳定展示


@router.get("/api/kg/roles/{name}/facts")
async def kg_role_facts(name: str) -> dict:
    """取某角色口述的全部事实。

    入参：name 角色姓名（路径参数）。
    出参：统一结构，data 为事实列表；角色不存在时 data 为空列表。
    失败行为：不抛异常。
    """
    return ok({"role": name, "facts": kg.facts_by_role(name)})   # 角色名回显，便于核对查的是谁


@router.get("/api/kg/facts/{evidence_id}")
async def kg_fact(evidence_id: str) -> dict:
    """按证据编号取单条事实。

    入参：evidence_id 形如 f12（路径参数）。
    出参：统一结构，data 为事实属性。
    失败行为：编号不存在时由 NotFoundError 转为 fail 响应。
    """
    return ok(kg.get_fact(evidence_id))   # 越界编号由图谱层抛 NotFoundError


@router.get("/api/kg/search")
async def kg_search(
    q: str = Query(..., description="检索关键词"),                            # 必填，空值会被校验拦住
    limit: int = Query(20, ge=1, le=100, description="返回条数上限"),          # 下限 1 上限 100，防止拉全库
) -> dict:
    """全文检索事实。

    入参：q 关键词；limit 上限。
    出参：统一结构，data 含命中条数与结果列表。
    失败行为：q 为空时抛 ValidationBizError，转为 fail 响应。
    """
    hits = kg.search(q, limit)                                              # 执行检索
    return ok({"keyword": q, "count": len(hits), "facts": hits})            # 带条数便于前端分页判断


@router.get("/api/kg/evidence")
async def kg_evidence() -> dict:
    """导出全部证据索引。

    入参：无。
    出参：统一结构，data 为 证据编号 -> 正文 的字典。
    失败行为：不抛异常。
    """
    evidence = kg.evidence_index()                                    # 取编号到正文的索引
    return ok({"count": len(evidence), "evidence": evidence})          # 条数与正文一起返回


@router.get("/api/kg/opportunities")
async def kg_opportunities() -> dict:
    """返回业务机会清单 O1–O4。

    入参：无。
    出参：统一结构，data 为机会节点列表。
    失败行为：不抛异常。
    """
    return ok(kg.list_by_type("opportunity"))   # 按类型筛选，避免把规则、指标混进来


@router.get("/api/kg/metrics")
async def kg_metrics() -> dict:
    """返回指标基线卡 I1–I6。

    入参：无。
    出参：统一结构，data 为指标节点列表。
    失败行为：不抛异常。
    """
    return ok(kg.list_by_type("metric"))   # 仅指标类型


@router.post("/api/kg/facts")
async def kg_add_fact(payload: NewFactRequest, _: dict = Depends(require_role(ADMIN))) -> dict:
    """人工确认后新增一条事实（仅管理员）。

    入参：NewFactRequest，confirmed 必须为 true；_ 为注入的管理员身份。
    出参：统一结构，data 为写入后的事实。
    失败行为：未确认、编号非法或重复、角色非法均转 fail 响应。
    """
    fact = kg.add_fact(                    # 调图谱层写入，所有校验都在那里再做一遍
        evidence_id=payload.evidence_id,   # 证据编号
        role=payload.role,                 # 口述人
        category=payload.category,         # 类型
        text=payload.text,                 # 正文
        confirmed=payload.confirmed,       # 人工确认标记，false 会被直接拒绝
    )
    return ok(fact)                        # 返回写入后的节点属性


# ------------------------------------------------------------------
# 知识图谱可视化与通用查询
# ------------------------------------------------------------------
# 节点类型的展示元信息：中文名 + 前端配色，前后端共用一个口径
_NODE_TYPE_META: dict[str, dict[str, str]] = {
    "role": {"label": "访谈角色", "color": "#2f855a"},
    "fact": {"label": "访谈事实", "color": "#3b82f6"},
    "metric": {"label": "指标基线", "color": "#d97706"},
    "opportunity": {"label": "业务机会", "color": "#7c3aed"},
    "rule": {"label": "硬边界规则", "color": "#dc2626"},
    "decision": {"label": "决策链", "color": "#0891b2"},
    "gap": {"label": "待补事项", "color": "#6b7280"},
    "flow": {"label": "现状流程", "color": "#16a34a"},
}


@router.get("/api/kg/graph")
async def kg_graph() -> dict:
    """返回整张知识图谱的节点与边，供前端可视化。

    入参：无。
    出参：统一结构，data 含 nodes / edges / types：
        nodes: [{id, nodeType, label, subLabel, color}]
        edges: [{source, target, relation}]
        types: 类型元信息（中文名、颜色、数量）
    失败行为：不抛异常；空图时返回空数组。
    """
    nodes: list[dict] = []
    counter: dict[str, int] = {}
    for node_id, attr in kg.graph.nodes(data=True):
        node_type = attr.get("node_type", "unknown")
        counter[node_type] = counter.get(node_type, 0) + 1
        meta = _NODE_TYPE_META.get(node_type, {"label": node_type, "color": "#94a3b8"})
        # 各类节点的「标题」字段不同，统一映射成 label 供前端直接显示
        label = (
            attr.get("name")
            or attr.get("evidence_id")
            or attr.get("metric_id")
            or attr.get("opportunity_id")
            or attr.get("rule_id")
            or attr.get("gap_id")
            or attr.get("step")
            or node_id
        )
        sub_label = (
            attr.get("post")
            or attr.get("role")
            or attr.get("title")
            or attr.get("name")
            or ""
        )
        nodes.append({
            "id": node_id,
            "nodeType": node_type,
            "label": str(label),
            "subLabel": str(sub_label),
            "color": meta["color"],
        })

    edges = [
        {
            "source": source,
            "target": target,
            "relation": attr.get("relation", "关联"),
        }
        for source, target, attr in kg.graph.edges(data=True)
    ]
    types = [
        {
            "type": key,
            "label": meta["label"],
            "color": meta["color"],
            "count": counter.get(key, 0),
        }
        for key, meta in _NODE_TYPE_META.items()
    ]
    return ok({
        "nodes": nodes,
        "edges": edges,
        "types": types,
        "stats": kg.stats(),
    })


@router.get("/api/kg/nodes/{node_type}")
async def kg_nodes(node_type: str) -> dict:
    """按类型取节点列表（事实、规则、决策、待补、流程等）。

    入参：node_type 路径参数，取值 role/fact/metric/opportunity/rule/decision/gap/flow。
    出参：统一结构，data 为节点列表（含 id）。
    失败行为：类型不存在时返回空列表，不报错。
    """
    return ok(kg.list_by_type(node_type))


@router.get("/api/kg/related/{node_id:path}")
async def kg_related(node_id: str) -> dict:
    """取某节点的直接关联节点，供图谱点击下钻。

    入参：node_id 完整节点 id，如 opp:O1（路径参数，允许包含冒号）。
    出参：统一结构，data 含节点自身属性与关联列表。
    失败行为：节点不存在时由 NotFoundError 转为 fail 响应。
    """
    return ok({
        "node": {"id": node_id, **kg.graph.nodes[node_id]},
        "related": kg.related(node_id),
    })


@router.get("/api/system/info")
async def system_info() -> dict:
    """返回系统运行概览，供工作台首页展示。

    入参：无。
    出参：统一结构，data 含图谱规模、RAG 索引规模、模型通道、注册用户数、服务版本。
    失败行为：模型探测失败不影响本接口可用性。
    """
    from app.auth.store import store as user_store   # 延迟导入，避免顶层循环依赖
    from app.rag.retriever import retriever as rag_retriever   # 检索索引统计

    users = user_store.list_users()
    return ok({
        "service": config.app.name,
        "version": config.app.version,
        "knowledgeGraph": kg.stats(),
        "rag": rag_retriever.stats(),
        "llm": provider.describe(),
        "users": {
            "total": len(users),
            "admin": sum(1 for u in users if u["role"] == "admin"),
            "user": sum(1 for u in users if u["role"] == "user"),
        },
    })


# ------------------------------------------------------------------
# 关卡生成
# ------------------------------------------------------------------
@router.get("/api/tasks")
async def list_tasks() -> dict:
    """列出全部关卡任务。

    入参：无。
    出参：统一结构，data 为任务摘要列表。
    失败行为：不抛异常。
    """
    return ok(stage_service.list_tasks())   # 六个任务键与标题


@router.post("/api/generate")
async def generate(payload: GenerateRequest, _: dict = Depends(require_role(ADMIN, USER))) -> dict:
    """生成指定关卡答卷（登录用户可用）。

    入参：GenerateRequest；_ 为注入的登录用户身份。
    出参：统一结构，data 含正文、来源与 Harness 报告。
    失败行为：任务不存在转 fail 响应；模型失败自动降级，不抛异常。
    """
    return ok(stage_service.generate(       # 生成逻辑全部在 service 层
        task_key=payload.task_key,          # 任务键
        extra_question=payload.extra_question,   # 追加要求
        force_template=payload.force_template,   # 是否跳过模型
    ))


# ------------------------------------------------------------------
# Harness
# ------------------------------------------------------------------
@router.post("/api/harness/check")
async def harness_check(payload: HarnessRequest) -> dict:
    """对给定文本执行 Harness 合规校验。

    入参：HarnessRequest。
    出参：统一结构，data 为校验报告。
    失败行为：不抛异常，校验不通过通过 passed=False 表达。
    """
    return ok(run_checks(payload.text))   # 直接返回完整报告，由 passed 字段表达结论
