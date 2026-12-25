#!/bin/bash

# --- 配置区 ---
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
VENV_ACTIVATE="$DIR/env/bin/activate"
LOG_FILE="$DIR/log.txt"
PID_FILE="$DIR/uvicorn.pid"
APP_NAME="main:app"

# --- 函数定义区 ---
start() {
    echo "正在启动 Yigui Model Server..."
    if [ -f "$PID_FILE" ] && ps -p $(cat "$PID_FILE") > /dev/null; then
        echo "Model Server 已在运行中。"
    else
        echo "启动 Model Server (Uvicorn)..."
        source "$VENV_ACTIVATE"
        nohup uvicorn "$APP_NAME" --host 0.0.0.0 --port 8000 > "$LOG_FILE" 2>&1 &
        echo $! > "$PID_FILE"
        deactivate
        echo "Model Server 已启动，PID: $(cat $PID_FILE)"
    fi
}

stop() {
    echo "正在停止 Yigui Model Server..."
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p $PID > /dev/null; then
           kill "$PID"
           echo "已停止 Model Server (PID: $PID)。"
        fi
        rm "$PID_FILE"
    else
        echo "Model Server 未在运行。"
    fi
}

status() {
    echo "检查 Yigui Model Server 状态..."
    if [ -f "$PID_FILE" ] && ps -p $(cat "$PID_FILE") > /dev/null; then
        echo "✅ Model Server 正在运行，PID: $(cat $PID_FILE)"
    else
        echo "❌ Model Server 已停止。"
    fi
}

# --- 新增：定义restart函数 ---
restart() {
    echo "正在重启 Yigui Model Server..."
    stop
    sleep 2 # 等待2秒确保进程已完全关闭
    start
}


# --- 主逻辑区 (修正) ---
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
        # 明确调用我们上面定义的restart函数
        restart
        ;;
    *)
        echo "使用方法: $0 {start|stop|status|restart}"
        exit 1
esac

exit 0
