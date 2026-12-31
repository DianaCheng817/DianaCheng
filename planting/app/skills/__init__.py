"""Skill 包初始化：对外统一导出 Skill / Agent 的登记与查询入口。"""

from app.skills.registry import AGENTS, SKILLS, get_skill, list_agents, list_skills   # 唯一事实源在此

__all__ = ["AGENTS", "SKILLS", "get_skill", "list_agents", "list_skills"]   # 明确公开接口
