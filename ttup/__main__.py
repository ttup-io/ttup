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


def get_server_help_text(lang="cn"):
    """获取服务端帮助文本"""
    if lang == "en":
        return """
ttup-server - File Upload Server (Community Edition)

USAGE:
    ttup-server [OPTIONS]

OPTIONS:
    -p, --port INTEGER       Server port (default: 7888)
    -H, --host TEXT          Bind address (default: 0.0.0.0)
    -d, --dir TEXT           Upload directory (default: ~/.ttup/uploads)
    -V, --version            Show version
    -h, --help [cn|en]       Show help (cn=Chinese, en=English)

EXAMPLES:
    ttup-server                          # Default: port 7888
    ttup-server -p 9000                  # Use port 9000
    ttup-server -d /path/to/uploads      # Custom upload directory
    ttup-server -p 9000 -H 127.0.0.1     # Custom port and host

ENVIRONMENT:
    TTUP_UPLOAD_DIR         Upload directory (can be set via -d)

More info: https://codeberg.org/ttup/ttup
"""
    else:
        return """
ttup-server - 文件上传服务 (社区版)

用法:
    ttup-server [选项]

选项:
    -p, --port INTEGER       服务端口 (默认: 7888)
    -H, --host TEXT          绑定地址 (默认: 0.0.0.0)
    -d, --dir TEXT           上传目录 (默认: ~/.ttup/uploads)
    -V, --version            显示版本号
    -h, --help [cn|en]       显示帮助 (cn=中文, en=英文)

示例:
    ttup-server                          # 默认端口 7888
    ttup-server -p 9000                  # 使用端口 9000
    ttup-server -d /path/to/uploads      # 自定义上传目录
    ttup-server -p 9000 -H 127.0.0.1     # 自定义端口和地址

环境变量:
    TTUP_UPLOAD_DIR         上传目录 (可通过 -d 设置)

更多信息: https://codeberg.org/ttup/ttup
"""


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
@click.option(
    "-h",
    "--help",
    "help_lang",
    default=None,
    flag_value="cn",
    help="显示帮助信息 (cn/en)",
)
def main(
    port: int,
    host: str,
    upload_dir: str,
    version: bool,
    help_lang: str,
):
    """ttup 文件上传服务 - 简单易用的文件传输工具"""

    # 显示帮助
    if help_lang is not None:
        lang = help_lang.lower() if help_lang else "cn"
        if lang not in ("cn", "en"):
            lang = "cn"
        click.echo(get_server_help_text(lang))
        return

    if version:
        click.echo("ttup-server version 2.0.0 (社区版)")
        return

    os.environ["TTUP_UPLOAD_DIR"] = upload_dir

    os.makedirs(upload_dir, exist_ok=True)

    print("=" * 50)
    print("ttup 文件上传服务 v2.0.0 (社区版)")
    print("=" * 50)
    print(f"上传目录: {os.path.abspath(upload_dir)}")
    print(f"监听地址: http://{host}:{port}")
    print("=" * 50)
    print("访问 http://localhost:7888 使用网页版")
    print("=" * 50)

    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
