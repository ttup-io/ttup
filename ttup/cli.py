#!/usr/bin/env python3
"""
ttup 命令行客户端 (社区版)
用于上传文件到 ttup 服务端
"""

import os
import sys
import click
import requests


DEFAULT_SERVER = os.environ.get("TTUP_SERVER", "http://localhost:7888")


def get_help_text(lang="cn"):
    """获取帮助文本"""
    if lang == "en":
        return """
ttup - Terminal File Upload Tool (Community Edition)

USAGE:
    ttup [OPTIONS] FILENAME

OPTIONS:
    -s, --server TEXT        Server address (default: from TTUP_SERVER env)
    -e, --expires-in TEXT    Expiration time (e.g., 1h, 24h, 7d)
    -n, --max-downloads INT  Maximum download count
    -v, --verbose            Show detailed output
    -V, --version            Show version
    -h, --help [cn|en]       Show help (cn=Chinese, en=English)

EXAMPLES:
    ttup file.txt                        # Basic upload
    ttup -e 1h file.pdf                  # Expires in 1 hour
    ttup -n 3 document.doc               # Max 3 downloads
    ttup -e 24h -n 5 bigfile.zip         # 24h or 5 downloads

ENVIRONMENT:
    TTUP_SERVER              Default server address

API:
    POST /upload             Upload file
    GET  /file/{id}          Download file
    GET  /info/{id}          Get file info
    DELETE /file/{id}        Delete file

More info: https://codeberg.org/ttup/ttup
"""
    else:
        return """
ttup - 终端文件上传工具 (社区版)

用法:
    ttup [选项] 文件名

选项:
    -s, --server TEXT        服务端地址 (默认从 TTUP_SERVER 环境变量读取)
    -e, --expires-in TEXT    文件过期时间 (如 1h, 24h, 7d)
    -n, --max-downloads INT  最大下载次数
    -v, --verbose            显示详细输出
    -V, --version            显示版本号
    -h, --help [cn|en]       显示帮助 (cn=中文, en=英文)

示例:
    ttup file.txt                        # 基本上传
    ttup -e 1h file.pdf                  # 1小时后过期
    ttup -n 3 document.doc               # 只能下载3次
    ttup -e 24h -n 5 bigfile.zip         # 24小时或下载5次后失效

环境变量:
    TTUP_SERVER              默认服务端地址

API 接口:
    POST /upload             上传文件
    GET  /file/{id}          下载文件
    GET  /info/{id}          获取文件信息
    DELETE /file/{id}        删除文件

更多信息: https://codeberg.org/ttup/ttup
"""


@click.command(add_help_option=False)
@click.argument("filename", type=click.Path(exists=True), required=False)
@click.option(
    "-h",
    "--help",
    "help_lang",
    default=None,
    flag_value="cn",
    help="显示帮助信息 (cn/en)",
)
@click.option(
    "-s",
    "--server",
    "server_url",
    default=None,
    help="服务端地址 (默认从 TTUP_SERVER 环境变量读取)",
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
    help_lang: str,
    server_url: str,
    expires_in: str,
    max_downloads: int,
    verbose: bool,
    show_version: bool,
):
    """ttup - 终端文件上传工具 (社区版)"""

    # 显示帮助
    if help_lang is not None:
        lang = help_lang.lower() if help_lang else "cn"
        if lang not in ("cn", "en"):
            lang = "cn"
        click.echo(get_help_text(lang))
        sys.exit(0)

    if show_version:
        click.echo("ttup version 2.0.0 (社区版)")
        sys.exit(0)

    # 如果没有文件名，显示服务端地址信息
    if not filename:
        server = server_url or DEFAULT_SERVER
        click.echo(f"当前服务端地址: {server}")
        sys.exit(0)

    server = server_url or DEFAULT_SERVER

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
        if expires_in:
            click.echo(f"过期时间: {expires_in}")
        if max_downloads:
            click.echo(f"最大下载次数: {max_downloads}")
    else:
        click.echo(f"正在上传: {filename_only} ...", nl=False)

    try:
        with open(filename, "rb") as f:
            files = {"file": (filename_only, f)}
            data = {}
            if expires_in:
                data["expires_in"] = expires_in
            if max_downloads:
                data["max_downloads"] = max_downloads

            if data:
                response = requests.post(
                    f"{server}/upload", files=files, data=data, timeout=300
                )
            else:
                response = requests.post(f"{server}/upload", files=files, timeout=300)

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
            try:
                error_data = response.json()
                click.echo(
                    f"错误信息: {error_data.get('detail', response.text)}", err=True
                )
            except:
                click.echo(f"错误信息: {response.text}", err=True)
            sys.exit(1)

    except requests.exceptions.ConnectionError:
        click.echo(f"\n错误: 无法连接到服务器 {server}", err=True)
        click.echo("请确认:", err=True)
        click.echo("  1. 服务端已启动 (ttup-server)", err=True)
        click.echo("  2. 服务端地址正确", err=True)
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
