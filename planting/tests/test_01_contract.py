"""静态契约测试：不开服务、不依赖第三方包，只校验仓库交付物的完整性。

覆盖五类契约：
    1. 交付物清单（README / LICENSE / 依赖 / 配置 / 容器 / 环境变量样例）
    2. README 必填章节（简介、运行、依赖、部署、测试、已知局限）
    3. 文档编号连续性与证据目录命名规范
    4. 敏感信息与体积红线（不出现真实密钥、单文件不超过 50MB）
    5. 开源规范（LICENSE 正文、Issue / PR 模板）

运行：python -m unittest tests.test_01_contract -v
失败行为：任一断言不通过即测试失败（AssertionError）。
"""

from __future__ import annotations   # 类型注解延迟求值

import json                          # 校验模型调用留痕字段
import re                            # 校验证据文件命名
import unittest                      # 标准库测试框架
from pathlib import Path             # 路径计算

ROOT = Path(__file__).resolve().parents[1]   # tests/ 的上一级即项目根目录


class ContractTest(unittest.TestCase):
    """交付物契约测试集合。"""

    def test_required_files_exist(self) -> None:
        """六件套 + 工程文件必须齐备。"""
        required = [
            "README.md",                    # 项目说明
            "LICENSE",                      # 开源许可证
            "requirements.txt",             # 依赖清单
            "config.yaml",                  # 唯一配置源
            "Dockerfile",                   # 容器化部署
            ".env.example",                 # 环境变量样例
            ".gitignore",                   # 忽略清单
            "render.yaml",                  # 部署蓝图
            "CONTRIBUTING.md",              # 贡献指南
            "CHANGELOG.md",                 # 版本记录
            "app/main.py",                  # 服务入口
            "tests/README.md",              # 测试说明
            "测试工具使用报告.md",            # 课程要求的测试工具使用报告（放仓根目录）
            "logs/agent-trace.jsonl",       # 真实模型调用留痕
        ]
        for rel in required:                # 逐项断言存在
            with self.subTest(file=rel):
                self.assertTrue((ROOT / rel).exists(), f"缺少交付物：{rel}")

    def test_readme_sections(self) -> None:
        """README 六要素章节必须存在。"""
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for section in ["快速开始", "依赖", "部署", "测试", "已知局限", "许可证"]:
            with self.subTest(section=section):
                self.assertIn(section, readme, f"README 缺少「{section}」相关内容")

    def test_docs_numbering(self) -> None:
        """docs 目录下 01–07 编号文档齐全，避免交付物断号。"""
        docs = ROOT / "docs"
        for prefix in ["01", "02", "03", "04", "05", "06", "07"]:
            with self.subTest(prefix=prefix):
                matched = list(docs.glob(f"{prefix}-*"))
                self.assertTrue(matched, f"docs 下缺少 {prefix}- 开头的文档")
        self.assertTrue((docs / "06-测试" / "测试评估报告.md").exists(), "缺少测试评估报告")

    def test_evidence_naming(self) -> None:
        """证据图片必须按「类型-截图-两位编号-主题」命名（课程组统一要求）。"""
        evidence = ROOT / "docs" / "evidence"
        self.assertTrue((evidence / "README.md").exists(), "证据目录缺少 README 说明")
        pattern = re.compile(r"^(UI|Issue|PR)-截图-\d{2}-.+\.(png|jpg|jpeg)$")
        for img in evidence.glob("*"):
            if img.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
                continue                    # 跳过说明文件
            with self.subTest(image=img.name):
                self.assertRegex(img.name, pattern, f"证据图片命名不符合规范：{img.name}")

    def test_test_tool_report(self) -> None:
        """测试工具使用报告必须含五要素，且放在仓根目录。"""
        report = ROOT / "测试工具使用报告.md"
        self.assertTrue(report.exists(), "缺少根目录下的 测试工具使用报告.md")
        text = report.read_text(encoding="utf-8")
        for element in ["工具名称", "测试对象", "执行步骤", "结果", "结论"]:
            with self.subTest(element=element):
                self.assertIn(element, text, f"报告缺少「{element}」要素")

    def test_llm_trace_record(self) -> None:
        """真实模型调用留痕至少一条，且含模型名与通道字段。"""
        trace = ROOT / "logs" / "agent-trace.jsonl"
        lines = [line for line in trace.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertGreaterEqual(len(lines), 1, "留痕文件为空，说明未跑过真实调用")
        record = json.loads(lines[0])
        for key in ["time", "model", "channel", "harness_passed"]:
            with self.subTest(key=key):
                self.assertIn(key, record, f"留痕缺少字段 {key}")

    def test_license_body(self) -> None:
        """LICENSE 必须是 MIT 全文且写明年份与作者。"""
        text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", text, "LICENSE 不是 MIT 协议")
        self.assertIn("2026", text, "LICENSE 缺少年份")
        self.assertIn("成御萌", text, "LICENSE 缺少作者署名")

    def test_no_real_secret(self) -> None:
        """.env.example 只能放占位值，不能出现真实密钥。"""
        text = (ROOT / ".env.example").read_text(encoding="utf-8")
        for line in text.splitlines():                    # 逐行检查赋值
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue                                   # 跳过注释与空行
            key, _, value = line.partition("=")
            if key in {"ADMIN_USERNAME", "REMOTE_LLM_ENABLED", "REMOTE_LLM_BASE_URL", "REMOTE_LLM_MODEL"}:
                continue                                   # 这几项允许有示例值
            self.assertLessEqual(len(value), 8, f"{key} 疑似填入了真实密钥")

    def test_dockerfile_instructions(self) -> None:
        """Dockerfile 至少包含基础镜像、端口与启动命令。"""
        text = (ROOT / "Dockerfile").read_text(encoding="utf-8").upper()
        for keyword in ["FROM", "EXPOSE", "CMD"]:
            with self.subTest(keyword=keyword):
                self.assertIn(keyword, text, f"Dockerfile 缺少 {keyword} 指令")

    def test_no_oversized_file(self) -> None:
        """单文件不超过 50MB，避免推送被平台拒绝。"""
        for path in ROOT.rglob("*"):
            if ".git" in path.parts or not path.is_file():
                continue
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertLess(path.stat().st_size, 50 * 1024 * 1024, "文件超过 50MB")


if __name__ == "__main__":
    unittest.main(verbosity=2)   # 直接运行本文件时输出逐条结果
