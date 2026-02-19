#!/usr/bin/env python3
"""
ttup - 终端文件上传工具
"""

import os
from setuptools import setup, find_packages

setup(
    name="ttup",
    version="2.0.0",
    description="终端文件上传工具 - 支持网页版和命令行上传",
    long_description=open("README.md", "r", encoding="utf-8").read()
    if os.path.exists("README.md")
    else "",
    long_description_content_type="text/markdown",
    author="ttup",
    author_email="ttupio@bf00.com",
    url="https://codeberg.org/ttup/ttup",
    packages=find_packages(exclude=["docs", "tests"]),
    include_package_data=True,
    package_data={
        "ttup": ["static/index.html", "static/*"],
    },
    install_requires=[
        "click>=8.0.0",
        "requests>=2.28.0",
        "fastapi>=0.100.0",
        "uvicorn[standard]>=0.23.0",
        "python-multipart>=0.0.6",
    ],
    entry_points={
        "console_scripts": [
            "ttup=ttup.cli:main",
            "ttup-server=ttup.__main__:main",
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
    ],
)
