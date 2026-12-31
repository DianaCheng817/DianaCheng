"""Skill 层路由：把能力单元与编排者在线公开，便于审阅与核对。

为什么要有这组接口：
    README 里写 Skill 容易失真——代码改了文档不一定跟着改。把登记表挂成接口后，
    谁都能打开 /api/skills 看到当前真实的 Skill 名称、输入输出与调用方，
    文档与实现出现分歧时一眼可见。

权限：
    三个接口均为公开只读。Skill 元数据不含任何业务数据、密钥或用户信息，
    公开可降低核对成本，也符合「访客可只读浏览」的既定权限设计。
"""

from __future__ import annotations   # 类型注解延迟求值

from fastapi import APIRouter   # 路由容器，最终在 app/main.py 挂载

from app.core.response import ok                       # 成功响应统一构造
from app.skills.registry import get_skill, list_agents, list_skills   # 登记表查询入口

router = APIRouter(prefix="/api", tags=["Skill 层"])   # 统一 /api 前缀，与其它路由一致


@router.get("/skills")
async def skills() -> dict:
    """列出全部 Skill。

    入参：无。
    出参：统一结构，data 含 count 与 skills 列表（名称、中文名、分组、职责、调用方、实现位置、入口）。
    失败行为：不抛异常。
    """
    items = list_skills()                                      # 取精简清单
    return ok({"count": len(items), "skills": items})          # 带条数，便于前端判断是否为空


@router.get("/agents")
async def agents() -> dict:
    """列出全部 Agent 及其 Skill 调用链。

    入参：无。
    出参：统一结构，data 含 count 与 agents 列表（名称、面向用户、入口、Skill 序列、调用链）。
    失败行为：不抛异常。
    """
    items = list_agents()                                      # 取 Agent 清单
    return ok({"count": len(items), "agents": items})          # 与 /api/skills 结构对称


@router.get("/skills/{name}")
async def skill_detail(name: str) -> dict:
    """按名称取单个 Skill 的完整输入输出定义。

    入参：name Skill 机器名（路径参数）。
    出参：统一结构，data 为完整定义，含 inputs / outputs / access / guarantee。
    失败行为：名称不存在由图谱层同款 NotFoundError 转 fail 响应，不返回空对象。
    """
    return ok(get_skill(name))   # 未命中的异常交给全局处理器
