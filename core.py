"""
Waifu-Getter 核心逻辑模块

包含：
- 工具函数
- run_crawl 爬取/处理主函数

Copyright (C) 2024-2025
License: AGPL-3.0
"""

import os
import sys
import re
import random
from typing import Dict, Any, Optional, Callable, List


# ==================== 工具函数 ====================

def sanitize_filename(name: str) -> str:
    """清理文件名中的非法字符"""
    illegal_chars = r'[\\/:*?"<>|]'
    return re.sub(illegal_chars, '', name)


def get_output_dir(character_tag: str, base_dir: str) -> str:
    """根据角色标签生成输出目录"""
    folder_name = sanitize_filename(character_tag)
    return os.path.join(base_dir, folder_name)


def load_hair_eyes_tags() -> set:
    """加载发色/瞳色标签列表"""
    hair_colors = [
        'black hair', 'blonde hair', 'brown hair', 'white hair', 'grey hair', 'gray hair',
        'red hair', 'pink hair', 'purple hair', 'blue hair', 'green hair', 'orange hair',
        'silver hair', 'light brown hair', 'dark brown hair', 'platinum blonde hair',
        'multicolored hair', 'two-tone hair', 'gradient hair', 'streaked hair',
        'aqua hair', 'cyan hair', 'lavender hair', 'magenta hair', 'teal hair',
    ]
    eye_colors = [
        'black eyes', 'blue eyes', 'brown eyes', 'green eyes', 'grey eyes', 'gray eyes',
        'red eyes', 'pink eyes', 'purple eyes', 'yellow eyes', 'orange eyes',
        'aqua eyes', 'heterochromia', 'multicolored eyes', 'white eyes',
        'amber eyes', 'golden eyes', 'silver eyes', 'violet eyes',
    ]
    
    tags = set()
    for tag in hair_colors + eye_colors:
        tags.add(tag.lower())
        tags.add(tag.replace(' ', '_').lower())
    
    # 尝试从包内的 delete_tags_born 目录加载更多标签
    script_dir = os.path.dirname(os.path.abspath(__file__))
    delete_tags_folder = os.path.join(script_dir, 'delete_tags_born')
    
    if os.path.isdir(delete_tags_folder):
        for filename in os.listdir(delete_tags_folder):
            if filename.lower().endswith('.txt'):
                filepath = os.path.join(delete_tags_folder, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        for line in f:
                            tag = line.strip().lower()
                            if tag:
                                tags.add(tag)
                except:
                    pass
    
    return tags


def get_txt_files(directory: str, use_recursive: bool) -> List[str]:
    """获取 txt 文件列表（支持递归）"""
    txt_files = []
    if use_recursive:
        for root, dirs, files in os.walk(directory):
            for f in files:
                if f.lower().endswith('.txt'):
                    txt_files.append(os.path.join(root, f))
    else:
        txt_files = [os.path.join(directory, f) for f in os.listdir(directory)
                     if f.lower().endswith('.txt')]
    return txt_files


# ==================== 爬取核心逻辑 ====================

def run_crawl(config: Dict[str, Any], 
              log_callback: Optional[Callable[[str], None]] = None, 
              stop_check: Optional[Callable[[], bool]] = None) -> Optional[str]:
    """
    执行爬取任务
    
    Args:
        config: 配置字典
        log_callback: 日志回调函数
        stop_check: 停止检查回调函数，返回 True 表示需要停止
    
    Returns:
        输出目录路径，失败返回 None
    """
    def log(msg: str):
        if log_callback:
            log_callback(msg)
        else:
            print(msg)
    
    def should_stop() -> bool:
        return stop_check and stop_check()
    
    # 在 GUI 模式下，使用自定义 tqdm 回调来捕获进度
    if log_callback:
        import io
        
        class TqdmToLog(io.StringIO):
            """将 tqdm 输出重定向到日志"""
            def __init__(self, log_func, stop_check_func):
                super().__init__()
                self.log_func = log_func
                self.stop_check_func = stop_check_func
                self.last_count = -1
            
            def write(self, s):
                if s.strip() and 'FirstNSelectAction' in s:
                    match = re.search(r'(\d+)/(\d+)', s)
                    if match:
                        current, total = int(match.group(1)), int(match.group(2))
                        if current != self.last_count and (current % 10 == 0 or current == total or current <= 5):
                            self.log_func(f"    📥 下载进度: {current}/{total} 张")
                            self.last_count = current
                return len(s)
            
            def flush(self):
                pass
        
        tqdm_output = TqdmToLog(log, should_stop)
        
        import tqdm as tqdm_module
        if not hasattr(tqdm_module.tqdm, '_original_init'):
            tqdm_module.tqdm._original_init = tqdm_module.tqdm.__init__
        
        def patched_init(self, *args, **kwargs):
            kwargs['file'] = tqdm_output
            kwargs['ncols'] = 80
            tqdm_module.tqdm._original_init(self, *args, **kwargs)
        tqdm_module.tqdm.__init__ = patched_init
    
    # 解析配置
    source_mode = config.get('source_mode', 'download')
    local_input_dir = config.get('local_input_dir', '')
    local_output_dir = config.get('local_output_dir', '')
    tag_only_dir = config.get('tag_only_dir', '')
    character_tag = config.get('character_tag', '')
    base_output_dir = config.get('base_output_dir', '')
    process_mode = config.get('process_mode', 'image')
    enable_person_split = config.get('enable_person_split', False)
    use_wd14_tagging = config.get('use_wd14_tagging', False)
    remove_underline = config.get('remove_underline', True)
    auto_clean_meta = config.get('auto_clean_meta', True)
    auto_add_tags = config.get('auto_add_tags', [])
    max_images = config.get('max_images', 100)
    min_size = config.get('min_size', 800)
    danbooru_username = config.get('danbooru_username', '')
    danbooru_api_key = config.get('danbooru_api_key', '')
    hf_token = config.get('hf_token', '')
    enable_ccip = config.get('enable_ccip', True)
    no_monochrome = config.get('no_monochrome', True)
    class_filter = config.get('class_filter', True)
    filter_similar = config.get('filter_similar', True)
    rating_filter = config.get('rating_filter', 'all')
    enable_mirror = config.get('enable_mirror', False)
    random_filename = config.get('random_filename', True)
    save_format = config.get('save_format', '.jpg')
    mode_convert = config.get('mode_convert', True)
    filter_similar_after_split = config.get('filter_similar_after_split', False)
    delete_tags_str = config.get('delete_tags', '')
    delete_hair_eyes = config.get('delete_hair_eyes', False)
    hair_eyes_ratio = config.get('hair_eyes_ratio', 1)
    local_limit_enabled = config.get('local_limit_enabled', False)
    local_max_images = config.get('local_max_images', 100)
    tagging_model = config.get('tagging_model', 'wd14_v3_swinv2')
    general_threshold = config.get('general_threshold', 0.35)
    character_threshold = config.get('character_threshold', 0.85)
    enable_tagging = config.get('enable_tagging', True)
    escape_tag = config.get('escape_tag', True)
    recursive = config.get('recursive', False)
    add_folder_name = config.get('add_folder_name', False)
    conflict_action = config.get('conflict_action', 'ignore')

    # 延时设置：优先使用 crawl_delay（秒），兼容旧的 crawl_rate（张/秒）
    crawl_delay = float(config.get('crawl_delay', 0.0) or 0.0)
    crawl_rate = float(config.get('crawl_rate', 0.0) or 0.0)
    if crawl_delay <= 0 and crawl_rate > 0:
        crawl_delay = 1.0 / crawl_rate
    
    # 自定义文件夹名（批量模式使用）
    custom_folder = config.get('_custom_folder', '')
    
    # 根据模式确定输入/输出目录
    if source_mode == 'download':
        if custom_folder:
            # 批量模式：使用自定义文件夹名
            output_dir = os.path.join(base_output_dir, custom_folder)
        else:
            output_dir = get_output_dir(character_tag, base_output_dir)
        log(f"{'='*50}")
        log(f"模式: 从网站下载")
        log(f"角色标签: {character_tag}")
        log(f"输出目录: {output_dir}")
        log(f"{'='*50}")
    elif source_mode == 'local_process':
        input_dir = local_input_dir
        output_dir = local_output_dir
        log(f"{'='*50}")
        log(f"模式: 处理本地图片")
        log(f"输入文件夹: {input_dir}")
        log(f"输出文件夹: {output_dir}")
        log(f"{'='*50}")
    else:  # tag_only
        output_dir = tag_only_dir
        log(f"{'='*50}")
        log(f"模式: 仅标签处理")
        log(f"目标文件夹: {output_dir}")
        log(f"{'='*50}")
    
    # ==================== 仅标签处理模式 ====================
    if source_mode == 'tag_only':
        log("\n[仅标签处理] 跳过图像处理...")
        if not os.path.exists(output_dir):
            log(f"错误: 目录不存在 - {output_dir}")
            return None
        
        if enable_tagging:
            log(f"\n[WD14 打标] 开始对无标签图片打标...")
            log(f"  - 模型: {tagging_model}")
            log(f"  - 通用阈值: {general_threshold}, 角色阈值: {character_threshold}")
            
            try:
                from imgutils.tagging import get_wd14_tags
                
                image_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif'}
                image_files = []
                
                if recursive:
                    for root, dirs, files in os.walk(output_dir):
                        for f in files:
                            if os.path.splitext(f)[1].lower() in image_extensions:
                                image_files.append(os.path.join(root, f))
                else:
                    image_files = [os.path.join(output_dir, f) for f in os.listdir(output_dir)
                                   if os.path.splitext(f)[1].lower() in image_extensions]
                
                tagged_count = 0
                skipped_count = 0
                total_files = len(image_files)
                log(f"  - 发现 {total_files} 个图片文件")
                
                model_map = {
                    'wd14_v3_swinv2': 'SwinV2_v3',
                    'wd14_v3_convnext': 'ConvNext_v3',
                    'wd14_v3_vit': 'ViT_v3',
                }
                actual_model = model_map.get(tagging_model, tagging_model)
                
                for idx, img_path in enumerate(image_files, 1):
                    if should_stop():
                        log("  ⏹️ 用户停止任务")
                        return None
                    
                    txt_path = os.path.splitext(img_path)[0] + '.txt'
                    has_existing_tags = os.path.exists(txt_path) and os.path.getsize(txt_path) > 0
                    
                    if has_existing_tags and conflict_action == 'ignore':
                        skipped_count += 1
                        continue
                    
                    try:
                        if idx % 10 == 0 or idx == total_files:
                            log(f"    打标进度: {idx}/{total_files}")
                        
                        rating, features, chars = get_wd14_tags(
                            img_path, model_name=actual_model,
                            general_threshold=general_threshold,
                            character_threshold=character_threshold
                        )
                        
                        new_tags = list(features.keys())
                        if chars:
                            new_tags = list(chars.keys()) + new_tags
                        
                        if escape_tag:
                            new_tags = [_escape_tag(t) for t in new_tags]
                        
                        if has_existing_tags:
                            with open(txt_path, 'r', encoding='utf-8') as f:
                                existing_tags = [t.strip() for t in f.read().split(',') if t.strip()]
                            if conflict_action == 'overwrite':
                                final_tags = new_tags
                            elif conflict_action == 'prepend':
                                final_tags = new_tags + existing_tags
                            elif conflict_action == 'append':
                                final_tags = existing_tags + new_tags
                            else:
                                final_tags = existing_tags
                        else:
                            final_tags = new_tags
                        
                        with open(txt_path, 'w', encoding='utf-8') as f:
                            f.write(', '.join(final_tags))
                        tagged_count += 1
                    except Exception as e:
                        log(f"    警告: 打标失败 {os.path.basename(img_path)}: {e}")
                
                log(f"  - 已打标: {tagged_count}, 跳过: {skipped_count}")
            except ImportError:
                log("  警告: imgutils 模块不可用")
    
    # ==================== 本地图片处理模式 ====================
    elif source_mode == 'local_process':
        log("\n[图像处理] 开始处理本地图片...")
        
        from waifuc.action import (
            NoMonochromeAction, FilterSimilarAction, TaggingAction, 
            PersonSplitAction, FaceCountAction, FirstNSelectAction,
            CCIPAction, ModeConvertAction, ClassFilterAction, 
            RandomFilenameAction, AlignMinSizeAction, TagRemoveUnderlineAction,
            RatingFilterAction, MirrorAction
        )
        from waifuc.action.base import FilterAction, ActionStop
        from waifuc.export import TextualInversionExporter
        from waifuc.source import LocalSource
        
        class StopCheckAction(FilterAction):
            def __init__(self, stop_check_func):
                self.stop_check_func = stop_check_func
            def check(self, item):
                if self.stop_check_func and self.stop_check_func():
                    raise ActionStop("用户停止任务")
                return True
        
        if hf_token:
            os.environ['HF_TOKEN'] = hf_token
        
        os.makedirs(output_dir, exist_ok=True)
        
        log(f"  读取本地图片: {input_dir}")
        s = LocalSource(input_dir)
        
        log("  构建处理流水线...")
        actions = [StopCheckAction(should_stop)]
        
        if mode_convert:
            log("  - 转RGB模式（透明背景填白）")
            actions.append(ModeConvertAction('RGB', 'white'))
        if no_monochrome:
            log("  - 丢弃单色/灰度图")
            actions.append(NoMonochromeAction())
        if class_filter:
            log("  - 丢弃漫画/3D图")
            actions.append(ClassFilterAction(['illustration', 'bangumi']))
        if filter_similar:
            log("  - 去重")
            actions.append(FilterSimilarAction('all'))
        if enable_person_split:
            log("  - 启用人像裁剪")
            actions.extend([FaceCountAction(1), PersonSplitAction(), FaceCountAction(1)])
            if filter_similar_after_split:
                actions.append(FilterSimilarAction('all'))
        if enable_ccip:
            log("  - CCIP 角色过滤")
            actions.append(CCIPAction())
        
        actions.append(AlignMinSizeAction(min_size))
        
        log(f"  - 使用 {tagging_model} 打标")
        actions.append(TaggingAction(method=tagging_model, force=True,
                                     general_threshold=general_threshold,
                                     character_threshold=character_threshold))
        if remove_underline:
            actions.append(TagRemoveUnderlineAction())
        if enable_mirror:
            log("  - 镜像翻转")
            actions.append(MirrorAction())
        if local_limit_enabled:
            log(f"  - 限制处理数量: {local_max_images} 张")
            actions.append(FirstNSelectAction(local_max_images))
        if random_filename:
            log(f"  - 随机重命名，格式: {save_format}")
            actions.append(RandomFilenameAction(ext=save_format))
        
        log("  开始处理...")
        s.attach(*actions).export(TextualInversionExporter(output_dir))
        
        image_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp'}
        processed_count = len([f for f in os.listdir(output_dir) 
                              if os.path.splitext(f)[1].lower() in image_extensions])
        log(f"  ✓ 实际处理: {processed_count} 张图片")
        log("[图像处理] 完成 ✓")
    
    # ==================== 下载模式 ====================
    else:
        log("\n[阶段1] 开始下载与图像处理...")
        
        from waifuc.action import (
            NoMonochromeAction, FilterSimilarAction, TaggingAction, 
            PersonSplitAction, FaceCountAction, FirstNSelectAction,
            CCIPAction, ModeConvertAction, ClassFilterAction, 
            RandomFilenameAction, AlignMinSizeAction, TagRemoveUnderlineAction,
            RatingFilterAction, MirrorAction
        )
        from waifuc.action.base import FilterAction, ActionStop
        from waifuc.export import TextualInversionExporter
        from waifuc.source import (
            DanbooruSource, SafebooruSource, YandeSource,
            PixivSearchSource, PixivUserSource, DuitangSource,
            WallHavenSource, TBIBSource, XbooruSource
        )
        
        class StopCheckAction(FilterAction):
            def __init__(self, stop_check_func):
                self.stop_check_func = stop_check_func
            def check(self, item):
                if self.stop_check_func and self.stop_check_func():
                    raise ActionStop("用户停止任务")
                return True

        import time
        class RateLimitAction(FilterAction):
            def __init__(self, delay_seconds):
                self.delay = delay_seconds
            def check(self, item):
                if self.delay > 0:
                    time.sleep(self.delay)
                return True

        class ProgressTextualInversionExporter(TextualInversionExporter):
            def __init__(self, output_dir, log_func, start_time, max_images=None,
                         clear: bool = False, use_spaces: bool = False, use_escape: bool = True,
                         include_score: bool = False, score_descend: bool = True,
                         skip_when_image_exist: bool = False, ignore_error_when_export: bool = False,
                         save_params=None):
                super().__init__(
                    output_dir,
                    clear=clear,
                    use_spaces=use_spaces,
                    use_escape=use_escape,
                    include_score=include_score,
                    score_descend=score_descend,
                    skip_when_image_exist=skip_when_image_exist,
                    ignore_error_when_export=ignore_error_when_export,
                    save_params=save_params,
                )
                self._log = log_func
                self._start_time = start_time
                self._max_images = max_images
                self._count = 0
                self._last_log_time = start_time

            def export_item(self, item):
                super().export_item(item)
                self._count += 1
                now = time.time()
                elapsed = now - self._start_time

                if self._count == 1 or self._count % 10 == 0 or now - self._last_log_time >= 10:
                    rate = self._count / elapsed if elapsed > 0 else 0.0

                    def _fmt_time(sec: float) -> str:
                        sec = int(sec)
                        m, s = divmod(sec, 60)
                        h, m = divmod(m, 60)
                        if h > 0:
                            return f"{h:02d}:{m:02d}:{s:02d}"
                        return f"{m:02d}:{s:02d}"

                    elapsed_str = _fmt_time(elapsed)
                    sec_per_it = 1.0 / rate if rate > 0 else 0.0

                    if self._max_images and rate > 0:
                        remaining = max(self._max_images - self._count, 0)
                        eta = remaining * sec_per_it
                        eta_str = _fmt_time(eta)
                        percent = int(self._count * 100 / self._max_images)
                        self._log(
                            f"  FirstNSelectAction({self._max_images}): {percent:3d}% | "
                            f"{self._count}/{self._max_images} [{elapsed_str}<{eta_str}, {sec_per_it:.2f}s/it]"
                        )
                    else:
                        self._log(
                            f"  Progress: {self._count}it [{elapsed_str}, {sec_per_it:.2f}s/it]"
                        )
                    self._last_log_time = now
        
        if hf_token:
            os.environ['HF_TOKEN'] = hf_token
        
        if process_mode == "image":
            os.environ['WAIFUC_SKIP_VIDEO'] = '1'
        
        data_source = config.get('data_source', 'Danbooru')
        pixiv_token = config.get('pixiv_token', '')
        
        log(f"  正在连接 {data_source}...")
        
        # 解析 tag（支持空格分隔的多 tag，仅 Danbooru 系有效）
        # 如 "ellen_joe solo" → ['ellen_joe', 'solo']
        tags = character_tag.split() if ' ' in character_tag else [character_tag]
        
        # 创建数据源
        if data_source == "Danbooru":
            source_kwargs = {}
            if danbooru_username and danbooru_api_key:
                source_kwargs['username'] = danbooru_username
                source_kwargs['api_key'] = danbooru_api_key
            s = DanbooruSource(tags, **source_kwargs)
        elif data_source == "Safebooru":
            s = SafebooruSource(tags)
        elif data_source == "Yande":
            s = YandeSource(tags)
        elif data_source == "TBIB":
            s = TBIBSource(tags)
        elif data_source == "Xbooru":
            s = XbooruSource(tags)
        elif data_source == "WallHaven":
            s = WallHavenSource(character_tag)
        elif data_source == "Pixiv搜索":
            if pixiv_token:
                os.environ['PIXIV_REFRESH_TOKEN'] = pixiv_token
            s = PixivSearchSource(character_tag)
        elif data_source == "Pixiv用户":
            if pixiv_token:
                os.environ['PIXIV_REFRESH_TOKEN'] = pixiv_token
            s = PixivUserSource(character_tag)
        elif data_source == "Duitang":
            s = DuitangSource(character_tag)
        else:
            s = DanbooruSource([character_tag])
        
        log("  构建处理流水线...")
        actions = [StopCheckAction(should_stop)]
        
        if crawl_delay > 0:
            actions.append(RateLimitAction(crawl_delay))
        if mode_convert:
            log("  - 转RGB模式（透明背景填白）")
            actions.append(ModeConvertAction('RGB', 'white'))
        if no_monochrome:
            log("  - 丢弃单色/灰度图")
            actions.append(NoMonochromeAction())
        if class_filter:
            log("  - 丢弃漫画/3D图")
            actions.append(ClassFilterAction(['illustration', 'bangumi']))
        if filter_similar:
            log("  - 去重")
            actions.append(FilterSimilarAction('all'))
        if enable_person_split:
            log("  - 启用人像裁剪")
            actions.extend([FaceCountAction(1), PersonSplitAction(), FaceCountAction(1)])
            if filter_similar_after_split:
                actions.append(FilterSimilarAction('all'))
        if enable_ccip:
            log("  - CCIP 角色过滤")
            actions.append(CCIPAction())
        
        actions.append(AlignMinSizeAction(min_size))
        
        if use_wd14_tagging:
            log(f"  - 使用 {tagging_model} 打标")
            actions.append(TaggingAction(method=tagging_model, force=True,
                                         general_threshold=general_threshold,
                                         character_threshold=character_threshold))
        if remove_underline:
            actions.append(TagRemoveUnderlineAction())
        if enable_mirror:
            log("  - 镜像翻转")
            actions.append(MirrorAction())
        
        actions.append(FirstNSelectAction(max_images))
        
        if random_filename:
            log(f"  - 随机重命名，格式: {save_format}")
            actions.append(RandomFilenameAction(ext=save_format))
        
        log(f"  开始爬取（最多 {max_images} 张）...")
        if crawl_delay > 0:
            log(f"  - 每张图片前额外延时: {crawl_delay:.2f} 秒")
        log("  （爬取过程中请耐心等待，完成后会显示结果）")
        
        import time
        start_time = time.time()
        
        try:
            exporter = ProgressTextualInversionExporter(output_dir, log, start_time, max_images)
            s.attach(*actions).export(exporter)
        except Exception as e:
            if "用户停止任务" in str(e) or should_stop():
                log("  ⏹️ 用户停止任务")
                return None
            raise
        
        elapsed_time = time.time() - start_time
        image_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp'}
        downloaded_count = len([f for f in os.listdir(output_dir) 
                               if os.path.splitext(f)[1].lower() in image_extensions])
        
        # 计算实际速率
        actual_rate = downloaded_count / elapsed_time if elapsed_time > 0 else 0
        minutes = int(elapsed_time // 60)
        seconds = int(elapsed_time % 60)
        
        log(f"  ✓ 实际下载: {downloaded_count} 张图片")
        log(f"  ✓ 耗时: {minutes}分{seconds}秒，实际速率: {actual_rate:.2f} 张/秒")
        log("[阶段1] 下载与图像处理完成 ✓")
    
    # ==================== 标签后处理 ====================
    need_tag_process = auto_clean_meta or auto_add_tags or delete_tags_str or delete_hair_eyes
    
    if need_tag_process:
        log("\n[标签处理] 开始...")
        _process_tags(output_dir, config, log, should_stop)
        log("[标签处理] 完成 ✓")
    
    log(f"\n{'='*50}")
    log(f"全部完成！输出目录: {output_dir}")
    log(f"{'='*50}")
    return output_dir


def _escape_tag(tag: str) -> str:
    """转义标签中的括号"""
    result = ''
    i = 0
    while i < len(tag):
        if tag[i] == '\\' and i + 1 < len(tag) and tag[i+1] in '()':
            result += tag[i:i+2]
            i += 2
        elif tag[i] in '()':
            result += '\\' + tag[i]
            i += 1
        else:
            result += tag[i]
            i += 1
    return result


def _process_tags(output_dir: str, config: Dict[str, Any], 
                  log: Callable[[str], None], should_stop: Callable[[], bool]):
    """标签后处理"""
    auto_clean_meta = config.get('auto_clean_meta', True)
    auto_add_tags = config.get('auto_add_tags', [])
    delete_tags_str = config.get('delete_tags', '')
    delete_hair_eyes = config.get('delete_hair_eyes', False)
    hair_eyes_ratio = config.get('hair_eyes_ratio', 1)
    recursive = config.get('recursive', False)
    add_folder_name = config.get('add_folder_name', False)
    remove_underline = config.get('remove_underline', True)
    escape_tag = config.get('escape_tag', True)
    
    try:
        # 使用包内的 clean_meta_tags 模块，支持独立的 waifu_getter 目录
        from .clean_meta_tags import clean_folder, add_tag_to_folder
        
        if auto_clean_meta:
            log("  - 清理冗余 meta 标签...")
            clean_folder(output_dir)
        
        # 按文件夹名添加标签到开头
        if add_folder_name:
            log("  - 按文件夹名添加标签到开头...")
            if recursive:
                # 递归模式：每个子文件夹使用自己的名字
                for root, dirs, files in os.walk(output_dir):
                    folder_name = os.path.basename(root)
                    # 将下划线替换为空格作为标签
                    folder_tag = folder_name.replace('_', ' ')
                    if folder_tag:
                        add_tag_to_folder(root, folder_tag, 'start')
                        log(f"    {folder_name}/ → 添加 '{folder_tag}'")
            else:
                # 非递归：只用输出目录名
                folder_name = os.path.basename(output_dir)
                folder_tag = folder_name.replace('_', ' ')
                if folder_tag:
                    add_tag_to_folder(output_dir, folder_tag, 'start')
                    log(f"    添加 '{folder_tag}' 到开头")
        
        if auto_add_tags:
            log("  - 添加自定义标签...")
            for tag_info in auto_add_tags:
                if isinstance(tag_info, tuple) and len(tag_info) == 2:
                    tag, position = tag_info
                else:
                    tag, position = tag_info, 'end'
                log(f"    添加 '{tag}' 到 {position}")
                if recursive:
                    for root, dirs, files in os.walk(output_dir):
                        add_tag_to_folder(root, tag, position)
                else:
                    add_tag_to_folder(output_dir, tag, position)
        
        if delete_tags_str:
            if should_stop():
                return
            tags_to_delete = set(t.strip().lower() for t in delete_tags_str.split(',') if t.strip())
            if tags_to_delete:
                txt_files = get_txt_files(output_dir, recursive)
                log(f"  - 删除指定标签: {tags_to_delete}")
                delete_count = 0
                for filepath in txt_files:
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            content = f.read()
                        tags = [t.strip() for t in content.split(',') if t.strip()]
                        new_tags = [t for t in tags if t.lower() not in tags_to_delete]
                        if len(new_tags) != len(tags):
                            delete_count += len(tags) - len(new_tags)
                            with open(filepath, 'w', encoding='utf-8') as f:
                                f.write(', '.join(new_tags))
                    except:
                        pass
                log(f"    已删除 {delete_count} 处标签")
        
        if delete_hair_eyes:
            log(f"  - 删除发色/瞳色标签（比例: 1/{hair_eyes_ratio}）")
            hair_eyes_tags = load_hair_eyes_tags()
            if hair_eyes_tags:
                txt_files = get_txt_files(output_dir, recursive)
                total_files = len(txt_files)
                if hair_eyes_ratio > 1 and total_files > 1:
                    num_to_process = max(1, total_files // hair_eyes_ratio)
                    txt_files = random.sample(txt_files, num_to_process)
                
                delete_count = 0
                for filepath in txt_files:
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            content = f.read()
                        tags = [t.strip() for t in content.split(',') if t.strip()]
                        new_tags = [t for t in tags if t.lower() not in hair_eyes_tags]
                        if len(new_tags) != len(tags):
                            delete_count += len(tags) - len(new_tags)
                            with open(filepath, 'w', encoding='utf-8') as f:
                                f.write(', '.join(new_tags))
                    except:
                        pass
                log(f"    已删除 {delete_count} 处发色/瞳色标签")
        
        if remove_underline:
            txt_files = get_txt_files(output_dir, recursive)
            log("  - 去除标签下划线...")
            for filepath in txt_files:
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                    tags = [t.strip() for t in content.split(',') if t.strip()]
                    new_tags = [t.replace('_', ' ') for t in tags]
                    if new_tags != tags:
                        with open(filepath, 'w', encoding='utf-8') as f:
                            f.write(', '.join(new_tags))
                except:
                    pass
        
        if escape_tag:
            txt_files = get_txt_files(output_dir, recursive)
            log("  - 转义标签括号...")
            for filepath in txt_files:
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                    tags = [t.strip() for t in content.split(',') if t.strip()]
                    escaped_tags = [_escape_tag(t) for t in tags]
                    if escaped_tags != tags:
                        with open(filepath, 'w', encoding='utf-8') as f:
                            f.write(', '.join(escaped_tags))
                except:
                    pass
    except ImportError:
        log("  警告: clean_meta_tags 模块不可用")


# ==================== 命令行入口 ====================

def main():
    """命令行入口（用于 Linux 无 GUI 环境）"""
    from .config import parse_cli_args, load_config, DEFAULT_CONFIG
    
    cli_config = parse_cli_args()
    
    # 如果指定了 --gui，启动 GUI
    if cli_config.get('_gui_mode'):
        try:
            from .gui import main as gui_main
            gui_main()
        except ImportError:
            print("错误: GUI 模块不可用（可能缺少 customtkinter）")
            print("请使用命令行模式：python -m waifu_getter --help")
        return
    
    # 合并配置
    config = DEFAULT_CONFIG.copy()
    config.update(load_config())
    config.update({k: v for k, v in cli_config.items() if not k.startswith('_') and v is not None})
    
    # 检查必要参数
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


def run_batch_crawl(config: Dict[str, Any],
                    character_list: List[Dict],
                    log_callback: Optional[Callable[[str], None]] = None,
                    stop_check: Optional[Callable[[], bool]] = None) -> List[str]:
    """
    批量轮流爬取多个角色
    
    Args:
        config: 基础配置字典
        character_list: 角色列表，格式为 [{'tags': ['tag1'], 'folder': 'folder_name'}, ...]
        log_callback: 日志回调函数
        stop_check: 停止检查回调函数
    
    Returns:
        成功爬取的输出目录列表
    """
    def log(msg: str):
        if log_callback:
            log_callback(msg)
        else:
            print(msg)
    
    if not character_list:
        log("错误: 角色列表为空")
        return []
    
    total = len(character_list)
    log(f"\n{'='*50}")
    log(f"批量爬取模式 - 共 {total} 个角色")
    log(f"{'='*50}")
    
    results = []
    data_source = config.get('data_source', 'Danbooru')
    is_danbooru_like = data_source in ['Danbooru', 'Safebooru', 'Yande', 'TBIB', 'Xbooru']
    
    for idx, char_info in enumerate(character_list, 1):
        if stop_check and stop_check():
            log("\n⏹️ 用户停止批量任务")
            break
        
        tags = char_info['tags']
        folder = char_info['folder']
        
        log(f"\n[{idx}/{total}] 开始爬取: {folder}")
        
        # 构建单次爬取配置
        single_config = config.copy()
        
        # 处理多tag情况
        if len(tags) > 1 and is_danbooru_like:
            # Danbooru系支持多tag，用空格连接
            single_config['character_tag'] = ' '.join(tags)
        else:
            # 其他站点只用第一个tag
            single_config['character_tag'] = tags[0]
            if len(tags) > 1:
                log(f"  ⚠️ {data_source} 不支持多tag，仅使用: {tags[0]}")
        
        # 使用自定义文件夹名
        single_config['_custom_folder'] = folder
        
        try:
            output_dir = run_crawl(single_config, log_callback, stop_check)
            if output_dir:
                results.append(output_dir)
                log(f"  ✓ 完成: {folder}")
            else:
                log(f"  ✗ 失败或被跳过: {folder}")
        except Exception as e:
            log(f"  ✗ 错误: {folder} - {e}")
    
    log(f"\n{'='*50}")
    log(f"批量爬取完成: {len(results)}/{total} 成功")
    log(f"{'='*50}")
    
    return results


if __name__ == '__main__':
    main()
