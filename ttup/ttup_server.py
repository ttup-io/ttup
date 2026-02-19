#!/usr/bin/env python3
"""
ttup 文件上传服务端
使用 FastAPI 构建，提供文件上传和下载接口
支持文件过期时间和下载次数限制
"""

import os
import json
import datetime
import random
import string
from typing import Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, Form, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="ttup 文件上传服务", description="终端文件上传工具的服务端", version="1.1.0"
)


def cleanup_expired_files():
    """清理过期文件和达到下载限制的文件"""
    if not os.path.exists(METADATA_FILE):
        return

    metadata = load_metadata()
    files_to_delete = []

    for file_id, file_meta in metadata.items():
        should_delete = False

        # 检查是否过期
        if file_meta.get("expires_at"):
            try:
                expires_at_dt = datetime.datetime.fromisoformat(file_meta["expires_at"])
                if datetime.datetime.now() > expires_at_dt:
                    should_delete = True
            except (ValueError, TypeError):
                pass

        # 检查下载次数是否已用完
        if file_meta.get("max_downloads") is not None:
            download_count = file_meta.get("download_count", 0)
            if download_count >= file_meta["max_downloads"]:
                should_delete = True

        if should_delete:
            files_to_delete.append(file_id)

    # 删除过期或已达限制的文件
    for file_id in files_to_delete:
        delete_file_with_metadata(file_id)

    if files_to_delete:
        print(f"已清理 {len(files_to_delete)} 个过期/失效文件")


@app.on_event("startup")
async def startup_event():
    """服务器启动时清理过期文件"""
    cleanup_expired_files()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = os.environ.get("TTUP_UPLOAD_DIR", os.path.expanduser("~/.ttup/uploads"))
METADATA_FILE = os.path.join(UPLOAD_DIR, "metadata.json")

DEFAULT_EXPIRES_IN = None
DEFAULT_MAX_DOWNLOADS = None


def set_default_expires_in(value: str):
    """设置全局默认过期时间"""
    global DEFAULT_EXPIRES_IN
    DEFAULT_EXPIRES_IN = value


def set_default_max_downloads(value: int):
    """设置全局默认最大下载次数"""
    global DEFAULT_MAX_DOWNLOADS
    DEFAULT_MAX_DOWNLOADS = value


def get_local_ip() -> str:
    """获取本机IP地址"""
    try:
        import socket

        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


LOCAL_IP = get_local_ip()


def generate_file_id(length: int = 8) -> str:
    """生成指定长度的字母数字混合ID (数字+小写字母)"""
    chars = string.ascii_lowercase + string.digits
    return "".join(random.choice(chars) for _ in range(length))


def ensure_unique_file_id() -> str:
    """生成唯一的8位字母数字ID"""
    metadata = load_metadata()
    existing_ids = set(metadata.keys())

    while True:
        file_id = generate_file_id(8)
        if file_id not in existing_ids:
            return file_id


def load_metadata():
    """加载元数据"""
    if os.path.exists(METADATA_FILE):
        try:
            with open(METADATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
                elif isinstance(data, list):
                    return {}
        except (json.JSONDecodeError, Exception):
            return {}
    return {}


def save_metadata(metadata):
    """保存元数据"""
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)


def parse_expires_in(expires_in: str) -> Optional[datetime.datetime]:
    """
    解析过期时间字符串
    支持格式: 1s(秒), 1m(分), 1h(小时), 1d(天), 1w(周)
    """
    if not expires_in:
        return None

    expires_in = expires_in.strip().lower()

    units = {
        "s": 1,
        "m": 60,
        "h": 3600,
        "d": 86400,
        "w": 604800,
    }

    for unit, seconds in units.items():
        if expires_in.endswith(unit):
            try:
                value = int(expires_in[:-1])
                return datetime.datetime.now() + datetime.timedelta(
                    seconds=value * seconds
                )
            except ValueError:
                raise HTTPException(
                    status_code=400, detail=f"无效的过期时间格式: {expires_in}"
                )

    raise HTTPException(
        status_code=400,
        detail=f"无效的过期时间格式: {expires_in}，请使用如 1h, 24h, 7d",
    )


def find_file_by_id(file_id: str) -> Optional[str]:
    """根据文件ID查找实际文件路径"""
    for filename in os.listdir(UPLOAD_DIR):
        if filename.startswith(file_id):
            return os.path.join(UPLOAD_DIR, filename)
    return None


def delete_file_with_metadata(file_id: str):
    """删除文件和对应的元数据"""
    deleted = False

    file_path = find_file_by_id(file_id)
    if file_path and os.path.exists(file_path):
        os.remove(file_path)
        deleted = True

    metadata = load_metadata()
    if file_id in metadata:
        del metadata[file_id]
        save_metadata(metadata)

    return deleted


