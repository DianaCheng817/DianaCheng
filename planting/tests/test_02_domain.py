"""领域逻辑测试：直接调用应用层，不启动 HTTP 服务。

覆盖：
    1. 阶段验证脚本 scripts/verify.py 全量通过（52 项离线断言）
    2. Harness 正样本放行 / 六类负样本拦截
    3. RAG 召回可用性（多关键词至少命中一条，且块结构完整）
    4. 六个关卡生成结果均通过合规校验
    5. 模型不可用时的降级链路（模板兜底，服务不中断）

运行：python -m unittest tests.test_02_domain -v
"""

from __future__ import annotations   # 类型注解延迟求值

import subprocess                    # 调用阶段验证脚本
import sys                           # 修改导入路径
import unittest                      # 标准库测试框架
from pathlib import Path             # 路径计算

ROOT = Path(__file__).resolve().parents[1]   # 项目根目录
if str(ROOT) not in sys.path:                # 保证能导入 app 包
    sys.path.insert(0, str(ROOT))

from app.harness.checker import run_checks      # noqa: E402  Harness 入口
from app.kg.graph import kg                     # noqa: E402  知识图谱单例
from app.rag.retriever import retriever         # noqa: E402  RAG 检索器
from app.services.chat import chat_service      # noqa: E402  问答服务
from app.services.stage import stage_service    # noqa: E402  关卡生成服务


class DomainTest(unittest.TestCase):
    """应用层行为测试集合。"""

    @classmethod
    def setUpClass(cls) -> None:
        """一次性加载图谱与检索索引，避免每个用例重复构建。"""
        kg.load()            # 幂等加载
        retriever.build()    # 构建索引

    def test_verify_script_all_pass(self) -> None:
        """阶段验证脚本必须 0 失败。"""
        proc = subprocess.run(                                     # 以子进程方式执行，隔离全局状态
            [sys.executable, str(ROOT / "scripts" / "verify.py")],
            cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", timeout=180,
        )
        self.assertEqual(proc.returncode, 0, f"verify.py 退出码非 0：{proc.stdout[-800:]}")
        self.assertIn("失败 0 项", proc.stdout, "验证脚本存在失败项")

    def test_harness_positive_and_negative(self) -> None:
        """合规文本放行，越界文本必须阻断。"""
        good = "首期只做观测解释与灌溉建议，不自动控制泵阀，系统只读（f05）。人工汇总约 90 分钟（f12，待样本验证）。"
        self.assertTrue(run_checks(good)["passed"], "合规文本被误拦")

        negatives = {
            "自动控制泵阀": "方案是自动控制泵阀，实现自动灌溉。",
            "未访谈角色": "交付给农户和台账管理员确认。",
            "虚构编号": "证据编号 E01 已确认。",
            "越界编号": "见 f99 记录。",
            "自创数值": "每次误判占用 25-40 分钟。",
            "缺边界声明": "建议增加传感器数量。",
        }
        for name, text in negatives.items():                     # 逐条断言被拦截
            with self.subTest(case=name):
                report = run_checks(text)
                self.assertFalse(report["passed"], f"{name} 未被拦截")
                self.assertTrue(report["blocked"], f"{name} 未触发阻断")

    def test_rag_recall(self) -> None:
        """五个业务关键词均应召回证据块，且块字段完整。"""
        for query in ["灌溉", "交接五要素", "传感器", "旱情", "质控"]:
            with self.subTest(query=query):
                hits = retriever.retrieve(query, top_k=5)
                self.assertGreaterEqual(len(hits), 1, f"「{query}」零召回")
                for hit in hits:                                  # 结构完整性
                    self.assertIn("text", hit)
                    self.assertIn("kind", hit)

    def test_all_stage_tasks_pass_harness(self) -> None:
        """六个关卡模板输出必须全部通过合规校验。"""
        tasks = stage_service.list_tasks()
        self.assertEqual(len(tasks), 6, f"关卡数应为 6，实际 {len(tasks)}")
        for task in tasks:
            with self.subTest(task=task["key"]):
                result = stage_service.generate(task["key"], force_template=True)
                self.assertTrue(result["harness"]["passed"], f"{task['key']} 未通过 Harness")
                self.assertGreater(len(result["content"]), 800, f"{task['key']} 正文过短")

    def test_chat_fallback_chain(self) -> None:
        """模板兜底链路必须返回来源字段与合规回答（模拟模型不可用）。"""
        result = chat_service.answer("异常读数为什么必须人工核验？", force_template=True)
        self.assertTrue(result["harness"]["passed"], "兜底回答未通过 Harness")
        self.assertGreater(len(result["answer"]), 100, "兜底回答过短")
        self.assertIn("sources", result, "缺少来源字段")
        self.assertEqual(result["source"], "template", "未走模板兜底通道")


if __name__ == "__main__":
    unittest.main(verbosity=2)
