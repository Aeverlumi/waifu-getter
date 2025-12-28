"""
Waifu-Getter 模块入口

支持两种运行方式：
1. python -m waifu_getter --gui      # 启动 GUI（Windows 推荐）
2. python -m waifu_getter --tag xxx  # 命令行模式（Linux 推荐）
"""

from .core import main

if __name__ == '__main__':
    main()
