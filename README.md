# DianaCheng · 课程仓库

成御萌（学号 f25011102）的课程仓库。**本仓库包含两大部分：开源创新思维课程的选题项目，以及往期课程作业归档。**

> 选题项目请直接看 [`planting/`](planting/README.md)：禾丰种植合作社种植灌溉与农事记录调研智能体（FastAPI + RAG + 知识图谱 + Harness + 分层权限），含完整业务挖掘、现场调研、技术方案、测试与部署配置。

## 一、目录导览

| 目录 / 文件 | 性质 | 内容说明 |
| --- | --- | --- |
| **`planting/`** | **选题项目（主要交付）** | 种植灌溉与农事记录：`docs/01–07` 阶段文档、`app/` 可运行服务、`tests/` 三层测试、`Dockerfile` 与部署蓝图 |
| `0922_ollama/` | 往期作业归档 | 本地大模型 Ollama 实验：模型下载与调用记录、调用方式对比 |
| `0929_百炼智能体/` | 往期作业归档 | 阿里云百炼平台智能体作业：FlowAgent 指南、设计思想分析、Streamlit 演示 |
| `0929_假期作业_小龙虾/` | 往期作业归档 | 假期作业：可运行的 Agent 小项目（含百炼版） |
| `周四第二次作业/` | 往期作业归档 | Gelu 算子实现与数值校验 |
| `周四第三次作业/` | 往期作业归档 | 开源合规与许可证检测报告、ScanCode 扫描原始产物 |
| `数据结构作业/` | 往期作业归档 | 顺序表「我的歌单」：10 万条数据规模实测 |
| `成御萌的简历.html` | 个人材料 | 单文件简历网页 |
| `0915课程作业网页.html` | 往期作业归档 | HTML 基础练习 |
| `_shots/` | 截图原料 | 界面截图原图（正式证据已归档到 `planting/docs/evidence/`） |

**口径说明**：除 `planting/` 外的目录属于往期课程作业与个人材料，不计入选题项目工作量；选题项目的代码、文档、测试、证据全部位于 `planting/` 内，可独立拷出运行。

## 二、选题项目速览

| 项 | 内容 |
| --- | --- |
| 业务场景 | 禾丰种植合作社灌溉计划与田间真实湿度（合成训练案例） |
| 核心结论 | 首期只做观测解释与灌溉建议、系统只读、异常不驱动执行 |
| 技术栈 | FastAPI + 本地 Ollama（不可用时模板降级）+ 词元打分 RAG + NetworkX 知识图谱 + 8 条 Harness 规则 + JWT 分层权限 |
| 测试 | 三层 21 项自动化用例全通过，日志入库 `planting/tests/logs/` |
| 部署 | `Dockerfile` + `render.yaml` 蓝图，平台侧授权后分配公网地址 |
| 许可证 | MIT（见 `planting/LICENSE`） |

快速运行：

```powershell
cd planting
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py          # http://127.0.0.1:8000
python tests\run_all.py
```

## 三、技术栈（全仓）

- Python（FastAPI 服务、Ollama / 百炼 API 调用、Streamlit 界面、NumPy 数值校验）
- C++（算子 kernel 实现）
- HTML / CSS（简历与作业网页）
- Git 工作流：Conventional Commits、阶段标签 v0.1.0–v0.4.0

## 四、运行说明

`planting/` 的运行方式见该目录 README；其余各往期作业目录为独立作业，具体运行方式见目录内各自的 `README.md` 或 `提交内容.txt`。Python 项目一般执行：

```bash
pip install -r requirements.txt
python main.py
```

## 五、作者与许可

成御萌 · f25011102 · 上海杉达学院计算机科学与技术（卓越班）

选题项目代码采用 MIT 许可证，详见 [`planting/LICENSE`](planting/LICENSE)；往期作业仅用于课程存档，不单独授权。
