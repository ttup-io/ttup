#!/usr/bin/env python3
"""
ttup 命令行客户端
用于上传文件到 ttup 服务端
"""

import os
import sys
import click
import requests


DEFAULT_SERVER = os.environ.get("TTUP_SERVER", "http://localhost:7888")
DEFAULT_API_KEY = os.environ.get("TTUP_API_KEY", None)


@click.command(add_help_option=False)
@click.argument("filename", type=click.Path(exists=True), required=False)
@click.option("-h", "--help", "show_help", is_flag=True, help="显示帮助信息")
@click.option(
    "-s",
    "--server",
    "server_url",
    default=None,
    help="服务端地址 (默认从 TTUP_SERVER 环境变量读取)",
)
@click.option(
    "-k",
    "--api-key",
    "api_key",
    default=None,
    help="API Key (默认从 TTUP_API_KEY 环境变量读取)",
)
@click.option(
    "-e",
    "--expires-in",
    "expires_in",
    default=None,
    help="文件过期时间，如 1h(1小时), 24h(24小时), 7d(7天), 1w(1周)",
)
@click.option(
    "-n",
    "--max-downloads",
    "max_downloads",
    default=None,
    type=int,
    help="最大下载次数，如 -n 3 表示只能下载3次",
)
@click.option("-v", "--verbose", is_flag=True, help="显示详细输出")
@click.option("-V", "--version", "show_version", is_flag=True, help="显示版本号")
def main(
    filename: str,
    server_url: str,
    api_key: str,
    expires_in: str,
    max_downloads: int,
    verbose: bool,
    show_help: bool,
    show_version: bool,
):
    """
    ttup - 终端文件上传工具

    上传文件到云端服务器，并返回可访问的下载链接。

    使用示例:

        ttup 文件名.txt

        ttup -e 1h file.pdf              # 1小时后过期

        ttup -n 3 document.doc           # 只能下载3次

        ttup -e 24h -n 5 bigfile.zip    # 24小时或下载5次后失效

        # 使用环境变量
        export TTUP_SERVER=http://your-server:7888
        export TTUP_API_KEY=your-api-key
        ttup file.pdf
    """

    if show_help:
        click.echo(main.get_help(click.Context(main)))
        sys.exit(0)

    if show_version:
        click.echo("ttup version 2.0.0")
        sys.exit(0)

    # 如果没有文件名，显示服务端地址和 API Key 信息
    if not filename:
        server = server_url or DEFAULT_SERVER
        key = api_key or DEFAULT_API_KEY
        click.echo(f"当前服务端地址: {server}")
        if key:
            click.echo(f"当前 API Key: {key}")
        sys.exit(0)

    server = server_url or DEFAULT_SERVER
    key = api_key or DEFAULT_API_KEY

    # 自动添加协议前缀
    if not server.startswith("http://") and not server.startswith("https://"):
        server = "https://" + server

    if not os.path.isfile(filename):
        click.echo(f"错误: 文件不存在: {filename}", err=True)
        sys.exit(1)

    filename_only = os.path.basename(filename)
    file_size = os.path.getsize(filename)

    if verbose:
        click.echo(f"服务端: {server}")
        click.echo(f"文件名: {filename_only}")
        click.echo(f"文件大小: {file_size} bytes")
        if key:
            click.echo(f"API Key: {key}")
        if expires_in:
            click.echo(f"过期时间: {expires_in}")
        if max_downloads:
            click.echo(f"最大下载次数: {max_downloads}")
    else:
        click.echo(f"正在上传: {filename_only} ...", nl=False)

    try:
        headers = {}
        if key:
            headers["X-API-Key"] = key

        with open(filename, "rb") as f:
            files = {"file": (filename_only, f)}
            data = {}
            if expires_in:
                data["expires_in"] = expires_in
            if max_downloads:
                data["max_downloads"] = max_downloads

            if data:
                response = requests.post(
                    f"{server}/upload",
                    files=files,
                    data=data,
                    headers=headers,
                    timeout=300,
                )
            else:
                response = requests.post(
                    f"{server}/upload", files=files, headers=headers, timeout=300
                )

        if response.status_code == 200:
            result = response.json()
            file_id = result["file_id"]

            if verbose:
                click.echo(f"\n服务器返回: {result}")

            download_url = f"{server}/file/{file_id}"

            click.echo("\n上传成功!")
            click.echo(f"下载链接: {click.style(download_url, fg='green', bold=True)}")

            if result.get("expires_at"):
                click.echo(f"过期时间: {result['expires_at']}")
            if result.get("max_downloads"):
                click.echo(f"最大下载次数: {result['max_downloads']}")

            if not verbose:
                click.echo("\n打开链接即可下载文件")

        else:
            click.echo(f"\n上传失败: HTTP {response.status_code}", err=True)
            click.echo(f"错误信息: {response.text}", err=True)
            sys.exit(1)

    except requests.exceptions.ConnectionError:
        click.echo(f"\n错误: 无法连接到服务器 {server}", err=True)
        click.echo("请确认:", err=True)
        click.echo("  1. 服务端已启动 (python ttup_server.py)", err=True)
        click.echo("  2. 服务端地址正确 (当前: {server})", err=True)
        click.echo("  3. 网络连接正常", err=True)
        sys.exit(1)

    except requests.exceptions.Timeout:
        click.echo(f"\n错误: 上传超时", err=True)
        click.echo("文件太大或网络较慢，请重试", err=True)
        sys.exit(1)

    except Exception as e:
        click.echo(f"\n错误: {str(e)}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
