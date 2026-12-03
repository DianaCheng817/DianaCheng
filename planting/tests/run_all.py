"""测试总入口：一次跑完全部用例，并把结果同时写入 tests/logs/。

用法：
    python tests/run_all.py                 # 运行全部
    python tests/run_all.py -p "test_03*"   # 只跑 HTTP 端到端
    python tests/run_all.py --list          # 列出用例

产出：tests/logs/run-YYYYMMDD-HHMMSS.log，可直接作为测试证据提交。
失败行为：存在失败用例时进程以退出码 1 结束，方便接入 CI。
"""

from __future__ import annotations   # 类型注解延迟求值

import argparse                      # 命令行参数
import datetime                      # 日志时间戳
import platform                      # 记录运行环境
import subprocess                    # 读取 git 提交号
import sys                           # 解释器信息与退出码
import unittest                      # 测试框架
from pathlib import Path             # 路径计算

ROOT = Path(__file__).resolve().parents[1]    # 项目根目录
LOG_DIR = ROOT / "tests" / "logs"             # 日志目录


class Tee:
    """把写入同时转发到控制台与日志文件。"""

    def __init__(self, *streams) -> None:
        """入参：若干可写流。"""
        self.streams = streams    # 保存全部目标流

    def write(self, text: str) -> None:
        """写一段文本到所有目标流。"""
        for stream in self.streams:
            stream.write(text)
            stream.flush()        # 立即落盘，避免崩溃丢日志

    def flush(self) -> None:
        """刷新所有目标流。"""
        for stream in self.streams:
            stream.flush()


def _git_commit() -> str:
    """读取当前提交号，取不到时返回 unknown。"""
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT),
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def main() -> int:
    """执行测试并返回退出码。"""
    parser = argparse.ArgumentParser(description="项目测试总入口")
    parser.add_argument("-p", "--pattern", default="test_*.py", help="用例文件匹配模式")
    parser.add_argument("--list", action="store_true", help="只列出用例，不执行")
    args = parser.parse_args()

    LOG_DIR.mkdir(parents=True, exist_ok=True)                     # 确保日志目录存在
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")      # 时间戳
    log_path = LOG_DIR / f"run-{stamp}.log"                        # 日志文件路径
    log_file = open(log_path, "w", encoding="utf-8")               # 打开日志

    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern=args.pattern)
    if args.list:                                                  # 仅列举
        for case in suite:
            for test in case:
                print(test.id())
        log_file.close()
        return 0

    tee = Tee(sys.stdout, log_file)                                # 双写
    tee.write("=" * 64 + "\n")
    tee.write(f"测试时间：{datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n")
    tee.write(f"提交版本：{_git_commit()}\n")
    tee.write(f"运行环境：Python {platform.python_version()} / {platform.platform()}\n")
    tee.write("=" * 64 + "\n\n")

    runner = unittest.TextTestRunner(stream=tee, verbosity=2)      # 详细输出
    result = runner.run(suite)                                     # 执行
    total = result.testsRun                                        # 用例总数
    failures = len(result.failures) + len(result.errors)           # 失败数
    tee.write("\n" + "-" * 64 + "\n")
    tee.write(f"合计 {total} 项 / 失败 {failures} 项 / 跳过 {len(result.skipped)} 项\n")
    tee.write(f"日志已保存：{log_path.relative_to(ROOT)}\n")
    tee.write("-" * 64 + "\n")
    log_file.close()
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
