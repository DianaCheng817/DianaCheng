"""真实模型调用留痕：跑一次完整问答链路，把调用事实写入 logs/agent-trace.jsonl。

用途：证明「不是纸面 Agent」——记录模型名、通道、耗时、召回证据、Harness 结果。
用法：
    python scripts/llm_trace.py                 # 默认问一句
    python scripts/llm_trace.py "自定义问题"
失败行为：链路异常时以退出码 1 结束，不吞异常。
"""

from __future__ import annotations   # 类型注解延迟求值

import json                          # 写入 JSONL 留痕
import sys                           # 参数与退出码
import time                          # 计时
from datetime import datetime        # 时间戳
from pathlib import Path             # 路径

ROOT = Path(__file__).resolve().parents[1]   # 项目根目录
if str(ROOT) not in sys.path:                # 保证可导入 app 包
    sys.path.insert(0, str(ROOT))

from app.core.config import config            # noqa: E402  配置单例
from app.services.chat import chat_service    # noqa: E402  问答服务


def main() -> int:
    """执行一次真实调用并落盘留痕。"""
    question = sys.argv[1] if len(sys.argv) > 1 else "灌溉计划为什么不能只按固定周期执行？"
    started = time.time()                                    # 开始计时
    result = chat_service.answer(question, force_template=False)   # 不强制模板，走真实模型优先
    elapsed = round(time.time() - started, 2)                # 耗时（秒）

    record = {
        "time": datetime.now().isoformat(timespec="seconds"),   # 调用时间
        "question": question,                                   # 输入问题
        "channel": result.get("source"),                        # 实际使用的通道：ollama / remote / template
        "model": config.ollama.model_name,                      # 配置中的模型名
        "elapsed_seconds": elapsed,                             # 端到端耗时
        "answer_chars": len(result.get("answer", "")),          # 回答长度
        "sources": [s.get("evidence_id") or s.get("source") for s in result.get("sources", [])],  # 召回证据编号
        "harness_passed": result.get("harness", {}).get("passed"),   # 合规校验结果
        "harness_score": result.get("harness", {}).get("score"),     # 合规得分
    }

    log_dir = ROOT / "logs"                                  # 留痕目录
    log_dir.mkdir(parents=True, exist_ok=True)               # 不存在则创建
    log_path = log_dir / "agent-trace.jsonl"                 # 追加写入
    with log_path.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(json.dumps(record, ensure_ascii=False, indent=2))  # 控制台输出，便于截图
    print(f"\n留痕已追加：{log_path.relative_to(ROOT)}")
    return 0 if record["harness_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
