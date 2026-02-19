#!/bin/bash
# ttup 服务安装脚本
# 将 ttup-server 添加到系统服务

set -e

SERVICE_NAME="ttup-server"
SERVICE_PORT=${SERVICE_PORT:-7888}
SERVICE_DIR=${SERVICE_DIR:-}

echo "=========================================="
echo "  ttup-server 系统服务安装脚本"
echo "=========================================="

# 检查是否为 root 用户
if [ "$EUID" -ne 0 ]; then
    echo "错误: 请使用 root 用户运行此脚本"
    echo "用法: sudo ./install.sh"
    exit 1
fi

# 检测当前用户（如果未指定 SERVICE_USER）
if [ -z "$SERVICE_USER" ]; then
    if [ -n "$SUDO_USER" ]; then
        SERVICE_USER="$SUDO_USER"
    else
        SERVICE_USER="root"
    fi
fi

echo "服务用户: $SERVICE_USER"
echo "服务端口: $SERVICE_PORT"

# 查找 ttup-server 命令路径
TTUP_SERVER_PATH=""
POSSIBLE_PATHS=(
    "/usr/local/bin/ttup-server"
    "/usr/bin/ttup-server"
    "/root/.local/bin/ttup-server"
    "/home/$SERVICE_USER/.local/bin/ttup-server"
)

TTUP_SERVER_PATH=$(which ttup-server 2>/dev/null || echo "")

if [ -z "$TTUP_SERVER_PATH" ]; then
    for path in "${POSSIBLE_PATHS[@]}"; do
        if [ -x "$path" ]; then
            TTUP_SERVER_PATH="$path"
            break
        fi
    done
fi

if [ -z "$TTUP_SERVER_PATH" ]; then
    echo "错误: 找不到 ttup-server 命令"
    echo ""
    echo "请确保已安装 ttup:"
    echo "  pip install ttup-1.9.0-py3-none-any.whl"
    exit 1
fi

echo "ttup-server 路径: $TTUP_SERVER_PATH"

# 获取用户的 home 目录
SERVICE_HOME=""
if command -v getent &> /dev/null; then
    SERVICE_HOME=$(getent passwd "$SERVICE_USER" 2>/dev/null | cut -d: -f6)
fi

if [ -z "$SERVICE_HOME" ]; then
    if [ "$SERVICE_USER" = "root" ]; then
        SERVICE_HOME="/root"
    else
        SERVICE_HOME="/home/$SERVICE_USER"
    fi
fi

echo "用户目录: $SERVICE_HOME"

# 设置上传目录参数
DIR_OPTION=""
if [ -n "$SERVICE_DIR" ]; then
    DIR_OPTION="-d $SERVICE_DIR"
    echo "上传目录: $SERVICE_DIR"
else
    echo "上传目录: ~/.ttup/uploads (默认)"
fi

# 检查是否在 Docker 容器中
IS_DOCKER=0
if [ -f /.dockerenv ] || grep -q 'docker\|lxc' /proc/1/cgroup 2>/dev/null; then
    IS_DOCKER=1
fi

# 检查 systemd 是否可用
SYSTEMD_AVAILABLE=0
if pidof systemd > /dev/null 2>&1; then
    SYSTEMD_AVAILABLE=1
fi

echo ""

# Docker 环境且无 systemd
if [ "$IS_DOCKER" = "1" ] && [ "$SYSTEMD_AVAILABLE" = "0" ]; then
    echo "检测到 Docker 环境 (无 systemd)"
    echo ""
    echo "Docker 容器默认不运行 systemd，提供以下运行方式:"
    echo ""
    echo "=========================================="
    echo "方式 1: 直接运行 (推荐)"
    echo "=========================================="
    echo ""
    echo "  $TTUP_SERVER_PATH -p ${SERVICE_PORT}"
    echo ""
    echo "方式 2: 后台运行"
    echo "=========================================="
    echo ""
    echo "  nohup $TTUP_SERVER_PATH -p ${SERVICE_PORT} > /var/log/ttup-server.log 2>&1 &"
    echo ""
    echo "方式 3: 创建启动脚本"
    echo "=========================================="
    
    # 创建启动脚本
    cat > /usr/local/bin/ttup-server-start << EOF
#!/bin/bash
# ttup-server 启动脚本

PID_FILE="/var/run/ttup-server.pid"
LOG_FILE="/var/log/ttup-server.log"
TTUP_CMD="${TTUP_SERVER_PATH}"
TTUP_PORT="${SERVICE_PORT}"
TTUP_DIR="${DIR_OPTION}"

# 检查是否已运行（检查 pid 文件和进程）
if [ -f "\$PID_FILE" ]; then
    OLD_PID=\$(cat "\$PID_FILE")
    if kill -0 "\$OLD_PID" 2>/dev/null; then
        echo "ttup-server 已在运行中 (PID: \$OLD_PID)"
        exit 0
    else
        rm -f "\$PID_FILE"
    fi
fi

