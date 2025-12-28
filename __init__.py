"""
Waifu-Getter - 多站点二次元图像下载器
基于 waifuc 库的 GUI 应用

Copyright (C) 2024-2025

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published
by the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
"""

__version__ = "0.1.0"
__author__ = "Your Name"
__license__ = "AGPL-3.0"

from .config import (
    DEFAULT_CONFIG,
    parse_character_list,
    get_folder_name_for_tags,
    load_config,
    save_config,
)
from .core import run_crawl, run_batch_crawl
