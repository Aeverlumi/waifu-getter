"""
Waifu-Getter 配置管理模块

支持：
- JSON 配置文件读写
- 命令行参数解析（Linux 无 GUI 环境）
- 默认值管理
"""

import os
import sys
import json
import argparse
from typing import Dict, Any, Optional

# ==================== 默认配置 ====================
# 支持站点: Danbooru/Safebooru/Yande/TBIB/Xbooru (tag用下划线), WallHaven/Pixiv/Duitang (关键词)
# Danbooru 支持多 tag 搜索，用空格分隔，如 "ellen_joe solo"
DEFAULT_CONFIG = {
    # ===== 基本设置 =====
    'source_mode': 'download',          # download=从站点下载 | local_process=处理本地图 | tag_only=仅处理标签
    'data_source': 'Danbooru',          # 数据源站点，见上方支持列表
    'character_tag': '',                # 搜索标签/关键词，Danbooru系用下划线如 ellen_joe
    'character_list': '',               # 批量角色列表，支持多种格式（见 parse_character_list）
    'base_output_dir': './dataset',     # 输出根目录，默认当前目录下的 dataset 文件夹
    'max_images': 200,                  # 每个角色最大下载数量
    
    # ===== 图像处理 =====
    'min_size': 800,                    # 最小边长(px)，小于此尺寸的图片会被放大
    'mode_convert': True,               # 转RGB模式，透明背景填充白色
    'no_monochrome': True,              # 丢弃单色/灰度图（线稿等）
    'class_filter': True,               # 丢弃漫画/3D渲染图，只保留插画/番剧截图
    'filter_similar': True,             # 去重，丢弃相似图片（基于感知哈希）
    'enable_ccip': True,                # CCIP角色一致性过滤，丢弃角色不匹配的图
    'enable_person_split': False,       # 人物裁剪，多人图裁剪出单人
    'enable_mirror': False,             # 镜像翻转，每张图生成镜像副本（数据增强）
    'random_filename': True,            # 随机重命名，避免文件名冲突
    'save_format': '.jpg',              # 保存格式: .jpg/.png/.webp
    
    # ===== 标签处理（用于 LoRA 训练）=====
    'use_wd14_tagging': False,          # 启用WD14自动打标，生成.txt标签文件
    'tagging_model': 'wd14_v3_swinv2',  # 打标模型: wd14_v3_swinv2/wd14_v3_convnext/wd14_v3_vit
    'general_threshold': 0.35,          # 通用标签阈值(0-1)，越低标签越多
    'character_threshold': 0.85,        # 角色标签阈值(0-1)，越高越严格
    'remove_underline': True,           # 标签去下划线，black_hair → black hair
    'escape_tag': True,                 # 转义括号，konosuba) → konosuba\)
    'auto_add_tags': [],                # 自动添加的标签列表，如 [('1girl','start')]
    'delete_tags': '',                  # 要删除的标签，逗号分隔
    'delete_hair_eyes': False,          # 删除发色瞳色标签（训练时避免过拟合）
    'hair_eyes_ratio': 1,               # 删除比例，1=全删，2=删一半，3=删1/3
    
    # ===== API 配置 =====
    'danbooru_username': '',            # Danbooru 用户名（可选，提高限额）
    'danbooru_api_key': '',             # Danbooru API Key（可选）
    'hf_token': '',                     # HuggingFace Token（下载模型用）
    'pixiv_token': '',                  # Pixiv refresh_token（Pixiv源必需）
    
    # ===== 爬取设置 =====
    'crawl_delay': 0.0,                 # 每张图片处理前的额外延时(秒)，0 表示不延时（满速）
    'crawl_rate': 0.0,                  # 兼容 CLI --rate（张/秒），>0 时优先换算为 crawl_delay
    'rating_filter': 'all',             # 年龄分级: all/safe/safe+r15/r18
    'process_mode': 'image',            # 处理类型: image/video/archive/all
}


def parse_character_list(text: str) -> list:
    """
    解析批量角色列表，支持多种格式
    
    支持格式：
    1. 管道分隔（带数量）: "ellen_joe | 7495\\nbelle_(zenless_zone_zero) | 6118"
    2. 纯换行: "ellen_joe\\nbelle_(zenless_zone_zero)"
    3. 空格分隔（Danbooru多tag）: "ellen_joe solo" → 作为一个搜索目标
    4. 混合格式自动识别
    
    Returns:
        list: [{'tags': ['ellen_joe'], 'folder': 'ellen_joe'}, 
               {'tags': ['ellen_joe', 'solo'], 'folder': 'ellen_joe+solo'}, ...]
    """
    if not text or not text.strip():
        return []
    
    results = []
    lines = text.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if not line or line.startswith('#'):  # 跳过空行和注释
            continue
        
        # 格式1: "tag | 数量" - 去掉数量部分
        if '|' in line:
            line = line.split('|')[0].strip()
        
        if not line:
            continue
        
        # 检查是否有空格（多tag搜索，仅Danbooru支持）
        parts = line.split()
        if len(parts) > 1:
            # 多tag: "ellen_joe solo" → tags=['ellen_joe', 'solo'], folder='ellen_joe+solo'
            tags = [p.strip() for p in parts if p.strip()]
            folder = '+'.join(tags)  # 用+连接作为文件夹名
        else:
            # 单tag
            tags = [line]
            folder = line
        
        # 清理文件夹名中的非法字符
        import re
        folder = re.sub(r'[\\/:*?"<>|]', '', folder)
        
        results.append({
            'tags': tags,
            'folder': folder
        })
    
    return results


