<div align="center">

# 🚀 ttup

**简单高效的终端文件上传工具**

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-2.0.0-orange.svg)](https://codeberg.org/ttup/ttup)

一款轻量级的文件传输工具，支持网页端和命令行，让文件分享变得简单快捷。

[快速开始](#-快速开始) • [功能特性](#-功能特性) • [安装](#-安装) • [使用文档](#-使用文档)

</div>

---

## ✨ 功能特性

<table>
<tr>
<td width="50%">

### 🖥️ 多端支持
- **网页版** - 拖拽上传，简洁美观
- **命令行** - 终端快速操作
- **curl** - 脚本友好接口

</td>
<td width="50%">

### 🔒 安全可控
- **过期时间** - 1s/1m/1h/1d/1w
- **下载限制** - 阅后即焚模式
- **自动清理** - 过期文件自动删除

</td>
</tr>
<tr>
<td width="50%">

### 🎯 简洁高效
- **8位取件码** - 简单易记
- **真实IP链接** - 无需配置
- **零依赖服务** - 开箱即用

</td>
<td width="50%">

### 📦 开箱即用
- **单文件部署** - 无需数据库
- **跨平台** - Linux/macOS/Windows
- **Python 3.8+** - 广泛兼容

</td>
</tr>
</table>

---

## 📦 安装

### 方式一：Wheel 包安装（推荐）

```bash
pip install ttup-2.0.0-py3-none-any.whl
```

### 方式二：源码安装

```bash
git clone https://codeberg.org/ttup/ttup.git
cd ttup
pip install -e .
```

<details>
<summary>📋 系统要求</summary>

- Python 3.8 或更高版本
- 无需额外数据库
- 支持所有主流操作系统

</details>

---

## 🚀 快速开始

### 1️⃣ 启动服务端

```bash
ttup-server
```

```
==================================================
ttup 文件上传服务 v2.0.0
==================================================
上传目录: /home/user/.ttup/uploads
监听地址: http://0.0.0.0:7888
==================================================
访问 http://localhost:7888 使用网页版
==================================================
```

### 2️⃣ 上传文件

**网页版** → 浏览器打开 `http://localhost:7888`

**命令行** → 
```bash
ttup document.pdf
```

**curl** →
```bash
curl -F "file=@document.pdf" http://localhost:7888/upload
```

### 3️⃣ 下载文件

```bash
# 命令行下载
curl -O http://localhost:7888/file/abc12345

# 或直接浏览器打开链接
```

---

## 📖 使用文档

### 客户端命令 (ttup)

```
用法: ttup [OPTIONS] FILENAME

选项:
  -s, --server TEXT        服务端地址
  -e, --expires-in TEXT    过期时间 (1h, 24h, 7d)
  -n, --max-downloads INT  最大下载次数
  -v, --verbose            详细输出
  -V, --version            显示版本
  -h, --help               显示帮助
```

### 服务端命令 (ttup-server)

```
用法: ttup-server [OPTIONS]

选项:
  -p, --port INTEGER   端口 (默认: 7888)
  -H, --host TEXT      地址 (默认: 0.0.0.0)
  -d, --dir TEXT       目录 (默认: ~/.ttup/uploads)
  -V, --version        显示版本
  -h, --help           显示帮助
```

### 使用示例

| 场景 | 命令 |
|------|------|
| 基本上传 | `ttup file.pdf` |
| 1小时后过期 | `ttup -e 1h file.pdf` |
| 只能下载3次 | `ttup -n 3 file.pdf` |
| 阅后即焚 | `ttup -n 1 secret.txt` |
| 组合使用 | `ttup -e 24h -n 5 file.zip` |

### 过期时间格式

| 参数 | 说明 | 示例 |
|------|------|------|
| `1s` | 1秒 | 临时分享 |
| `1m` | 1分钟 | 短期分享 |
| `1h` | 1小时 | 常用 |
| `24h` | 24小时 | 一天有效 |
| `7d` | 7天 | 一周有效 |
| `1w` | 1周 | 长期分享 |

---

## 🌐 API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/upload` | 上传文件 |
| `GET` | `/file/{id}` | 下载文件 |
| `GET` | `/info/{id}` | 文件信息 |
| `DELETE` | `/file/{id}` | 删除文件 |
| `GET` | `/health` | 健康检查 |

### 上传示例

```bash
curl -F "file=@test.txt" \
     -F "expires_in=24h" \
     -F "max_downloads=5" \
     http://localhost:7888/upload
```

```json
{
  "file_id": "abc12345",
  "filename": "test.txt",
  "url": "http://192.168.1.100:7888/file/abc12345",
  "expires_at": "2026-02-20T10:00:00",
  "max_downloads": 5
}
```

---

## 🚢 生产部署

### 方式一：Cloudflare Workers（推荐）

无需服务器，免费部署到 Cloudflare：

```bash
cd cf
npm install
npx wrangler login
npx wrangler kv:namespace create TTUP_KV
# 更新 wrangler.toml 中的 KV ID
npm run deploy
```

详见 [cf/README.md](cf/README.md)

### 方式二：自有服务器

#### 后台运行

```bash
nohup ttup-server > /var/log/ttup.log 2>&1 &
```

#### Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:7888;
        proxy_set_header Host $host;
        client_max_body_size 100M;
    }
}
```

#### 开放端口

```bash
sudo ufw allow 7888/tcp
```

---

## 📁 项目结构

```
ttup/
├── ttup/                  # Python 服务端
│   ├── __main__.py        # 服务端入口
│   ├── cli.py             # 客户端
│   ├── ttup_server.py     # FastAPI 服务
│   └── static/
│       └── index.html     # 网页界面
├── cf/                    # Cloudflare Workers 部署
│   ├── src/
│   │   └── index.ts       # Worker 代码
│   ├── package.json
│   └── wrangler.toml
├── setup.py
├── LICENSE
└── README.md
```

---

## 📜 许可证

[MIT License](LICENSE)

---

## 🔗 相关链接

- **项目主页**: https://codeberg.org/ttup/ttup
- **问题反馈**: https://codeberg.org/ttup/ttup/issues

---

<div align="center">

**如果觉得有用，请给个 ⭐ Star 支持一下！**

Made with ❤️ by ttup

</div>
