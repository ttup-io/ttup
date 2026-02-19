#!/usr/bin/env python3
"""
ttup - 终端文件上传工具
直接运行此脚本即可使用

使用方法:
    python ttup.py 文件名
    TTUP_SERVER=http://your-server:7888 python ttup.py file.pdf
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ttup.cli import main

if __name__ == "__main__":
    main()
