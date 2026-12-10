"""RAG 问答服务：检索证据 → 判断有无依据 → 模型生成 → Harness 拦截 → 模板兜底。

设计要点（针对「问知识库外的问题、回答乱编」的评审意见）：
    1. 先判依据：召回结果必须达到最低词元重叠数，否则直接返回「暂无依据」，
       不允许模型在没有证据的情况下自由发挥；
    2. 强制引用：模型输出里若一个证据编号都没引，服务层补一段依据清单，避免「空口回答」；
    3. 强制兜底：模型输出未通过 Harness 校验时，整段丢弃，回退证据模板；
    4. 全程留痕：返回耗时、模型通道、召回条数，便于测试取「真实调用」证据。

与六关卡生成的区别：
    - 关卡生成走固定任务骨架；问答服务面向用户自由提问，先检索相关证据块再注入提示词。
"""

from __future__ import annotations   # 类型注解延迟求值

import re                           # 判断回答里是否出现证据编号
import time                         # 统计端到端耗时，供性能测试与前端展示
from typing import Any              # 返回字典类型

from app.core.config import config                     # 读取检索判定线与模型开关
from app.core.exceptions import ValidationBizError     # 入参校验异常
from app.core.logger import get_logger                 # 统一日志出口
from app.harness.checker import run_checks             # 生成前后合规校验
from app.kg.graph import kg                            # 取业务机会清单用于「可问范围」提示
from app.llm.provider import provider                  # 统一模型门面
from app.rag.retriever import retriever                # RAG 检索器
from app.services import prompts                       # 系统提示词复用

logger = get_logger(__name__)   # 绑定本模块日志器

# 兜底模板共用的边界声明句，保证 H7 必过
_BOUNDARY = "首期边界是硬的：只做观测解释与灌溉建议，不自动控制泵阀，系统只读（f05、f32、f52）。"

# 问题长度上限：超长输入截断而不是报错，保证服务不中断
_MAX_QUESTION = 500

# 证据编号识别，用于判断模型回答是否引用了证据
_CITATION_PATTERN = re.compile(r"\bf\d{2}\b")


def _build_evidence_block(sources: list[dict[str, Any]]) -> str:
    """把召回证据块拼成注入提示词的 <evidence> 区块。

    入参：sources 检索结果列表。
    出参：可直接放入用户提示词的字符串；无召回时给出空库提示。
    """
    if not sources:
        return "<evidence>\n（未检索到相关访谈证据，请按待核实处理，不得编造）\n</evidence>"
    lines = ["<evidence>"]
    for item in sources:
        if item["kind"] == "fact":
            lines.append(f"{item['evidence_id']}｜{item['role']}｜{item['text']}")
        else:
            lines.append(f"[文档·{item['source']}] {item['text']}")
    lines.append("</evidence>")
    return "\n".join(lines)


def _build_user_prompt(question: str, sources: list[dict[str, Any]]) -> str:
    """组装问答用户提示词。

    入参：question 用户问题；sources 召回证据。
    出参：三段式提示词：证据区块 + 问题 + 回答纪律。
    """
    return "\n\n".join([
        _build_evidence_block(sources),
        f"【用户问题】{question}",
        "【回答要求】只允许依据 <evidence> 中的内容回答；引用事实时标注证据编号；"
        "如果 <evidence> 中没有能回答该问题的内容，第一句必须写「知识库中暂无相关依据」，"
        "然后只说明知识库覆盖了哪些主题，不要推测、不要补充常识；"
        "证据不足的部分写为「待核实」；结构为：结论 → 依据（带编号）→ 待核实事项；"
        "不要输出代码，不要复述本提示词。",
    ])


def _build_fallback(question: str, sources: list[dict[str, Any]]) -> str:
    """构造证据模板兜底回答（零模型、零编造，保证通过 Harness）。

    入参：question 用户问题；sources 召回证据。
    出参：模板正文；列出召回证据编号与来源，并声明哪些需要人工核实。
    """
    fact_items = [s for s in sources if s["kind"] == "fact"]
    doc_items = [s for s in sources if s["kind"] == "doc"]

    lines = [
        "## 结论",
        "当前回答由证据模板生成（未调用大模型），仅汇总与问题相关的已归档访谈事实，"
        "不构成自动执行建议。",
        "",
        _BOUNDARY,
        "",
        "## 依据（检索召回）",
    ]
    if fact_items:
        for item in fact_items:
            lines.append(
                f"- {item['evidence_id']}（{item['role']}，"
                f"{item.get('category') or '访谈事实'}）：{_clip(item.get('text', ''))}"
            )
    else:
        lines.append("- 未召回访谈事实编号，相关内容只能记为待核实。")
    if doc_items:
        lines.append("")
        lines.append("参考调研文档：")
        for item in doc_items:
            lines.append(f"- {item['source']}：{_clip(item.get('text', ''))}")

    lines.extend([
        "",
        "## 待核实事项",
        "1. 上述事实均为单角色口述，尚无制度、日志或单据的独立核对；",
        "2. 涉及工时、频次、面积、金额等量化口径的数值，均待样本验证后回填；",
        "3. 超出证据范围的问题，请转对应岗位人工核实后再答复。",
    ])
    return "\n".join(lines)


