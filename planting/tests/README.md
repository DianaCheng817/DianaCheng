# 测试说明

三层测试，全部只用 Python 标准库（`unittest`），不引入 pytest 等额外依赖。

## 快速运行

```powershell
# 在项目根目录执行
python tests\run_all.py
```

运行结束后：

- 控制台输出逐条结果；
- 日志写入 `tests/logs/run-YYYYMMDD-HHMMSS.log`，含提交号、Python 版本与平台信息；
- 存在失败用例时退出码为 1。

## 三层测试

| 文件 | 层次 | 是否需启动服务 | 覆盖内容 |
| --- | --- | --- | --- |
| `test_01_contract.py` | 静态契约 | 否 | 交付物清单、README 六要素、文档编号、证据命名、LICENSE、密钥泄漏、Dockerfile、单文件体积 |
| `test_02_domain.py` | 领域逻辑 | 否 | `scripts/verify.py` 全量通过、Harness 正负样本、RAG 召回、六关卡生成、模板兜底链路 |
| `test_03_http.py` | HTTP 端到端 | 是（自动拉起 8123 端口） | `/health`、首页、Wiki 只读、公开检索、未登录拦截、注册→登录→问答、Harness 接口 |

## 单独运行

```powershell
python -m unittest tests.test_01_contract -v
python -m unittest tests.test_02_domain -v
python -m unittest tests.test_03_http -v
```

## 已知限制

1. `test_03_http.py` 会在 `./data/users.json` 写入一个随机测试账号（`ci` 前缀），该目录已被 `.gitignore` 忽略；
2. HTTP 用例固定使用 8123 端口，若被占用会启动失败，可改文件内 `PORT` 常量；
3. 本地无 Ollama 时，问答链路自动走证据模板，因此用例断言的是「模板兜底可用」，不校验模型生成质量；
4. 测试不覆盖前端交互，`app/static/index.html` 仅做可访问性检查。

## 环境准备

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

无网络环境可复用已有虚拟环境：设置 `PYTHONPATH` 指向该环境的 `Lib\site-packages` 后用系统 Python 运行。
