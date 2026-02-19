#!/bin/bash
# ttup 服务安装脚本
# 将 ttup-server 添加到系统服务

set -e

SERVICE_NAME="ttup-server"

# 检测当前用户
if [ -n "$SERVICE_USER" ]; then
    CURRENT_USER=$(whoami)
else
    CURRENT_USER=$(whoami)
    SERVICE_USER=${CURRENT_USER}
fi

SERVICE_PORT=${SERVICE_PORT:-7888}

# 查找 ttup-server 命令路径
TTUP_SERVER_PATH=$(which ttup-server 2>/dev/null || echo "")
if [ -z "$TTUP_SERVER_PATH" ]; then
    # 尝试常见安装路径
    for path in ~/.local/bin/ttup-server /usr/local/bin/ttup-server /usr/bin/ttup-server; do
        if [ -x "$path" ]; then
            TTUP_SERVER_PATH="$path"
            break
        fi
    done
fi

if [ -z "$TTUP_SERVER_PATH" ]; then
    echo "错误: 找不到 ttup-server 命令，请确保已安装 ttup"
    exit 1
fi

echo "找到 ttup-server: $TTUP_SERVER_PATH"

# 获取用户的 home 目录
SERVICE_HOME=$(getent passwd "$SERVICE_USER" | cut -d: -f6)
if [ -z "$SERVICE_HOME" ]; then
    SERVICE_HOME="/home/$SERVICE_USER"
fi

echo "正在安装 $SERVICE_NAME 服务..."
echo "服务用户: $SERVICE_USER"
echo "服务端口: $SERVICE_PORT"

# 创建 systemd 服务文件
cat > /etc/systemd/system/${SERVICE_NAME}.service << EOF
[Unit]
Description=ttup 文件上传服务
After=network.target

[Service]
Type=simple
User=${SERVICE_USER}
WorkingDirectory=${SERVICE_HOME}
ExecStart=${TTUP_SERVER_PATH} -p ${SERVICE_PORT}
Restart=always
RestartSec=5
Environment="PATH=/usr/local/bin:/usr/bin:/bin:${SERVICE_HOME}/.local/bin"
Environment="HOME=${SERVICE_HOME}"

[Install]
WantedBy=multi-user.target
EOF

# 重新加载 systemd
systemctl daemon-reload

# 启用服务
systemctl enable ${SERVICE_NAME}

# 启动服务
systemctl start ${SERVICE_NAME}

echo ""
echo "=========================================="
echo "$SERVICE_NAME 服务已安装!"
echo "=========================================="
echo "服务状态: systemctl status $SERVICE_NAME"
echo "启动服务: systemctl start $SERVICE_NAME"
echo "停止服务: systemctl stop $SERVICE_NAME"
echo "查看日志: journalctl -u $SERVICE_NAME -f"
echo "=========================================="
