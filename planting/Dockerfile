# ============================================================
# 种植灌溉与农事记录 · 调研智能体 MVP 镜像（容器内自带 Ollama）
# 构建：docker build -t planting-agent .
# 运行：docker run -p 8000:8000 planting-agent
# 说明：镜像内预装 Ollama 与 qwen3:0.6b，启动即走本地模型推理，
#       不接任何云端模型 API；模型不可用时自动降级证据模板，服务不中断。
# ============================================================
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    OLLAMA_MODELS=/ollama-models \
    OLLAMA_ENABLED=true \
    OLLAMA_BASE_URL=http://127.0.0.1:11434 \
    OLLAMA_MODEL=qwen3:0.6b

WORKDIR /app

# 运行 Ollama 所需的基础工具：curl 下载安装脚本，zstd 解包模型层
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates zstd \
    && rm -rf /var/lib/apt/lists/*

# 安装 Ollama 可执行文件
RUN curl -fsSL https://ollama.com/install.sh | sh

# 构建期把模型拉进镜像，避免每次冷启动重复下载（qwen3:0.6b 约 0.5GB）
RUN nohup ollama serve > /tmp/ollama-build.log 2>&1 & \
    for i in $(seq 1 40); do curl -sf http://127.0.0.1:11434/api/tags > /dev/null && break; sleep 2; done; \
    ollama pull "$OLLAMA_MODEL"; \
    pkill -f "ollama serve" || true

# 先复制依赖清单，利用镜像层缓存
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 复制工程代码与文档
COPY . .

EXPOSE 8000

# 启动脚本：先拉起 Ollama 并等它就绪，再启动 Web 服务
CMD ["sh", "/app/start.sh"]