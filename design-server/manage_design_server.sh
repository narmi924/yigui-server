#!/bin/bash

# --- 配置区 ---
# 获取脚本所在的绝对路径
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# 定义虚拟环境的激活路径
VENV_ACTIVATE="$DIR/env/bin/activate"

# 定义日志文件路径
UVICORN_LOG="$DIR/uvicorn_log.txt"
WORKER_LOG="$DIR/worker_log.txt"

# 定义PID文件路径 (用于精确地管理进程，比pkill更安全)
UVICORN_PID_FILE="$DIR/uvicorn.pid"
WORKER_PID_FILE="$DIR/worker.pid"

# --- 函数定义区 ---

# 启动服务的函数
start() {
    echo "正在启动 Yigui Design Server..."

    # 检查服务是否已在运行
    if [ -f "$UVICORN_PID_FILE" ] && ps -p $(cat "$UVICORN_PID_FILE") > /dev/null; then
        echo "FastAPI 服务 (Uvicorn) 已在运行中。"
    else
        echo "启动 FastAPI 服务 (Uvicorn)..."
        # 激活虚拟环境并以后台模式启动uvicorn
        source "$VENV_ACTIVATE"
        nohup uvicorn design_api:app --host 0.0.0.0 --port 8002 > "$UVICORN_LOG" 2>&1 &
        # 将新进程的ID写入PID文件
        echo $! > "$UVICORN_PID_FILE"
        deactivate
        echo "FastAPI 服务已启动，PID: $(cat $UVICORN_PID_FILE)"
    fi

    if [ -f "$WORKER_PID_FILE" ] && ps -p $(cat "$WORKER_PID_FILE") > /dev/null; then
        echo "后台任务处理器 (Dramatiq) 已在运行中。"
    else
        echo "启动后台任务处理器 (Dramatiq)..."
        # 激活虚拟环境并以后台模式启动dramatiq
        source "$VENV_ACTIVATE"
        nohup dramatiq -p 2 task_processor > "$WORKER_LOG" 2>&1 &
        echo $! > "$WORKER_PID_FILE"
        deactivate
        echo "后台任务处理器已启动，PID: $(cat $WORKER_PID_FILE)"
    fi
    echo "服务启动完成。"
}

# 停止服务的函数
stop() {
    echo "正在停止 Yigui Design Server..."

    if [ -f "$UVICORN_PID_FILE" ]; then
        PID=$(cat "$UVICORN_PID_FILE")
        echo "停止 FastAPI 服务 (PID: $PID)..."
        # 使用 kill -0 检查进程是否存在，避免报错
        if ps -p $PID > /dev/null; then
           kill "$PID"
        fi
        rm "$UVICORN_PID_FILE" # <--- 修正了这里的变量名
    else
        echo "FastAPI 服务未在运行。"
    fi

    if [ -f "$WORKER_PID_FILE" ]; then
        PID=$(cat "$WORKER_PID_FILE")
        echo "停止后台任务处理器 (PID: $PID)..."
        if ps -p $PID > /dev/null; then
           kill "$PID"
        fi
        rm "$WORKER_PID_FILE"
    else
        echo "后台任务处理器未在运行。"
    fi
    echo "服务停止完成。"
}

# 检查服务状态的函数
status() {
    echo "检查 Yigui Design Server 状态..."

    if [ -f "$UVICORN_PID_FILE" ] && ps -p $(cat "$UVICORN_PID_FILE") > /dev/null; then
        echo "✅ FastAPI 服务 (Uvicorn) 正在运行，PID: $(cat $UVICORN_PID_FILE)"
    else
        echo "❌ FastAPI 服务 (Uvicorn) 已停止。"
    fi

    if [ -f "$WORKER_PID_FILE" ] && ps -p $(cat "$WORKER_PID_FILE") > /dev/null; then
        echo "✅ 后台任务处理器 (Dramatiq) 正在运行，PID: $(cat $WORKER_PID_FILE)"
    else
        echo "❌ 后台任务处理器 (Dramatiq) 已停止。"
    fi
}


# --- 主逻辑区 ---
# 根据传入的第一个参数（$1）来决定执行哪个函数
case "$1" in
    start)
        start
        ;;
    stop)
        stop
        ;;
    status)
        status
        ;;
    restart)
        stop
        sleep 2
        start
        ;;
    *)
        echo "使用方法: $0 {start|stop|status|restart}"
        exit 1
esac

exit 0
