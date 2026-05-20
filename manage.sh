#!/bin/bash

# Configuration
BACKEND_PORT=5002
FRONTEND_PORT=5175
BACKEND_APP="app.py"
BACKEND_PID_FILE="backend.pid"
FRONTEND_PID_FILE="frontend.pid"

# Detection of Virtual Environment
if [ -f "./.venv/bin/python3" ]; then
    PYTHON_EXEC="./.venv/bin/python3"
else
    PYTHON_EXEC="python3"
fi

start() {
    echo "--- Starting Options IQ Gemini Full Stack ---"
    
    # 1. Start Backend
    if [ -f $BACKEND_PID_FILE ] && ps -p $(cat $BACKEND_PID_FILE) > /dev/null; then
        echo "Backend is already running (PID: $(cat $BACKEND_PID_FILE))"
    else
        echo "Starting Backend on port $BACKEND_PORT..."
        nohup $PYTHON_EXEC -u $BACKEND_APP > backend.log 2>&1 &
        echo $! > $BACKEND_PID_FILE
        echo "Backend started (PID: $(cat $BACKEND_PID_FILE))"
    fi

    # 2. Start Frontend
    if [ -f $FRONTEND_PID_FILE ] && ps -p $(cat $FRONTEND_PID_FILE) > /dev/null; then
        echo "Frontend is already running (PID: $(cat $FRONTEND_PID_FILE))"
    else
        echo "Starting Frontend on port $FRONTEND_PORT..."
        cd frontend
        nohup npm run dev > ../frontend.log 2>&1 &
        echo $! > ../$FRONTEND_PID_FILE
        cd ..
        echo "Frontend started (PID: $(cat $FRONTEND_PID_FILE))"
    fi
    
    echo "Full stack is up! Logs: backend.log, frontend.log"
}

stop() {
    echo "--- Stopping Options IQ Gemini Full Stack ---"
    
    # 1. Stop Backend
    if [ -f $BACKEND_PID_FILE ]; then
        PID=$(cat $BACKEND_PID_FILE)
        echo "Stopping Backend (PID: $PID)..."
        kill -9 $PID 2>/dev/null && rm $BACKEND_PID_FILE
    else
        PID=$(lsof -t -i:$BACKEND_PORT)
        if [ -n "$PID" ]; then
            echo "Killing Backend on port $BACKEND_PORT (PID: $PID)..."
            kill -9 $PID
        fi
    fi

    # 2. Stop Frontend
    if [ -f $FRONTEND_PID_FILE ]; then
        PID=$(cat $FRONTEND_PID_FILE)
        echo "Stopping Frontend (PID: $PID)..."
        kill -9 $PID 2>/dev/null
        rm $FRONTEND_PID_FILE
    else
        PID=$(lsof -t -i:$FRONTEND_PORT)
        if [ -n "$PID" ]; then
            echo "Killing Frontend on port $FRONTEND_PORT (PID: $PID)..."
            kill -9 $PID
        fi
    fi
    
    echo "Full stack stopped."
}

status() {
    echo "--- Status ---"
    if [ -f $BACKEND_PID_FILE ] && ps -p $(cat $BACKEND_PID_FILE) > /dev/null; then
        echo "Backend: RUNNING (PID: $(cat $BACKEND_PID_FILE))"
    else
        echo "Backend: STOPPED"
    fi

    if [ -f $FRONTEND_PID_FILE ] && ps -p $(cat $FRONTEND_PID_FILE) > /dev/null; then
        echo "Frontend: RUNNING (PID: $(cat $FRONTEND_PID_FILE))"
    else
        echo "Frontend: STOPPED"
    fi
}

case "$1" in
    start) start ;;
    stop) stop ;;
    restart) stop; sleep 2; start ;;
    status) status ;;
    *) echo "Usage: $0 {start|stop|restart|status}"; exit 1 ;;
esac
