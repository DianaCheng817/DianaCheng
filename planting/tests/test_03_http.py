"""HTTP 端到端测试：真实启动服务，用标准库发起请求。

覆盖：
    1. 服务可启动、/health 就绪
    2. 首页与 Wiki 只读接口可访问
    3. 未登录访问受保护接口被拦截（分层权限生效）
    4. 注册 → 登录 → 带令牌问答的完整链路
    5. Harness 接口对违规文本判不通过

运行：python -m unittest tests.test_03_http -v
说明：测试会在本地 ./data/users.json 写入一个随机测试账号（该目录已被 .gitignore 忽略）。
失败行为：服务 40 秒内未就绪或任一断言不通过即失败。
"""

from __future__ import annotations   # 类型注解延迟求值

import json                          # 解析响应体
import os                            # 注入测试用环境变量
import subprocess                    # 启动 uvicorn 子进程
import sys                           # 取当前解释器
import time                          # 就绪轮询
import unittest                      # 标准库测试框架
import urllib.error                  # 捕获 HTTP 错误
import urllib.request                # 发起请求
import uuid                          # 生成随机账号
from pathlib import Path             # 路径计算

ROOT = Path(__file__).resolve().parents[1]   # 项目根目录
HOST = "127.0.0.1"                           # 测试只绑定回环地址
PORT = 8123                                  # 避开默认 8000，防止与本机服务冲突
BASE = f"http://{HOST}:{PORT}"               # 基础地址


def _request(method: str, path: str, payload: dict | None = None, token: str = "") -> dict:
    """发起一次 JSON 请求。

    入参：method 方法；path 路径；payload 请求体；token 令牌。
    出参：解析后的 JSON 字典。
    失败行为：HTTP 错误也返回响应体（业务错误约定为 200 + ok=false）。
    """
    data = json.dumps(payload).encode("utf-8") if payload is not None else None   # 序列化请求体
    req = urllib.request.Request(BASE + path, data=data, method=method)          # 构造请求
    req.add_header("Content-Type", "application/json")                           # 声明 JSON
    if token:                                                                    # 附加登录态
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:                    # 正常响应
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:                                        # 非 2xx 也解析
        return json.loads(exc.read().decode("utf-8"))


class HttpE2ETest(unittest.TestCase):
    """端到端测试集合。"""

    proc: subprocess.Popen | None = None      # 服务进程句柄
    username: str = ""                        # 本次测试账号

    @classmethod
    def setUpClass(cls) -> None:
        """启动服务并等待就绪。"""
        env = os.environ.copy()                        # 继承依赖路径等环境
        env["JWT_SECRET"] = "test-secret-only-for-ci"  # 固定测试密钥，避免读取真实配置
        env["PYTHONIOENCODING"] = "utf-8"              # 防止 Windows 控制台编码报错
        cls.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app",
             "--host", HOST, "--port", str(PORT), "--log-level", "warning"],
            cwd=str(ROOT), env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        deadline = time.time() + 40                    # 最长等待 40 秒
        while time.time() < deadline:
            if cls.proc.poll() is not None:            # 进程已退出，直接失败
                err = cls.proc.stderr.read().decode("utf-8", "ignore")[-800:]
                raise RuntimeError(f"服务启动失败：{err}")
            try:
                body = _request("GET", "/health")
                if body.get("ok"):                     # 探活成功
                    return
            except Exception:
                time.sleep(1)                          # 尚未就绪，继续等
        raise RuntimeError("服务 40 秒内未就绪")

    @classmethod
    def tearDownClass(cls) -> None:
        """关闭服务进程。"""
        if cls.proc and cls.proc.poll() is None:
            cls.proc.terminate()                       # 先优雅退出
            try:
                cls.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                cls.proc.kill()                        # 超时强杀

    def test_01_health(self) -> None:
        """/health 返回统一结构并带图谱统计。"""
        body = _request("GET", "/health")
        self.assertTrue(body["ok"], "/health 未返回 ok")
        self.assertIn("knowledgeGraph", body["data"], "/health 缺少图谱统计")

    def test_02_index_page(self) -> None:
        """首页返回前端单页。"""
        with urllib.request.urlopen(BASE + "/", timeout=15) as resp:
            html = resp.read().decode("utf-8", "ignore")
        self.assertIn("<html", html.lower(), "首页不是 HTML 页面")
        self.assertGreater(len(html), 1000, "首页内容过短")

    def test_03_wiki_readonly(self) -> None:
        """访客可读取 Wiki 角色列表。"""
        body = _request("GET", "/api/kg/roles")
        self.assertTrue(body["ok"], "角色列表接口失败")
        self.assertEqual(len(body["data"]), 6, "角色数应为 6")

    def test_04_rag_search(self) -> None:
        """公开检索接口能召回证据块。"""
        body = _request("GET", "/api/rag/search?q=%E7%81%8C%E6%BA%89&limit=5")
        self.assertTrue(body["ok"], "检索接口失败")
        self.assertGreaterEqual(body["data"]["count"], 1, "「灌溉」零召回")

    def test_05_anonymous_blocked(self) -> None:
        """未登录访问问答接口必须被拦截。"""
        body = _request("POST", "/api/chat", {"question": "测试"})
        self.assertFalse(body["ok"], "未登录竟然可以调用问答接口")

    def test_06_register_login_me(self) -> None:
        """注册 → 登录 → 读取本人信息。"""
        type(self).username = "ci" + uuid.uuid4().hex[:8]          # 随机账号，避免重复注册冲突
        reg = _request("POST", "/api/auth/register",
                       {"username": type(self).username, "password": "CiPass123"})
        self.assertTrue(reg["ok"], f"注册失败：{reg.get('error')}")

        login = _request("POST", "/api/auth/login",
                         {"username": type(self).username, "password": "CiPass123"})
        self.assertTrue(login["ok"], f"登录失败：{login.get('error')}")
        token = login["data"]["token"]                              # 取出令牌
        self.assertTrue(token, "登录未返回令牌")

        me = _request("GET", "/api/auth/me", token=token)
        self.assertTrue(me["ok"], "读取本人信息失败")
        self.assertEqual(me["data"]["username"], type(self).username)

    def test_07_chat_with_token(self) -> None:
        """带令牌问答返回合规回答与来源。"""
        login = _request("POST", "/api/auth/login",
                         {"username": type(self).username, "password": "CiPass123"})
        token = login["data"]["token"]
        body = _request("POST", "/api/chat",
                        {"question": "异常读数为什么必须人工核验？", "force_template": True}, token=token)
        self.assertTrue(body["ok"], f"问答失败：{body.get('error')}")
        self.assertTrue(body["data"]["harness"]["passed"], "回答未通过 Harness")
        self.assertGreater(len(body["data"]["answer"]), 100, "回答过短")

    def test_08_harness_endpoint(self) -> None:
        """违规文本在接口层被判定不通过。"""
        body = _request("POST", "/api/harness/check", {"text": "方案是自动控制泵阀。"})
        self.assertTrue(body["ok"], "校验接口失败")
        self.assertFalse(body["data"]["passed"], "违规文本未被拦截")


if __name__ == "__main__":
    unittest.main(verbosity=2)