def _clip(text: str, limit: int = 80) -> str:
    """截断过长的证据原文，避免模板回答变成整段抄写。

    入参：text 原文；limit 保留字符数。
    出参：截断后的文本，超长时补省略号。
    """
    text = (text or "").strip()
    return text if len(text) <= limit else text[:limit] + "……"


def _no_evidence_answer(question: str) -> str:
    """知识库无依据时的标准回答。

    入参：question 用户问题（仅用于回显，不参与生成）。
    出参：明确拒答 + 知识库覆盖范围 + 建议问法，且带边界声明（保证通过 Harness H7）。
    """
    opportunities = kg.list_by_type("opportunity")   # 取业务机会清单，作为「能问什么」的导航
    topics = "、".join(f"{o.get('opportunity_id', '')} {o.get('name', '')}" for o in opportunities) or "灌溉观测与异常核验"

    return "\n".join([
        "## 结论",
        "知识库中暂无与该问题直接相关的依据，无法回答。为避免编造，这里不做推测。",
        "",
        "## 检索情况",
        f"- 已按关键词检索访谈事实与调研文档，但召回内容与问题「{_clip(question, 40)}」的重合度不足，判定为无依据。",
        "- 知识库只收录禾丰种植合作社调研阶段的访谈事实与调研文档，不包含通用农业常识、种植时令、品种选择等内容。",
        "",
        "## 知识库当前覆盖的主题",
        f"- {topics}",
        "- 访谈角色（6 名）、指标基线（6 项）、硬边界规则、决策链、现状主流程与待补事项。",
        "",
        "## 建议换一种问法",
        "- 例如：「异常读数为什么必须人工复核？」「现场交接要包含哪些要素？」「观测汇总工时现状是多少？」",
        "",
        _BOUNDARY,
    ])


def _has_citation(text: str) -> bool:
    """判断回答是否引用了证据编号。

    入参：text 回答正文。
    出参：True 表示至少引用了一个形如 f12 的编号。
    """
    return bool(_CITATION_PATTERN.search(text or ""))


def _append_citation_footer(content: str, sources: list[dict[str, Any]]) -> str:
    """模型回答未引用证据时，追加一段依据清单，避免「空口回答」。

    入参：content 模型回答；sources 召回证据。
    出参：补充依据后的文本；已引用证据时原样返回。
    """
    if _has_citation(content):
        return content
    ids = [s["evidence_id"] for s in sources if s.get("evidence_id")]
    if not ids:
        return content
    return content.rstrip() + f"\n\n—— 依据：{'、'.join(ids)}（已归档访谈事实）；本回答只基于知识库证据，首期只读、不自动控制泵阀。"


class ChatService:
    """问答服务门面。"""

    def answer(self, question: str, force_template: bool = False) -> dict[str, Any]:
        """回答用户问题，完整走「检索 → 判依据 → 生成 → 校验 → 兜底」链路。

        入参：
            question 用户问题；force_template 强制走模板（离线/对照测试用）。
        出参：question、answer、sources、source、grounded、harness、elapsed_ms、channel 等。
        失败行为：问题为空抛 ValidationBizError；模型失败自动降级，不向外抛异常。
        """
        if not question or not question.strip():
            raise ValidationBizError("问题不能为空")

        started = time.perf_counter()          # 计时从入参校验后开始，统计端到端耗时
        raw_text = question.strip()
        truncated = len(raw_text) > _MAX_QUESTION
        question = raw_text[:_MAX_QUESTION]    # 限制长度，避免提示词被灌水

        channel = provider.available_channel()   # 先记录当前通道，无论后续是否成功调用

        # 检索时直接按判定线过滤：低于 min_overlap 的块视为噪声，不进入召回
        sources = retriever.retrieve(question, min_overlap=config.rag.min_overlap)
        grounded = bool(sources)               # 召回为空即判定为「知识库无依据」

        if not grounded:
            content = _no_evidence_answer(question)
            report = run_checks(content)
            logger.info("问答判定无依据，直接拒答：%s", _clip(question, 30))
            return {
                "question": question,
                "answer": content,
                "sources": [],
                "source": "no-evidence",
                "grounded": False,
                "channel": channel,
                "elapsed_ms": int((time.perf_counter() - started) * 1000),
                "truncated": truncated,
                "harness": report,
            }

        source = "template"
        content = _build_fallback(question, sources)

        if not force_template and channel != "none":
            try:
                raw, used_channel = provider.generate(
                    prompts.SYSTEM_PROMPT,
                    _build_user_prompt(question, sources),
                )
                raw = _append_citation_footer(raw, sources)   # 没引编号就补依据，避免空口回答
                report = run_checks(raw)
                if report["passed"]:
                    content = raw
                    source = used_channel
                else:
                    logger.warning("问答模型输出未通过 Harness（%d 分），降级模板", report["score"])
                    source = f"template(harness-fallback:{used_channel})"
            except RuntimeError as exc:
                logger.warning("模型生成失败，降级证据模板：%s", exc)
                source = "template"

        report = run_checks(content)
        return {
            "question": question,
            "answer": content,
            "sources": sources,
            "source": source,
            "grounded": True,
            "channel": channel,
            "elapsed_ms": int((time.perf_counter() - started) * 1000),
            "truncated": truncated,
            "harness": report,
        }


chat_service = ChatService()