@app.get("/")
async def root():
    """根路径返回网页界面"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    static_dir = os.path.join(base_dir, "static")
    index_path = os.path.join(static_dir, "index.html")
    return FileResponse(index_path, media_type="text/html")


@app.get("/health")
async def health():
    """健康检查接口"""
    return {"status": "ok"}


@app.post("/upload")
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    expires_in: Optional[str] = Form(default=None),
    max_downloads: Optional[int] = Form(default=None),
):
    """
    上传文件接口

    Args:
        file: 上传的文件
        expires_in: 过期时间 (如 1h, 24h, 7d)
        max_downloads: 最大下载次数

    Returns:
        file_id: 文件唯一ID
        filename: 原始文件名
        ext: 文件扩展名
    """
    base_url = str(request.base_url).rstrip("/")

    # 替换 localhost/127.0.0.1 为本机IP
    if "localhost" in base_url or "127.0.0.1" in base_url:
        port = base_url.split(":")[-1] if ":" in base_url else "7888"
        base_url = f"http://{LOCAL_IP}:{port}"

    file_id = ensure_unique_file_id()
    file_ext = os.path.splitext(file.filename or "")[1]
    if not file_ext:
        file_ext = ".bin"

    saved_filename = file_id + file_ext
    file_path = os.path.join(UPLOAD_DIR, saved_filename)

    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        file_size = len(content)

        metadata = load_metadata()

        # 使用用户指定的参数，如果没有则使用全局默认值
        actual_expires_in = expires_in if expires_in else DEFAULT_EXPIRES_IN
        actual_max_downloads = (
            max_downloads if max_downloads is not None else DEFAULT_MAX_DOWNLOADS
        )

        expires_at = None
        if actual_expires_in:
            exp_time = parse_expires_in(actual_expires_in)
            if exp_time:
                expires_at = exp_time.isoformat()

        metadata[file_id] = {
            "filename": file.filename,
            "ext": file_ext,
            "size": file_size,
            "expires_at": expires_at,
            "max_downloads": actual_max_downloads,
            "download_count": 0,
            "created_at": datetime.datetime.now().isoformat(),
        }
        save_metadata(metadata)

        download_url = f"{base_url}/file/{file_id}"
        return {
            "file_id": file_id,
            "filename": file.filename,
            "ext": file_ext,
            "size": file_size,
            "expires_at": expires_at,
            "max_downloads": actual_max_downloads,
            "url": download_url,
        }

    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@app.get("/info/{file_id}")
async def get_file_info(file_id: str):
    """获取文件信息"""
    if not file_id:
        raise HTTPException(status_code=400, detail="无效的文件ID")

    metadata = load_metadata()

    if file_id not in metadata:
        raise HTTPException(status_code=404, detail="文件不存在")

    file_meta = metadata[file_id]

    if file_meta.get("expires_at"):
        expires_at_dt = datetime.datetime.fromisoformat(file_meta["expires_at"])
        if datetime.datetime.now() > expires_at_dt:
            delete_file_with_metadata(file_id)
            raise HTTPException(status_code=410, detail="文件已过期")

    return {
        "file_id": file_id,
        "filename": file_meta.get("filename"),
        "size": file_meta.get("size"),
        "ext": file_meta.get("ext"),
        "expires_at": file_meta.get("expires_at"),
        "max_downloads": file_meta.get("max_downloads"),
        "download_count": file_meta.get("download_count", 0),
        "created_at": file_meta.get("created_at"),
    }


@app.get("/file/{file_id}")
async def download_file(file_id: str):
    """
    下载文件接口

    支持过期时间和下载次数检查
    """
    if not file_id or len(file_id) < 1:
        raise HTTPException(status_code=400, detail="无效的文件ID")

    metadata = load_metadata()

    file_path = find_file_by_id(file_id)
    if not file_path:
        raise HTTPException(status_code=404, detail="文件不存在")

    if file_id not in metadata:
        filename = os.path.basename(file_path)
        return FileResponse(
            file_path,
            filename=filename,
            media_type="application/octet-stream",
        )

    file_meta = metadata[file_id]

    if file_meta.get("expires_at"):
        expires_at = datetime.datetime.fromisoformat(file_meta["expires_at"])
        if datetime.datetime.now() > expires_at:
            delete_file_with_metadata(file_id)
            raise HTTPException(status_code=410, detail="文件已过期")

    if file_meta.get("max_downloads") is not None:
        if file_meta["download_count"] >= file_meta["max_downloads"]:
            delete_file_with_metadata(file_id)
            raise HTTPException(status_code=410, detail="下载次数已用完")

    file_path = find_file_by_id(file_id)
    if not file_path:
        raise HTTPException(status_code=404, detail="文件不存在")

    metadata = load_metadata()
    metadata[file_id]["download_count"] = metadata[file_id].get("download_count", 0) + 1
    save_metadata(metadata)

    filename = file_meta.get("filename", os.path.basename(file_path))
    return FileResponse(
        file_path,
        filename=filename,
        media_type="application/octet-stream",
    )


@app.delete("/file/{file_id}")
async def delete_file(file_id: str):
    """删除文件"""
    if not file_id:
        raise HTTPException(status_code=400, detail="无效的文件ID")

    deleted = delete_file_with_metadata(file_id)

    if deleted:
        return {"status": "deleted", "file_id": file_id}

    raise HTTPException(status_code=404, detail="文件不存在")


if __name__ == "__main__":
    import uvicorn

    os.makedirs(UPLOAD_DIR, exist_ok=True)

    print("=" * 50)
    print("ttup 文件上传服务 v1.6.0")
    print("=" * 50)
    print(f"上传目录: {os.path.abspath(UPLOAD_DIR)}")
    print(f"监听地址: http://0.0.0.0:7888")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=7888)