echo "正在启动 ttup-server..."

# 启动服务
nohup \$TTUP_CMD -p \$TTUP_PORT \$TTUP_DIR > "\$LOG_FILE" 2>&1 &
NEW_PID=\$!

# 保存 pid
echo \$NEW_PID > "\$PID_FILE"

# 等待启动
sleep 2

# 检查是否成功
if kill -0 \$NEW_PID 2>/dev/null; then
    echo "ttup-server 启动成功! (PID: \$NEW_PID)"
    echo "访问地址: http://localhost:\${TTUP_PORT}"
    echo "日志文件: \$LOG_FILE"
else
    echo "ttup-server 启动失败，请查看日志:"
    echo "  cat \$LOG_FILE"
    rm -f "\$PID_FILE"
    exit 1
fi
EOF

    chmod +x /usr/local/bin/ttup-server-start

    # 创建停止脚本
    cat > /usr/local/bin/ttup-server-stop << EOF
#!/bin/bash
# ttup-server 停止脚本

PID_FILE="/var/run/ttup-server.pid"

echo "正在停止 ttup-server..."

if [ -f "\$PID_FILE" ]; then
    PID=\$(cat "\$PID_FILE")
    if kill -0 "\$PID" 2>/dev/null; then
        kill "\$PID"
        sleep 1
        if kill -0 "\$PID" 2>/dev/null; then
            kill -9 "\$PID"
        fi
    fi
    rm -f "\$PID_FILE"
else
    # 如果没有 pid 文件，尝试通过进程名查找
    pkill -f "ttup-server" 2>/dev/null || true
fi

echo "ttup-server 已停止"
EOF

    chmod +x /usr/local/bin/ttup-server-stop

    # 创建状态检查脚本
    cat > /usr/local/bin/ttup-server-status << EOF
#!/bin/bash
# ttup-server 状态检查脚本

PID_FILE="/var/run/ttup-server.pid"

if [ -f "\$PID_FILE" ]; then
    PID=\$(cat "\$PID_FILE")
    if kill -0 "\$PID" 2>/dev/null; then
        echo "ttup-server 正在运行 (PID: \$PID)"
        exit 0
    fi
fi

echo "ttup-server 未运行"
exit 1
EOF

    chmod +x /usr/local/bin/ttup-server-status

    echo ""
    echo "已创建管理脚本:"
    echo "  启动服务: ttup-server-start"
    echo "  停止服务: ttup-server-stop"
    echo "  查看状态: ttup-server-status"
    echo "  查看日志: cat /var/log/ttup-server.log"
    echo ""
    
    # 清理旧的假进程状态
    rm -f /var/run/ttup-server.pid
    
    # 询问是否立即启动
    read -p "是否立即启动服务? [y/N] " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        ttup-server-start
    fi
    
    exit 0
fi

# 正常 systemd 环境
echo "正在创建 systemd 服务文件..."

cat > /etc/systemd/system/${SERVICE_NAME}.service << EOF
[Unit]
Description=ttup 文件上传服务
After=network.target

[Service]
Type=simple
User=${SERVICE_USER}
WorkingDirectory=${SERVICE_HOME}
ExecStart=${TTUP_SERVER_PATH} -p ${SERVICE_PORT} ${DIR_OPTION}
Restart=always
RestartSec=5
Environment="PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:${SERVICE_HOME}/.local/bin"
Environment="HOME=${SERVICE_HOME}"
Environment="PYTHONUNBUFFERED=1"

[Install]
WantedBy=multi-user.target
EOF

echo "服务文件已创建: /etc/systemd/system/${SERVICE_NAME}.service"

# 重新加载 systemd
echo ""
echo "正在重新加载 systemd..."
systemctl daemon-reload

# 启用服务
echo "正在启用服务..."
systemctl enable ${SERVICE_NAME}

# 启动服务
echo "正在启动服务..."
systemctl start ${SERVICE_NAME}

# 等待服务启动
sleep 2

# 检查服务状态
echo ""
echo "=========================================="
echo "$SERVICE_NAME 服务已安装!"
echo "=========================================="

if systemctl is-active --quiet ${SERVICE_NAME}; then
    echo "状态: 运行中 ✓"
    echo ""
    echo "访问地址: http://localhost:${SERVICE_PORT}"
else
    echo "状态: 启动失败 ✗"
    echo ""
    echo "请查看日志排查问题:"
    echo "  journalctl -u ${SERVICE_NAME} -xe"
fi

echo ""
echo "常用命令:"
echo "  查看状态: systemctl status ${SERVICE_NAME}"
echo "  启动服务: systemctl start ${SERVICE_NAME}"
echo "  停止服务: systemctl stop ${SERVICE_NAME}"
echo "  重启服务: systemctl restart ${SERVICE_NAME}"
echo "  查看日志: journalctl -u ${SERVICE_NAME} -f"
echo ""
echo "卸载服务: ./scripts/uninstall.sh"
echo "=========================================="
