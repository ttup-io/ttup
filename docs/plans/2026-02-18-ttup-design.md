# ttup 终端文件上传工具实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task.

**Goal:** 开发一个终端命令行文件上传工具，服务端用 FastAPI，客户端用 Python CLI

**Architecture:** 
- 服务端：FastAPI 单文件，监听 7888 端口
- 客户端：Python 包，通过 pip 安装为 ttup 命令
- 存储：本地文件系统 uploads/ 目录
- 文件ID：UUID v4 避免文件名冲突

**Tech Stack:** Python, FastAPI, uvicorn, click, requests

---

### Task 1: 创建服务端 server.py

**Files:**
- Create: `server.py`

**Step 1: 创建服务端代码**

```python
import os
import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="ttup 文件上传服务")

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    file_ext = os.path.splitext(file.filename)[1]
    file_path = os.path.join(UPLOAD_DIR, file_id + file_ext)
    
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
    
    return {"file_id": file_id, "filename": file.filename, "ext": file_ext}

@app.get("/file/{file_id}")
async def download_file(file_id: str):
    for ext in ["", ".txt", ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".zip", ".doc", ".docx"]:
        file_path = os.path.join(UPLOAD_DIR, file_id + ext)
        if os.path.exists(file_path):
            return FileResponse(file_path)
    
    raise HTTPException(status_code=404, detail="文件不存在")

@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7888)
```

**Step 2: 测试运行**

```bash
python server.py
```

---

### Task 2: 创建客户端包

**Files:**
- Create: `ttup/__init__.py`
- Create: `ttup/cli.py`
- Create: `setup.py`

**Step 1: 创建 ttup/__init__.py**

```python
__version__ = "1.0.0"
```

**Step 2: 创建 ttup/cli.py**

```python
#!/usr/bin/env python3
import os
import sys
import click
import requests

DEFAULT_SERVER = os.environ.get("TTUP_SERVER", "http://localhost:7888")

@click.command()
@click.argument("filename", type=click.Path(exists=True))
@click.option("-s", "--server", default=DEFAULT_SERVER, help="服务端地址")
@click.version_option(version="1.0.0")
def main(filename: str, server: str):
    """上传文件到云端并获取下载链接"""
    
    if not os.path.isfile(filename):
        click.echo(f"错误: 文件不存在: {filename}", err=True)
        sys.exit(1)
    
    filename_only = os.path.basename(filename)
    file_size = os.path.getsize(filename)
    
    click.echo(f"正在上传: {filename_only} ({file_size} bytes)")
    
    try:
        with open(filename, "rb") as f:
            files = {"file": (filename_only, f)}
            response = requests.post(f"{server}/upload", files=files, timeout=300)
        
        if response.status_code == 200:
            data = response.json()
            file_id = data["file_id"]
            ext = data["ext"]
            
            download_url = f"{server}/file/{file_id}"
            click.echo(f"\n上传成功!")
            click.echo(f"下载链接: {download_url}")
        else:
            click.echo(f"上传失败: {response.status_code} - {response.text}", err=True)
            sys.exit(1)
            
    except requests.exceptions.ConnectionError:
        click.echo(f"错误: 无法连接到服务器 {server}", err=True)
        click.echo("请确保服务端已启动，或设置 TTUP_SERVER 环境变量", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
```

**Step 3: 创建 setup.py**

```python
from setuptools import setup, find_packages

setup(
    name="ttup",
    version="1.0.0",
    description="终端文件上传工具",
    author="ttup",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "click>=8.0.0",
        "requests>=2.28.0",
    ],
    entry_points={
        "console_scripts": [
            "ttup=ttup.cli:main",
        ],
    },
    python_requires=">=3.7",
)
```

---

### Task 3: 测试

**Step 1: 启动服务端**

```bash
python server.py
```

**Step 2: 安装客户端**

```bash
pip install -e .
```

**Step 3: 测试上传**

```bash
echo "test content" > test.txt
ttup test.txt
```

---

### Task 4: 创建文档

**Files:**
- Create: `README.md`

包含：安装依赖、启动服务端、使用示例、部署说明
