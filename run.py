#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Waifu-Getter 启动脚本

使用方法：
    Windows (GUI):
        python run.py
        python run.py --gui
    
    Linux (命令行):
        python run.py --tag "hatsune_miku" --source Danbooru --output ./output
        python run.py --config config.json
    
    查看帮助:
        python run.py --help
"""

import sys
import os

# 确保能找到 waifu_getter 包
script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)


def main():
    from waifu_getter.config import parse_cli_args, load_config, DEFAULT_CONFIG
    
    cli_config = parse_cli_args()
    
    # 默认行为：Windows 启动 GUI，Linux 显示帮助
    if not cli_config.get('_gui_mode') and not cli_config.get('character_tag') and not cli_config.get('_config_path'):
        if sys.platform == 'win32':
            cli_config['_gui_mode'] = True
        else:
            print("Waifu-Getter - 多站点二次元图像下载器")
            print("")
            print("使用方法:")
            print("  python run.py --gui                    # 启动 GUI")
            print("  python run.py --tag xxx --output ./out # 命令行下载")
            print("  python run.py --config config.json     # 使用配置文件")
            print("  python run.py --help                   # 查看帮助")
            return
    
    # 启动 GUI
    if cli_config.get('_gui_mode'):
        try:
            from waifu_getter.gui import WaifuGetterApp
            app = WaifuGetterApp()
            app.mainloop()
        except ImportError as e:
            print(f"错误: GUI 模块不可用 - {e}")
            print("请确保已安装 customtkinter: pip install customtkinter")
            print("或使用命令行模式: python run.py --help")
        return
    
    # 命令行模式
    from waifu_getter.core import run_crawl
    
    config = DEFAULT_CONFIG.copy()
    config.update(load_config())
    config.update({k: v for k, v in cli_config.items() if not k.startswith('_') and v is not None})
    
    if not config.get('character_tag'):
        print("错误: 请指定搜索标签 (--tag)")
        print("使用 --help 查看帮助")
        return
    
    if not config.get('base_output_dir'):
        config['base_output_dir'] = './output'
    
    print("=" * 50)
    print("Waifu-Getter - 命令行模式")
    print("=" * 50)
    
    run_crawl(config)


if __name__ == '__main__':
    main()
