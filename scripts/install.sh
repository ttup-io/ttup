#!/bin/bash
# ttup 服务安装脚本
# 将 ttup-server 添加到系统服务

set -e

SERVICE_NAME="ttup-server"
SERVICE_USER=${SERVICE_USER:-$(whoami)}
SERVICE_PORT=${SERVICE_PORT:-7888}
SERVICE_DIR=${SERVICE_DIR:-/home/$SERVICE_USER/ttup}

# 检查是否为 root 用户
if [ "$EUID" -ne 0 ] && [ "$SERVICE_USER" != "$(whoami)" ]; then 
    echo "请使用 root 用户运行此脚本，或设置 SERVICE_USER 环境变量"
    exit 1
fi

echo "正在安装 $SERVICE_NAME 服务..."

# 创建 systemd 服务文件
cat > /etc/systemd/system/${SERVICE_NAME}.service << EOF
[Unit]
Description=ttup 文件上传服务
After=network.target

[Service]
Type=simple
User=${SERVICE_USER}
WorkingDirectory=${SERVICE_DIR}
ExecStart=/usr/local/bin/ttup-server -p ${SERVICE_PORT}
Restart=always
RestartSec=5
Environment="PATH=/usr/local/bin:/usr/bin:/bin:${HOME}/.local/bin"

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
