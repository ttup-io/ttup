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
    # 如果是通过 sudo 运行，获取实际用户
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

# 首先尝试 which 命令
TTUP_SERVER_PATH=$(which ttup-server 2>/dev/null || echo "")

# 如果 which 找不到，尝试常见路径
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
    echo ""
    echo "或手动指定路径:"
    echo "  TTUP_SERVER_PATH=/path/to/ttup-server ./install.sh"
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

# 查找 Python 解释器路径
PYTHON_PATH=""
if [ -x "$SERVICE_HOME/.local/bin/python3" ]; then
    PYTHON_PATH="$SERVICE_HOME/.local/bin/python3"
elif [ -x "/usr/bin/python3" ]; then
    PYTHON_PATH="/usr/bin/python3"
elif [ -x "/usr/local/bin/python3" ]; then
    PYTHON_PATH="/usr/local/bin/python3"
else
    PYTHON_PATH="python3"
fi

echo "Python 路径: $PYTHON_PATH"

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
    echo "检测到 Docker 环境"
fi

# 创建 systemd 服务文件
echo ""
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

# 显示服务状态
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
