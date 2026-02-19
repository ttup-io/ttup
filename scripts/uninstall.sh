#!/bin/bash
# ttup 服务卸载脚本
# 从系统服务中移除 ttup-server

set -e

SERVICE_NAME="ttup-server"

echo "正在卸载 $SERVICE_NAME 服务..."

# 停止服务
if systemctl is-active --quiet ${SERVICE_NAME}; then
    echo "停止服务..."
    systemctl stop ${SERVICE_NAME}
fi

# 禁用服务
if systemctl is-enabled --quiet ${SERVICE_NAME}; then
    echo "禁用服务..."
    systemctl disable ${SERVICE_NAME}
fi

# 删除服务文件
if [ -f /etc/systemd/system/${SERVICE_NAME}.service ]; then
    echo "删除服务文件..."
    rm -f /etc/systemd/system/${SERVICE_NAME}.service
fi

# 重新加载 systemd
systemctl daemon-reload
systemctl reset-failed

echo ""
echo "=========================================="
echo "$SERVICE_NAME 服务已卸载!"
echo "=========================================="
