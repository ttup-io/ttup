#!/bin/bash
# ttup 服务卸载脚本
# 从系统服务中移除 ttup-server

set -e

SERVICE_NAME="ttup-server"

echo "=========================================="
echo "  ttup-server 系统服务卸载脚本"
echo "=========================================="

# 检查是否为 root 用户
if [ "$EUID" -ne 0 ]; then
    echo "错误: 请使用 root 用户运行此脚本"
    echo "用法: sudo ./uninstall.sh"
    exit 1
fi

# 检查服务是否存在
if [ ! -f /etc/systemd/system/${SERVICE_NAME}.service ]; then
    echo "服务文件不存在，可能未安装或已被卸载"
    exit 0
fi

echo "正在卸载 $SERVICE_NAME 服务..."

# 停止服务 (systemd)
if systemctl is-active --quiet ${SERVICE_NAME} 2>/dev/null; then
    echo "停止服务..."
    systemctl stop ${SERVICE_NAME}
fi

# 停止 Docker 环境的进程
if [ -f /var/run/ttup-server.pid ]; then
    PID=$(cat /var/run/ttup-server.pid)
    if kill -0 "$PID" 2>/dev/null; then
        echo "停止进程 (PID: $PID)..."
        kill "$PID" 2>/dev/null || true
    fi
    rm -f /var/run/ttup-server.pid
fi

# 删除管理脚本
rm -f /usr/local/bin/ttup-server-start
rm -f /usr/local/bin/ttup-server-stop
rm -f /usr/local/bin/ttup-server-status

# 禁用服务
if systemctl is-enabled --quiet ${SERVICE_NAME} 2>/dev/null; then
    echo "禁用服务..."
    systemctl disable ${SERVICE_NAME}
fi

# 删除服务文件
echo "删除服务文件..."
rm -f /etc/systemd/system/${SERVICE_NAME}.service

# 重新加载 systemd
echo "重新加载 systemd..."
systemctl daemon-reload
systemctl reset-failed 2>/dev/null || true

echo ""
echo "=========================================="
echo "$SERVICE_NAME 服务已卸载!"
echo "=========================================="
echo ""
echo "注意: 上传的文件仍保存在 ~/.ttup/uploads 目录"
echo "如需删除，请手动执行: rm -rf ~/.ttup"
echo "=========================================="
