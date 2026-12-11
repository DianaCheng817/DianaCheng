#!/bin/sh
# 容器启动脚本：先起本地 Ollama，再起 FastAPI。
# Ollama 起不来也不阻塞服务：应用会按配置自动降级到证据模板。

set -u

echo "[start] 启动 Ollama ..."
ollama serve > /tmp/ollama.log 2>&1 &

# 最多等 60 秒（30 次 × 2 秒），就绪后再继续
i=0
while [ "$i" -lt 30 ]; do
    if curl -sf http://127.0.0.1:11434/api/tags > /dev/null 2>&1; then
        echo "[start] Ollama 就绪，模型列表："
        ollama list || true
        break
    fi
    i=$((i + 1))
    sleep 2
done

if [ "$i" -ge 30 ]; then
    echo "[start] 警告：Ollama 未在 60 秒内就绪，问答将走证据模板"
fi

echo "[start] 启动 Web 服务，端口 ${PORT:-8000}"
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"