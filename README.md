# ttup - 终端文件上传工具

一个简单实用的终端命令行文件上传工具，支持网页版和命令行客户端，可将文件上传到服务器并获取可下载链接。

## 功能特性

- 🖥️ **网页版** - 浏览器直接访问，拖拽上传
- 📟 **命令行客户端** - 终端快速上传
- 🔗 **完整链接** - 上传后返回完整下载链接（显示服务器真实IP）
- ⏰ **过期时间** - 支持设置文件过期时间 (1h, 24h, 7d 等)
- 🔢 **下载次数** - 支持设置下载次数限制 (阅后即焚)
- 🗑️ **自动清理** - 过期或达下载限制的文件自动删除
- 🎲 **唯一ID** - 8位字符ID，避免文件名冲突
- 📁 **任意格式** - 支持所有文件格式
- 📡 **多方式上传** - 支持网页、命令行、curl 上传
- ⚙️ **系统服务** - 支持 systemd 服务管理

## 安装

### 从 wheel 包安装

```bash
pip install ttup-1.9.0-py3-none-any.whl
```

### 从源码安装

```bash
git clone https://codeberg.org/ttup/ttup.git
cd ttup
pip install -e .
```

## 快速开始

### 1. 启动服务端

```bash
ttup-server
```

服务端默认监听 `http://0.0.0.0:7888`，上传目录为 `~/.ttup/uploads`

### 2. 使用方式

#### 🌐 网页版 (推荐)

在浏览器中打开: `http://your-server-ip:7888/`

- **发送文件**: 拖拽文件到上传区域，可设置过期时间和下载次数
- **接收文件**: 输入8位取件码获取文件

#### 📟 命令行客户端

```bash
# 基本用法
ttup 文件名.txt

# 指定服务端
ttup -s http://192.168.1.100:7888 bigfile.zip

# 或设置环境变量
export TTUP_SERVER=http://your-server:7888
ttup file.pdf
```

#### 📡 curl 上传

```bash
# 基本上传
curl -F "file=@文件名" http://localhost:7888/upload

# 带过期时间 (1小时)
curl -F "file=@文件" -F "expires_in=1h" http://localhost:7888/upload

# 带下载次数限制 (只能下载3次)
curl -F "file=@文件" -F "max_downloads=3" http://localhost:7888/upload

# 组合使用
curl -F "file=@文件" -F "expires_in=24h" -F "max_downloads=5" http://localhost:7888/upload
```

返回示例:

```json
{
  "file_id": "abc12345",
  "filename": "document.pdf",
  "ext": ".pdf",
  "size": 1024000,
  "expires_at": "2026-02-19T10:30:00",
  "max_downloads": 5,
  "url": "http://192.168.1.100:7888/file/abc12345"
}
```

> 注意: 返回的 `url` 会自动显示服务器的真实IP地址，而非 `localhost` 或 `127.0.0.1`

## 高级功能

### 设置过期时间

| 参数    | 说明   | 示例   |
| ----- | ---- | ---- |
| `1s`  | 1秒   | 临时分享 |
| `1m`  | 1分钟  |      |
| `1h`  | 1小时  | 短期分享 |
| `24h` | 24小时 |      |
| `7d`  | 7天   | 长期分享 |
| `30d` | 30天  |      |
| `1w`  | 1周   |      |

```bash
# 1小时后过期
ttup -e 1h file.pdf

# 7天后过期
ttup -e 7d document.doc
```

### 设置下载次数

```bash
# 只能下载 3 次
ttup -n 3 secret.txt

# 阅后即焚 (只能下载 1 次)
ttup -n 1 sensitive.pdf
```

### 组合使用

```bash
# 24小时或下载5次后失效
ttup -e 24h -n 5 bigfile.zip
```

### 自动清理

服务端会自动清理以下文件：
- **过期文件**: 到达过期时间后自动删除
- **达限文件**: 下载次数达到限制后自动删除
- **启动清理**: 服务启动时自动清理所有过期/失效文件

## 命令行参数

### ttup (客户端)

```
用法: ttup [OPTIONS] FILENAME

选项:
  -s, --server TEXT        服务端地址 (默认从 TTUP_SERVER 环境变量读取)
  -e, --expires-in TEXT    文件过期时间，如 1h, 24h, 7d
  -n, --max-downloads INT  最大下载次数
  -v, --verbose            显示详细输出
  -V, --version            显示版本号
  -h, --help               显示帮助信息
```

### ttup-server (服务端)

```
用法: ttup-server [OPTIONS]

选项:
  -p, --port INTEGER   服务端口 (默认: 7888)
  -H, --host TEXT      绑定地址 (默认: 0.0.0.0)
  -d, --dir TEXT       上传目录 (默认: ~/.ttup/uploads)
  -V, --version        显示版本号
  -h, --help           显示帮助信息
```

## 系统服务管理

### 安装为系统服务

```bash
sudo ./scripts/install.sh
```

安装后可使用 systemctl 管理：

```bash
systemctl status ttup-server   # 查看状态
systemctl start ttup-server    # 启动服务
systemctl stop ttup-server     # 停止服务
systemctl restart ttup-server  # 重启服务
journalctl -u ttup-server -f   # 查看日志
```

### 卸载系统服务

```bash
sudo ./scripts/uninstall.sh
```

## API 接口

| 方法     | 路径              | 描述     | 参数                                    |
| ------ | --------------- | ------ | ------------------------------------- |
| POST   | /upload         | 上传文件   | `file`, `expires_in`, `max_downloads` |
| GET    | /file/{file_id} | 下载文件   |                                       |
| GET    | /info/{file_id} | 获取文件信息 |                                       |
| DELETE | /file/{file_id} | 删除文件   |                                       |
| GET    | /health         | 健康检查   |                                       |

## 部署到云服务器

### 1. 安装

```bash
pip install ttup-1.9.0-py3-none-any.whl
```

### 2. 安装系统服务

```bash
sudo ./scripts/install.sh
```

### 3. 配置 Nginx 反向代理 (可选)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:7888;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    client_max_body_size 100M;
}
```

### 4. 开放端口

```bash
sudo ufw allow 80/tcp
sudo ufw allow 7888/tcp
```

### 5. HTTPS 配置 (生产环境)

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot -d your-domain.com --nginx --agree-tos --email your-email@example.com
```

## 使用示例

```bash
# 客户端上传
$ ttup document.pdf
正在上传: document.pdf ...
上传成功!
下载链接: http://192.168.1.100:7888/file/abc12345

# curl 上传
$ curl -F "file=@test.txt" http://localhost:7888/upload
{"file_id":"xyz98765","filename":"test.txt","url":"http://192.168.1.100:7888/file/xyz98765",...}

# 下载文件
$ curl -O http://192.168.1.100:7888/file/abc12345
```

## 项目结构

```
ttup/
├── ttup/
│   ├── __init__.py
│   ├── __main__.py      # ttup-server 入口
│   ├── cli.py           # ttup 客户端
│   ├── ttup_server.py   # FastAPI 服务端
│   └── static/
│       └── index.html   # 网页界面
├── scripts/
│   ├── install.sh       # 安装系统服务
│   └── uninstall.sh     # 卸载系统服务
├── setup.py
├── MANIFEST.in
├── LICENSE
└── README.md
```

## 许可证

MIT License

## 主页

https://codeberg.org/ttup/ttup