def get_folder_name_for_tags(tags: list) -> str:
    """
    根据标签列表生成文件夹名
    
    Args:
        tags: 标签列表，如 ['ellen_joe'] 或 ['ellen_joe', 'solo']
    
    Returns:
        文件夹名，多tag用+连接，如 'ellen_joe' 或 'ellen_joe+solo'
    """
    import re
    if len(tags) == 1:
        folder = tags[0]
    else:
        folder = '+'.join(tags)
    return re.sub(r'[\\/:*?"<>|]', '', folder)


def get_config_path() -> str:
    """获取配置文件路径"""
    # 优先使用环境变量指定的路径
    if 'WAIFU_GETTER_CONFIG' in os.environ:
        return os.environ['WAIFU_GETTER_CONFIG']

    # PyInstaller 打包后的环境：使用可执行文件所在目录
    if getattr(sys, 'frozen', False) and hasattr(sys, 'executable'):
        base_dir = os.path.dirname(sys.executable)
    else:
        # 源码/模块环境：使用包目录（即 waifu_getter 目录本身）
        base_dir = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base_dir, 'config.json')


def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """
    加载配置文件
    
    Args:
        config_path: 配置文件路径，None 则使用默认路径
    
    Returns:
        配置字典（合并默认值）
    """
    if config_path is None:
        config_path = get_config_path()
    
    config = DEFAULT_CONFIG.copy()
    
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
            config.update(user_config)
        except Exception as e:
            print(f"[警告] 加载配置文件失败: {e}，使用默认配置")
    
    return config


def save_config(config: Dict[str, Any], config_path: Optional[str] = None) -> bool:
    """
    保存配置到文件
    
    Args:
        config: 配置字典
        config_path: 配置文件路径，None 则使用默认路径
    
    Returns:
        是否保存成功
    """
    if config_path is None:
        config_path = get_config_path()
    
    try:
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"[错误] 保存配置文件失败: {e}")
        return False


def parse_cli_args() -> Dict[str, Any]:
    """
    解析命令行参数（用于 Linux 无 GUI 环境）
    
    Returns:
        从命令行参数构建的配置字典
    """
    parser = argparse.ArgumentParser(
        description='Waifu-Getter - 多站点二次元图像下载器',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 使用配置文件运行
  python -m waifu_getter --config config.json
  
  # 命令行指定参数
  python -m waifu_getter --tag "hatsune_miku" --source Danbooru --output ./output --max 50
  
  # 打开 GUI（Windows 默认）
  python -m waifu_getter --gui
'''
    )
    
    # 运行模式
    parser.add_argument('--gui', action='store_true', help='启动 GUI 界面（Windows 推荐）')
    parser.add_argument('--config', '-c', type=str, help='指定配置文件路径')
    
    # 基本参数
    parser.add_argument('--tag', '-t', type=str, help='搜索标签')
    parser.add_argument('--source', '-s', type=str, 
                        choices=['Danbooru', 'Safebooru', 'Yande', 'TBIB', 'Xbooru', 
                                 'WallHaven', 'Pixiv搜索', 'Pixiv用户', 'Duitang'],
                        help='数据源')
    parser.add_argument('--output', '-o', type=str, help='输出目录')
    parser.add_argument('--max', '-n', type=int, help='最大下载数量')
    
    # 图像处理
    parser.add_argument('--min-size', type=int, help='最小图像尺寸')
    parser.add_argument('--no-filter', action='store_true', help='禁用图像过滤')
    parser.add_argument('--no-dedup', action='store_true', help='禁用去重')
    
    # 标签处理
    parser.add_argument('--tagging', action='store_true', help='启用 WD14 打标')
    parser.add_argument('--tagging-model', type=str, help='打标模型')
    
    # 爬取设置
    parser.add_argument('--rate', type=float, help='爬取速率（张/秒）')
    
    # API
    parser.add_argument('--pixiv-token', type=str, help='Pixiv refresh_token')
    
    args = parser.parse_args()
    
    # 构建配置
    cli_config = {}
    
    if args.config:
        cli_config = load_config(args.config)
    
    # 命令行参数覆盖配置文件
    if args.tag:
        cli_config['character_tag'] = args.tag
    if args.source:
        cli_config['data_source'] = args.source
    if args.output:
        cli_config['base_output_dir'] = args.output
    if args.max:
        cli_config['max_images'] = args.max
    if args.min_size:
        cli_config['min_size'] = args.min_size
    if args.no_filter:
        cli_config['no_monochrome'] = False
        cli_config['class_filter'] = False
    if args.no_dedup:
        cli_config['filter_similar'] = False
    if args.tagging:
        cli_config['use_wd14_tagging'] = True
    if args.tagging_model:
        cli_config['tagging_model'] = args.tagging_model
    if args.rate:
        cli_config['crawl_rate'] = args.rate
    if args.pixiv_token:
        cli_config['pixiv_token'] = args.pixiv_token
    
    # 特殊标记
    cli_config['_gui_mode'] = args.gui
    cli_config['_config_path'] = args.config
    
    return cli_config


def create_sample_config(output_path: str = 'config.sample.json') -> None:
    """
    创建示例配置文件
    
    Args:
        output_path: 输出路径
    """
    sample = DEFAULT_CONFIG.copy()
    sample['character_tag'] = 'hatsune_miku'
    sample['base_output_dir'] = './output'
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(sample, f, ensure_ascii=False, indent=2)
    
    print(f"[完成] 示例配置文件已创建: {output_path}")


if __name__ == '__main__':
    # 测试：创建示例配置
    create_sample_config()
