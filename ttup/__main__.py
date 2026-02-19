#!/usr/bin/env python3
"""
ttup 服务端启动入口
使用方法:
    ttup-server
    ttup-server -p 9000
    ttup-server --host 127.0.0.1 -d /path/to/uploads
"""

import click
import os
import uvicorn
from ttup.ttup_server import app


@click.command(add_help_option=False)
@click.option("-p", "--port", default=7888, help="服务端口 (默认: 7888)")
@click.option("-H", "--host", default="0.0.0.0", help="绑定地址 (默认: 0.0.0.0)")
@click.option(
    "-d",
    "--dir",
    "upload_dir",
    default=os.path.expanduser("~/.ttup/uploads"),
    help="上传目录 (默认: ~/.ttup/uploads)",
)
@click.option("-v", "-V", "--version", "version", is_flag=True, help="显示版本号")
@click.option("-h", "--help", "show_help", is_flag=True, help="显示帮助信息")
def main(
    port: int,
    host: str,
    upload_dir: str,
    version: bool,
    show_help: bool,
):
    """ttup 文件上传服务 - 简单易用的文件传输工具"""

    if show_help:
        click.echo(main.get_help(click.Context(main)))
        return

    if version:
        click.echo("ttup-server version 1.8.0")
        return

    os.environ["TTUP_UPLOAD_DIR"] = upload_dir

    os.makedirs(upload_dir, exist_ok=True)

    print("=" * 50)
    print("ttup 文件上传服务 v1.8.0")
    print("=" * 50)
    print(f"上传目录: {os.path.abspath(upload_dir)}")
    print(f"监听地址: http://{host}:{port}")
    print("=" * 50)
    print("访问 http://localhost:7888 使用网页版")
    print("=" * 50)

    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
