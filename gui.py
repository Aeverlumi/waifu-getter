"""
Waifu-Getter - 多站点二次元图像下载器
使用 CustomTkinter 构建美观的深色主题界面

Copyright (C) 2024-2025
License: AGPL-3.0
"""
import os
import sys
import re
import json
import random
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox, Canvas
from threading import Thread
from collections import Counter
from PIL import Image, ImageTk

# ==================== 主题配置 ====================
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# 自定义颜色
COLORS = {
    'bg_dark': '#0a0a0f',
    'bg_card': '#12121a',
    'bg_input': '#1a1a24',
    'primary': '#6366f1',
    'primary_hover': '#818cf8',
    'accent': '#22d3ee',
    'success': '#10b981',
    'warning': '#f59e0b',
    'danger': '#ef4444',
    'text': '#f1f5f9',
    'text_dim': '#64748b',
    'border': '#2a2a3a',
}

# ==================== 配置文件管理 ====================

def get_base_dir():
    """获取程序运行的基础目录

    - 开发环境：脚本所在目录
    - 打包后：PyInstaller 解包目录（_MEIPASS），找不到则退回 exe 所在目录
    """
    if getattr(sys, 'frozen', False):  # PyInstaller 打包
        # 单文件模式下，数据文件会被解包到 _MEIPASS 目录
        base = getattr(sys, '_MEIPASS', None)
        if base and os.path.isdir(base):
            return base
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = get_base_dir()
CONFIG_FILE = os.path.join(BASE_DIR, 'config.json')

DEFAULT_CONFIG = {
    'base_output_dir': './dataset',
    'danbooru_username': '',
    'danbooru_api_key': '',
    'hf_token': '',
    'max_images': 200,
    'min_size': 800,
    'save_format': '.jpg',
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                saved = json.load(f)
            config = DEFAULT_CONFIG.copy()
            config.update(saved)
            return config
        except:
            pass
    return DEFAULT_CONFIG.copy()

def save_config(config):
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        return True
    except:
        return False

# ==================== 工具函数 ====================
def sanitize_filename(name):
    return re.sub(r'[\\/:*?"<>|]', '', name)

def get_output_dir(tag, base):
    return os.path.join(base, sanitize_filename(tag))

def load_hair_eyes_tags():
    tags = set()
    colors = [
        'black hair', 'blonde hair', 'brown hair', 'white hair', 'red hair',
        'pink hair', 'purple hair', 'blue hair', 'green hair', 'orange hair',
        'black eyes', 'blue eyes', 'brown eyes', 'green eyes', 'red eyes',
        'purple eyes', 'yellow eyes', 'heterochromia',
    ]
    for c in colors:
        tags.add(c.lower())
        tags.add(c.replace(' ', '_').lower())
    
    folder = os.path.join(BASE_DIR, 'delete_tags_born')
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            if f.endswith('.txt'):
                try:
                    with open(os.path.join(folder, f), 'r', encoding='utf-8') as file:
                        for line in file:
                            if line.strip():
                                tags.add(line.strip().lower())
                except:
                    pass
    return tags

# ==================== 爬取核心逻辑 ====================
# 从 core 模块导入 run_crawl 函数
try:
    from .core import run_crawl, run_batch_crawl
    from .config import parse_character_list
except ImportError:
    # 直接运行 gui.py 时使用绝对导入
    from core import run_crawl, run_batch_crawl
    from config import parse_character_list

# ==================== 现代化 GUI ====================

class WaifuGetterApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("🎨 Waifu-Getter")
        self.geometry("1050x720")
        self.minsize(950, 650)
        
        # 配置
        self.saved_config = load_config()
        self.is_running = False
        self.stop_requested = False  # 停止标志
        
        # 设置窗口背景
        self.configure(fg_color=COLORS['bg_dark'])
        
        self.create_ui()
        
        # 为所有输入框绑定右键菜单
        self.after(100, self._bind_context_menu_to_entries)
    
    def _bind_context_menu_to_entries(self):
        """为所有 CTkEntry 绑定右键菜单"""
        def show_context_menu(event, entry):
            menu = tk.Menu(self, tearoff=0, font=("Microsoft YaHei UI", 11))
            menu.add_command(label="  剪切  ", command=lambda: self._cut_text(entry))
            menu.add_command(label="  复制  ", command=lambda: self._copy_text(entry))
            menu.add_command(label="  粘贴  ", command=lambda: self._paste_text(entry))
            menu.add_separator()
            menu.add_command(label="  全选  ", command=lambda: self._select_all(entry))
            menu.tk_popup(event.x_root, event.y_root)
        
        def bind_entry(widget):
            if isinstance(widget, ctk.CTkEntry):
                # 绑定到内部的 tk Entry
                widget._entry.bind("<Button-3>", lambda e: show_context_menu(e, widget))
            for child in widget.winfo_children():
                bind_entry(child)
        
        bind_entry(self)
    
    def _cut_text(self, entry):
        """剪切"""
        try:
            if entry._entry.selection_present():
                entry._entry.event_generate("<<Cut>>")
        except:
            pass
    
    def _copy_text(self, entry):
        """复制"""
        try:
            if entry._entry.selection_present():
                entry._entry.event_generate("<<Copy>>")
        except:
            pass
    
    def _paste_text(self, entry):
        """粘贴"""
        try:
            entry._entry.event_generate("<<Paste>>")
        except:
            pass
    
    def _select_all(self, entry):
        """全选"""
        try:
            entry._entry.select_range(0, tk.END)
            entry._entry.icursor(tk.END)
        except:
            pass
    
    def create_ui(self):
        """创建主界面"""
        # 使用 grid 布局实现 2:1 比例
        self.grid_columnconfigure(0, weight=2)  # 左侧占 2/3
        self.grid_columnconfigure(1, weight=1)  # 右侧占 1/3
        self.grid_rowconfigure(0, weight=1)
        
        # 左侧面板（控制区）- 占 2/3
        self.left_panel = ctk.CTkFrame(self, fg_color=COLORS['bg_dark'], corner_radius=0)
        self.left_panel.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        
        # 右侧面板（日志区）- 占 1/3
        self.right_panel = ctk.CTkFrame(self, fg_color=COLORS['bg_dark'], corner_radius=0)
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        
        self.create_left_panel()
        self.create_right_panel()
    
    def create_left_panel(self):
        """创建左侧控制面板"""
        # Logo / 标题 + 操作按钮（顶部）
        title_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        title_frame.pack(fill="x", padx=20, pady=(8, 2))
        
        ctk.CTkLabel(
            title_frame, 
            text="🎨 Waifuc Crawler",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS['accent']
        ).pack(side="left")
        
        ctk.CTkLabel(
            title_frame,
            text="  |  图片数据集制作工具",
            font=ctk.CTkFont(size=10),
            text_color=COLORS['text_dim']
        ).pack(side="left")
        
        # 顶部操作按钮（从右到左：标签管理、打开目录、开始任务/停止）
        self.manager_btn = ctk.CTkButton(
            title_frame, text="📊 标签管理", width=90, height=28,
            fg_color=COLORS['bg_input'], hover_color=COLORS['border'],
            command=self.open_tag_manager
        )
        self.manager_btn.pack(side="right", padx=(5, 0))
        
        self.open_output_btn = ctk.CTkButton(
            title_frame, text="📂 打开目录", width=90, height=28,
            fg_color=COLORS['bg_input'], hover_color=COLORS['border'],
            command=self.open_output
        )
        self.open_output_btn.pack(side="right", padx=(5, 0))
        
        self.stop_btn = ctk.CTkButton(
            title_frame, text="⏹️ 停止", width=70, height=28,
            fg_color="#DC2626", hover_color="#B91C1C",
            command=self.stop_task
        )
        # 停止按钮初始隐藏
        
        self.start_btn = ctk.CTkButton(
            title_frame, text="🚀 开始任务", width=90, height=28,
            fg_color=COLORS['primary'], hover_color=COLORS['primary_hover'],
            command=self.start_task
        )
        self.start_btn.pack(side="right")
        
        # 分隔线
        ctk.CTkFrame(self.left_panel, height=1, fg_color=COLORS['border']).pack(fill="x", padx=20, pady=5)
        
        # 选项卡（代替滚动）
        self.tabview = ctk.CTkTabview(
            self.left_panel,
            fg_color=COLORS['bg_input'],
            segmented_button_fg_color=COLORS['bg_dark'],
            segmented_button_selected_color=COLORS['primary'],
            segmented_button_unselected_color=COLORS['bg_dark'],
            segmented_button_selected_hover_color=COLORS['primary_hover'],
            corner_radius=8
        )
        self.tabview.pack(fill="both", expand=True, padx=15, pady=(0, 10))
        
        # 添加选项卡（仅显示基本/图像/标签/高级）
        self.tab_basic = self.tabview.add("📋 基本")
        self.tab_image = self.tabview.add("🖼️ 图像")
        self.tab_tag = self.tabview.add("🏷️ 标签")
        self.tab_advanced = self.tabview.add("⚙️ 高级")
        
        # 创建各选项卡内容
        self.create_basic_tab()
        self.create_image_tab()
        self.create_tag_tab()
        self.create_advanced_tab()
        
        # 标签管理器容器，与选项卡同宽，通过顶部按钮切换显示
        self.tag_manager_frame = ctk.CTkFrame(self.left_panel, fg_color=COLORS['bg_input'])
        self.create_tag_manager_tab(self.tag_manager_frame)
        self.manager_active = False
        
        # 绑定选项卡切换事件
        self.tabview.configure(command=self.on_tab_change)
    
    def open_tag_manager(self):
        """在选项卡视图和标签管理器视图之间切换"""
        # 如果当前已经在标签管理器，则切回普通选项卡
        if getattr(self, 'manager_active', False):
            self.tag_manager_frame.pack_forget()
            self.tabview.pack(fill="both", expand=True, padx=15, pady=(0, 10))
            self.start_btn.configure(state="normal", fg_color=COLORS['primary'])
            self.manager_active = False
        else:
            # 切换到标签管理器视图
            self.tabview.pack_forget()
            self.tag_manager_frame.pack(fill="both", expand=True, padx=15, pady=(0, 10))
            self.start_btn.configure(state="disabled", fg_color=COLORS['bg_card'])
            self.manager_active = True
    
    def create_basic_tab(self):
        """基本设置选项卡"""
        tab = self.tab_basic
        
        # 工作模式
        ctk.CTkLabel(tab, text="⚡ 工作模式", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=10, pady=(10, 5))
        
        self.mode_var = ctk.StringVar(value="download")
        modes = [("download", "📥 从网站下载"), ("local_process", "📁 处理本地图片"), ("tag_only", "🏷️ 仅标签处理")]
        
        for value, text in modes:
            ctk.CTkRadioButton(tab, text=text, variable=self.mode_var, value=value,
                               font=ctk.CTkFont(size=11), fg_color=COLORS['primary'],
                               command=self.on_mode_change).pack(anchor="w", padx=15, pady=2)

        # 常用预设（仅影响当前界面选项，不改路径和 API）
        preset_frame = ctk.CTkFrame(tab, fg_color="transparent")
        preset_frame.pack(fill="x", padx=10, pady=(4, 4))
        ctk.CTkLabel(preset_frame, text="预设:", font=ctk.CTkFont(size=11), width=80).pack(side="left")
        ctk.CTkButton(
            preset_frame, text="单人裁剪预设", width=110, height=26,
            fg_color=COLORS['bg_card'], hover_color=COLORS['border'],
            command=self.apply_single_crop_preset
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            preset_frame, text="Danbooru 标签+图", width=150, height=26,
            fg_color=COLORS['bg_card'], hover_color=COLORS['border'],
            command=self.apply_danbooru_tag_preset
        ).pack(side="left")
        
        # 数据源选择（下载模式）
        self.source_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.source_frame.pack(fill="x", padx=10, pady=(8, 3))
        ctk.CTkLabel(self.source_frame, text="数据源:", font=ctk.CTkFont(size=11), width=80).pack(side="left")
        self.source_var = ctk.StringVar(value="Danbooru")
        self.source_menu = ctk.CTkOptionMenu(
            self.source_frame, variable=self.source_var,
            values=["Danbooru", "Safebooru", "Yande", "TBIB", "Xbooru",
                    "WallHaven", "Pixiv搜索", "Pixiv用户", "Duitang"],
            width=130, height=30, fg_color=COLORS['bg_card'],
            command=self.on_source_change
        )
        self.source_menu.pack(side="left", padx=(5, 10))
        self.source_hint = ctk.CTkLabel(self.source_frame, text="", font=ctk.CTkFont(size=10), 
                                         text_color=COLORS['text_dim'])
        self.source_hint.pack(side="left")
        
        # 路径设置标签
        self.path_label = ctk.CTkLabel(tab, text="📂 路径设置", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS['accent'])
        self.path_label.pack(anchor="w", padx=10, pady=(15, 5))
        
        # 搜索标签（下载模式 - 单个角色）
        self.tag_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.tag_frame.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(self.tag_frame, text="搜索标签:", font=ctk.CTkFont(size=11), width=80).pack(side="left")
        self.tag_entry = ctk.CTkEntry(self.tag_frame, placeholder_text="hatsune_miku",
                                       fg_color=COLORS['bg_card'], border_color=COLORS['border'], height=32)
        self.tag_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))
        
        # 批量角色列表（下载模式 - 多个角色轮流爬取）
        self.char_list_frame = ctk.CTkFrame(tab, fg_color="transparent")
        ctk.CTkLabel(self.char_list_frame, text="角色列表:", font=ctk.CTkFont(size=11), width=80).pack(side="left", anchor="n", pady=3)
        char_list_inner = ctk.CTkFrame(self.char_list_frame, fg_color="transparent")
        char_list_inner.pack(side="left", fill="both", expand=True, padx=(5, 0))
        self.char_list_text = ctk.CTkTextbox(char_list_inner, height=80, fg_color=COLORS['bg_card'],
                                              border_color=COLORS['border'], border_width=1)
        self.char_list_text.pack(fill="x", expand=True)
        ctk.CTkLabel(char_list_inner, text="每行一个角色，支持: tag | 数量 或 tag1 tag2（多tag用空格）", 
                     font=ctk.CTkFont(size=10), text_color=COLORS['text_dim']).pack(anchor="w")
        
        # 本地输入/处理文件夹（本地模式和仅标签模式）
        self.local_input_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.local_input_label = ctk.CTkLabel(self.local_input_frame, text="输入文件夹:", font=ctk.CTkFont(size=11), width=80)
        self.local_input_label.pack(side="left")
        self.local_input_entry = ctk.CTkEntry(self.local_input_frame, fg_color=COLORS['bg_card'],
                                               border_color=COLORS['border'], height=32)
        self.local_input_entry.pack(side="left", fill="x", expand=True, padx=(5, 5))
        ctk.CTkButton(self.local_input_frame, text="...", width=35, height=32, fg_color=COLORS['bg_card'],
                      command=self.browse_local_input).pack(side="right")
        
        # 输出目录（下载和本地处理模式）
        self.output_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.output_frame.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(self.output_frame, text="输出目录:", font=ctk.CTkFont(size=11), width=80).pack(side="left")
        self.output_entry = ctk.CTkEntry(self.output_frame, fg_color=COLORS['bg_card'],
                                          border_color=COLORS['border'], height=32)
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(5, 5))
        self.output_entry.insert(0, self.saved_config.get('base_output_dir', ''))
        ctk.CTkButton(self.output_frame, text="...", width=35, height=32, fg_color=COLORS['bg_card'],
                      command=self.browse_output).pack(side="right")
        
        # 最大数量（下载模式，带输入验证）
        self.num_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.num_frame.pack(fill="x", padx=10, pady=(10, 3))
        ctk.CTkLabel(self.num_frame, text="最大数量:", font=ctk.CTkFont(size=11), width=80).pack(side="left")
        self.max_images_var = ctk.StringVar(value="200")
        self.max_images_entry = ctk.CTkEntry(self.num_frame, width=80, height=32,
                                              fg_color=COLORS['bg_card'], border_color=COLORS['border'],
                                              textvariable=self.max_images_var)
        self.max_images_entry.pack(side="left", padx=(5, 0))
        # 绑定验证：只允许数字
        self.max_images_var.trace_add("write", self._validate_max_images)
        ctk.CTkLabel(self.num_frame, text="张", font=ctk.CTkFont(size=11), text_color=COLORS['text_dim']).pack(side="left", padx=5)
        
        # 本地处理数量限制（本地模式，默认不启用，带输入验证）
        self.local_limit_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.local_limit_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(self.local_limit_frame, text="启用数量限制", variable=self.local_limit_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary'], width=120).pack(side="left")
        self.local_max_var = ctk.StringVar(value="1000")
        self.local_max_entry = ctk.CTkEntry(self.local_limit_frame, width=80, height=32,
                                             fg_color=COLORS['bg_card'], border_color=COLORS['border'],
                                             textvariable=self.local_max_var)
        self.local_max_entry.pack(side="left", padx=(5, 0))
        self.local_max_var.trace_add("write", lambda *a: self._validate_number_input(self.local_max_var))
        ctk.CTkLabel(self.local_limit_frame, text="张", font=ctk.CTkFont(size=11), text_color=COLORS['text_dim']).pack(side="left", padx=5)

        # 根据默认模式初始化一次布局，确保角色列表在“从网站下载”模式下一开始就显示
        self.on_mode_change()
    
    def create_image_tab(self):
        """图像处理选项卡"""
        tab = self.tab_image
        
        ctk.CTkLabel(tab, text="🖼️ 图像处理选项", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=10, pady=(10, 8))
        
        # 两列布局
        cols = ctk.CTkFrame(tab, fg_color="transparent")
        cols.pack(fill="x", padx=10)
        
        left = ctk.CTkFrame(cols, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True)
        
        right = ctk.CTkFrame(cols, fg_color="transparent")
        right.pack(side="right", fill="both", expand=True)
        
        # 左列选项
        self.mode_convert_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(left, text="转RGB模式", variable=self.mode_convert_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", pady=3)
        
        self.no_mono_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(left, text="过滤单色图", variable=self.no_mono_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", pady=3)
        
        self.class_filter_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(left, text="过滤漫画/3D", variable=self.class_filter_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", pady=3)
        
        self.filter_similar_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(left, text="去重过滤", variable=self.filter_similar_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", pady=3)
        
        # 右列选项
        self.ccip_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(right, text="CCIP角色过滤", variable=self.ccip_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", pady=3)
        
        self.person_split_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(right, text="人像裁剪", variable=self.person_split_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", pady=3)
        
        self.random_name_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(right, text="随机重命名", variable=self.random_name_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", pady=3)
        
        self.mirror_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(right, text="镜像翻转", variable=self.mirror_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", pady=3)
        
        # 年龄分级过滤
        rating_frame = ctk.CTkFrame(tab, fg_color="transparent")
        rating_frame.pack(fill="x", padx=10, pady=(10, 5))
        ctk.CTkLabel(rating_frame, text="年龄分级:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.rating_var = ctk.StringVar(value="all")
        ctk.CTkOptionMenu(rating_frame, variable=self.rating_var,
                          values=["all", "safe", "safe+r15", "r18"],
                          width=100, height=28, fg_color=COLORS['bg_card']).pack(side="left", padx=(8, 5))
        ctk.CTkLabel(rating_frame, text="(全部/全年龄/R15以下/仅R18)", font=ctk.CTkFont(size=10),
                     text_color=COLORS['text_dim']).pack(side="left")
        
        # 最小尺寸（滑条+数字输入+上下按钮）
        size_frame = ctk.CTkFrame(tab, fg_color="transparent")
        size_frame.pack(fill="x", padx=10, pady=(15, 5))
        ctk.CTkLabel(size_frame, text="最小尺寸:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.min_size_var = ctk.IntVar(value=self.saved_config.get('min_size', 800))
        # 滑条
        self.min_size_slider = ctk.CTkSlider(size_frame, from_=256, to=2048, number_of_steps=224,
                                              variable=self.min_size_var, width=100,
                                              command=self._update_min_size_from_slider)
        self.min_size_slider.pack(side="left", padx=(8, 5))
        # 数字输入框
        self.min_size_str_var = ctk.StringVar(value=str(self.saved_config.get('min_size', 800)))
        self.min_size_entry = ctk.CTkEntry(size_frame, width=55, height=26,
                                            fg_color=COLORS['bg_card'], border_color=COLORS['border'],
                                            textvariable=self.min_size_str_var)
        self.min_size_entry.pack(side="left")
        self.min_size_str_var.trace_add("write", self._update_min_size_from_entry)
        ctk.CTkLabel(size_frame, text="px", font=ctk.CTkFont(size=10), text_color=COLORS['text_dim']).pack(side="left", padx=2)
        # 上下按钮
        ctk.CTkButton(size_frame, text="▲", width=24, height=24, fg_color=COLORS['bg_card'],
                      command=lambda: self._adjust_min_size(8)).pack(side="left", padx=1)
        ctk.CTkButton(size_frame, text="▼", width=24, height=24, fg_color=COLORS['bg_card'],
                      command=lambda: self._adjust_min_size(-8)).pack(side="left")
        
        # 处理模式
        mode_frame = ctk.CTkFrame(tab, fg_color="transparent")
        mode_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(mode_frame, text="处理模式:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.process_mode_var = ctk.StringVar(value="all")
        ctk.CTkOptionMenu(mode_frame, variable=self.process_mode_var, 
                          values=["image", "video", "archive", "all"],
                          width=90, height=30, fg_color=COLORS['bg_card']).pack(side="left", padx=(8, 5))
        ctk.CTkLabel(mode_frame, text="(仅图片/视频/压缩包/全部)", font=ctk.CTkFont(size=10), 
                     text_color=COLORS['text_dim']).pack(side="left")
        
        # 保存格式
        format_frame = ctk.CTkFrame(tab, fg_color="transparent")
        format_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(format_frame, text="保存格式:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.format_var = ctk.StringVar(value=".jpg")
        ctk.CTkOptionMenu(format_frame, variable=self.format_var, values=[".jpg", ".png", ".webp"],
                          width=80, height=30, fg_color=COLORS['bg_card']).pack(side="left", padx=(8, 0))
    
    def create_tag_tab(self):
        """标签处理选项卡"""
        tab = self.tab_tag
        
        ctk.CTkLabel(tab, text="🏷️ 标签处理选项", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=10, pady=(10, 8))
        
        self.clean_meta_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(tab, text="清理冗余 meta 标签", variable=self.clean_meta_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", padx=15, pady=3)
        
        self.remove_underline_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(tab, text="移除标签下划线（用空格替换下划线）", variable=self.remove_underline_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", padx=15, pady=3)
        
        self.escape_tag_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(tab, text="转义标签（将括号转义处理）", variable=self.escape_tag_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", padx=15, pady=3)
        
        # 删除标签
        ctk.CTkLabel(tab, text="删除标签:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=10, pady=(12, 3))
        self.delete_tags_entry = ctk.CTkEntry(tab, placeholder_text="多个用逗号分隔",
                                               fg_color=COLORS['bg_card'], border_color=COLORS['border'], height=32)
        self.delete_tags_entry.pack(fill="x", padx=15, pady=(0, 5))
        
        # 删除发色/瞳色（带滑条）
        hair_eyes_frame = ctk.CTkFrame(tab, fg_color="transparent")
        hair_eyes_frame.pack(fill="x", padx=10, pady=3)
        self.delete_hair_eyes_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(hair_eyes_frame, text="删除发色/瞳色", variable=self.delete_hair_eyes_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary'], width=130).pack(side="left")
        ctk.CTkLabel(hair_eyes_frame, text="删除比例:", font=ctk.CTkFont(size=11)).pack(side="left", padx=(10, 5))
        self.hair_eyes_ratio_var = ctk.IntVar(value=33)
        self.hair_eyes_slider = ctk.CTkSlider(hair_eyes_frame, from_=0, to=100, number_of_steps=100,
                                               variable=self.hair_eyes_ratio_var, width=100,
                                               command=self._update_hair_eyes_label)
        self.hair_eyes_slider.pack(side="left", padx=5)
        self.hair_eyes_label = ctk.CTkLabel(hair_eyes_frame, text="33%", font=ctk.CTkFont(size=11), width=40)
        self.hair_eyes_label.pack(side="left")
        
        # 添加标签
        ctk.CTkLabel(tab, text="添加标签:", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=10, pady=(12, 3))
        self.add_tag_entry = ctk.CTkEntry(tab, placeholder_text="要添加的标签",
                                           fg_color=COLORS['bg_card'], border_color=COLORS['border'], height=32)
        self.add_tag_entry.pack(fill="x", padx=15, pady=(0, 5))
        
        # 位置选项（增加 center 和 index）
        pos_frame = ctk.CTkFrame(tab, fg_color="transparent")
        pos_frame.pack(fill="x", padx=15, pady=3)
        ctk.CTkLabel(pos_frame, text="位置:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.tag_position_var = ctk.StringVar(value="start")
        ctk.CTkOptionMenu(pos_frame, variable=self.tag_position_var, 
                          values=["start", "end", "center", "index"],
                          width=90, height=28, fg_color=COLORS['bg_card'],
                          command=self.on_tag_position_change).pack(side="left", padx=(8, 10))
        
        # index 输入框（初始隐藏，带数字验证）
        self.tag_index_frame = ctk.CTkFrame(pos_frame, fg_color="transparent")
        ctk.CTkLabel(self.tag_index_frame, text="索引:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.tag_index_var = ctk.StringVar(value="0")
        self.tag_index_entry = ctk.CTkEntry(self.tag_index_frame, width=50, height=28,
                                             fg_color=COLORS['bg_card'], border_color=COLORS['border'],
                                             placeholder_text="0", textvariable=self.tag_index_var)
        self.tag_index_entry.pack(side="left", padx=(5, 0))
        self.tag_index_var.trace_add("write", lambda *a: self._validate_number_input(self.tag_index_var))
        
        # 按文件夹名添加标签（支持递归）
        self.add_folder_name_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(tab, text="按文件夹名添加标签到开头（递归时每个子文件夹使用自己的名字）", 
                        variable=self.add_folder_name_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", padx=15, pady=3)
        
        # WD14 打标设置
        ctk.CTkLabel(tab, text="🤖 WD14 打标", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=10, pady=(15, 5))
        
        self.enable_tagging_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(tab, text="启用 WD14 打标（对无标签图片自动打标）", variable=self.enable_tagging_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", padx=15, pady=3)
        
        tagging_hint = ctk.CTkLabel(tab, text="💡 打标模型和阈值设置请在「高级」选项卡中配置",
                                     font=ctk.CTkFont(size=10), text_color=COLORS['text_dim'])
        tagging_hint.pack(anchor="w", padx=20, pady=(0, 3))
        
        # 高级标签选项
        ctk.CTkLabel(tab, text="🔧 高级选项", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=10, pady=(12, 5))
        
        self.recursive_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(tab, text="递归处理（包含子文件夹）", variable=self.recursive_var,
                        font=ctk.CTkFont(size=11), fg_color=COLORS['primary']).pack(anchor="w", padx=15, pady=2)
        
        # 冲突处理
        conflict_frame = ctk.CTkFrame(tab, fg_color="transparent")
        conflict_frame.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(conflict_frame, text="已有标签时:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.conflict_var = ctk.StringVar(value="ignore")
        ctk.CTkOptionMenu(conflict_frame, variable=self.conflict_var, 
                          values=["ignore", "overwrite", "prepend", "append"],
                          width=100, height=28, fg_color=COLORS['bg_card']).pack(side="left", padx=(8, 0))
        ctk.CTkLabel(conflict_frame, text="(ignore=跳过, overwrite=覆盖, prepend=前置, append=追加)",
                     font=ctk.CTkFont(size=9), text_color=COLORS['text_dim']).pack(side="left", padx=5)
    
    def on_tag_position_change(self, value):
        """标签位置选项变化"""
        if value == "index":
            self.tag_index_frame.pack(side="left")
        else:
            self.tag_index_frame.pack_forget()
    
    def create_tag_manager_tab(self, parent):
        """创建标签管理器视图 - 带缩略图的三栏布局"""
        tab = parent
        
        # 顶部占位，与 Tabview 的分段按钮高度保持一致，减少切换时的上下抖动
        header_spacer = ctk.CTkFrame(tab, fg_color="transparent", height=32)
        header_spacer.pack(fill="x")
        header_spacer.pack_propagate(False)
        
        # 文件夹选择
        folder_frame = ctk.CTkFrame(tab, fg_color="transparent")
        folder_frame.pack(fill="x", padx=5, pady=(5, 3))
        ctk.CTkLabel(folder_frame, text="📂", font=ctk.CTkFont(size=11)).pack(side="left")
        self.manager_folder_entry = ctk.CTkEntry(folder_frame, fg_color=COLORS['bg_card'],
                                                  border_color=COLORS['border'], height=28)
        self.manager_folder_entry.pack(side="left", fill="x", expand=True, padx=(5, 5))
        ctk.CTkButton(folder_frame, text="...", width=30, height=28, fg_color=COLORS['bg_card'],
                      command=self.browse_manager_folder).pack(side="left", padx=(0, 3))
        ctk.CTkButton(folder_frame, text="🔄", width=30, height=28, fg_color=COLORS['primary'],
                      command=self.scan_folder_images).pack(side="left")
        
        # 主布局容器（标签管理器无底部按钮，可占用更多空间）
        main_frame = ctk.CTkFrame(tab, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=5, pady=(3, 8))
        main_frame.grid_columnconfigure(0, weight=2)  # 左栏：缩略图+图片列表
        main_frame.grid_columnconfigure(1, weight=2)  # 中栏：单图标签
        main_frame.grid_columnconfigure(2, weight=2)  # 右栏：全部标签
        main_frame.grid_rowconfigure(0, weight=1)
        
        # 左栏：缩略图预览 + 图片列表
        left_frame = ctk.CTkFrame(main_frame, fg_color=COLORS['bg_card'], corner_radius=6)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 3))
        
        # 缩略图预览区（使用 Canvas 支持拖拽）
        self.preview_frame = ctk.CTkFrame(left_frame, fg_color=COLORS['bg_input'], height=180, corner_radius=4)
        self.preview_frame.pack(fill="x", padx=3, pady=3)
        self.preview_frame.pack_propagate(False)
        
        # 使用 Canvas 实现可拖拽预览
        self.preview_canvas = Canvas(self.preview_frame, bg=COLORS['bg_input'], highlightthickness=0,
                                      width=350, height=175)
        self.preview_canvas.pack(expand=True, fill="both")
        self.preview_canvas.create_text(175, 87, text="📷 选择图片预览\n(滚轮缩放/拖拽查看)", 
                                         fill=COLORS['text_dim'], font=("Arial", 10))
        
        # 绑定事件
        self.preview_canvas.bind("<MouseWheel>", self.on_preview_scroll)
        self.preview_canvas.bind("<ButtonPress-1>", self.on_preview_drag_start)
        self.preview_canvas.bind("<B1-Motion>", self.on_preview_drag)
        
        self.current_preview = None  # 存储当前预览图
        self.preview_scale = 1.0  # 缩放比例
        self.current_img_path = None  # 当前图片路径
        self.preview_offset = [0, 0]  # 拖拽偏移
        self.drag_start = [0, 0]  # 拖拽起始点
        
        # 图片列表
        ctk.CTkLabel(left_frame, text="图片列表", font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=5, pady=(3, 2))
        self.image_listbox = ctk.CTkTextbox(left_frame, fg_color=COLORS['bg_input'], text_color=COLORS['text'],
                                             font=ctk.CTkFont(family="Consolas", size=9),
                                             corner_radius=4, border_width=1, border_color=COLORS['border'])
        self.image_listbox.pack(fill="both", expand=True, padx=3, pady=(0, 3))
        self.image_listbox.bind("<ButtonRelease-1>", self.on_image_select)
        
        # 中栏：单图标签
        mid_frame = ctk.CTkFrame(main_frame, fg_color=COLORS['bg_card'], corner_radius=6)
        mid_frame.grid(row=0, column=1, sticky="nsew", padx=3)
        
        # 标题和上移/下移按钮
        mid_header = ctk.CTkFrame(mid_frame, fg_color="transparent")
        mid_header.pack(fill="x", padx=3, pady=3)
        ctk.CTkLabel(mid_header, text="🏷️ 当前图片标签", font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=COLORS['accent']).pack(side="left", padx=2)
        ctk.CTkButton(mid_header, text="⬇", width=28, height=22, fg_color=COLORS['bg_input'],
                      command=self.move_tag_down).pack(side="right", padx=1)
        ctk.CTkButton(mid_header, text="⬆", width=28, height=22, fg_color=COLORS['bg_input'],
                      command=self.move_tag_up).pack(side="right", padx=1)
        
        self.single_tag_box = ctk.CTkTextbox(mid_frame, fg_color=COLORS['bg_input'], text_color=COLORS['text'],
                                              font=ctk.CTkFont(family="Consolas", size=9),
                                              corner_radius=4, border_width=1, border_color=COLORS['border'])
        self.single_tag_box.pack(fill="both", expand=True, padx=3, pady=(0, 3))
        
        # 右栏：全部标签统计
        right_frame = ctk.CTkFrame(main_frame, fg_color=COLORS['bg_card'], corner_radius=6)
        right_frame.grid(row=0, column=2, sticky="nsew", padx=(3, 0))
        
        # 搜索
        search_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        search_frame.pack(fill="x", padx=3, pady=3)
        ctk.CTkLabel(search_frame, text="📊 全部标签", font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=COLORS['accent']).pack(side="left")
        self.tag_search_var = ctk.StringVar()
        self.tag_search_var.trace('w', lambda *args: self.filter_tag_list())
        ctk.CTkEntry(search_frame, textvariable=self.tag_search_var, width=80, height=22,
                     placeholder_text="搜索", fg_color=COLORS['bg_input'],
                     border_color=COLORS['border']).pack(side="right")
        
        self.all_tags_box = ctk.CTkTextbox(right_frame, fg_color=COLORS['bg_input'], text_color=COLORS['text'],
                                            font=ctk.CTkFont(family="Consolas", size=9),
                                            corner_radius=4, border_width=1, border_color=COLORS['border'])
        self.all_tags_box.pack(fill="both", expand=True, padx=3, pady=(0, 3))
        
        # 底部操作区
        action_frame = ctk.CTkFrame(tab, fg_color="transparent")
        action_frame.pack(fill="x", padx=5, pady=3)
        
        # 添加标签
        add_frame = ctk.CTkFrame(action_frame, fg_color="transparent")
        add_frame.pack(fill="x", pady=2)
        ctk.CTkLabel(add_frame, text="添加:", font=ctk.CTkFont(size=10)).pack(side="left")
        self.manager_add_entry = ctk.CTkEntry(add_frame, width=100, height=26,
                                               fg_color=COLORS['bg_card'], border_color=COLORS['border'],
                                               placeholder_text="新标签")
        self.manager_add_entry.pack(side="left", padx=3)
        ctk.CTkLabel(add_frame, text="位置:", font=ctk.CTkFont(size=10)).pack(side="left", padx=(5, 2))
        self.manager_pos_var = ctk.StringVar(value="start")
        ctk.CTkOptionMenu(add_frame, variable=self.manager_pos_var, values=["start", "end", "index"],
                          width=60, height=24, fg_color=COLORS['bg_card']).pack(side="left")
        self.manager_index_var = ctk.StringVar(value="")
        self.manager_index_entry = ctk.CTkEntry(add_frame, width=40, height=24,
                                                 fg_color=COLORS['bg_card'], border_color=COLORS['border'],
                                                 placeholder_text="0", textvariable=self.manager_index_var)
        self.manager_index_entry.pack(side="left", padx=3)
        self.manager_index_var.trace_add("write", lambda *a: self._validate_number_input(self.manager_index_var))
        ctk.CTkButton(add_frame, text="➕ 单图", height=26, width=60, fg_color=COLORS['success'],
                      command=self.add_tag_to_selected).pack(side="left", padx=3)
        ctk.CTkButton(add_frame, text="➕ 批量", height=26, width=60, fg_color=COLORS['primary'],
                      command=self.batch_add_tag).pack(side="left", padx=3)
        
        # 删除操作
        del_frame = ctk.CTkFrame(action_frame, fg_color="transparent")
        del_frame.pack(fill="x", pady=2)
        ctk.CTkButton(del_frame, text="🗑️ 删除选中", height=26, width=90, fg_color=COLORS['danger'],
                      command=self.delete_selected_tags).pack(side="left")
        ctk.CTkButton(del_frame, text="🗑️ 批量删除", height=26, width=90, fg_color=COLORS['warning'],
                      command=self.batch_delete_tags).pack(side="left", padx=5)
        
        # 撤销按钮
        ctk.CTkButton(del_frame, text="↩ 撤销", height=26, width=60, fg_color=COLORS['bg_card'],
                      command=self.undo_tag_change).pack(side="left", padx=5)
        
        self.tag_count_label = ctk.CTkLabel(del_frame, text="0 图 / 0 标签", font=ctk.CTkFont(size=10),
                                             text_color=COLORS['text_dim'])
        self.tag_count_label.pack(side="right")
        
        # 存储数据
        self.tag_counts = Counter()
        self.filtered_tags = []
        self.image_files = []
        self.current_image_idx = -1
        self.thumbnail_cache = {}  # 缩略图缓存
        self.undo_stack = []  # 撤销栈：[(txt_path, old_content), ...]
    
    def browse_manager_folder(self):
        """浏览标签管理器文件夹"""
        path = filedialog.askdirectory()
        if path:
            self.manager_folder_entry.delete(0, "end")
            self.manager_folder_entry.insert(0, path)
            self.scan_folder_images()
    
    def scan_folder_images(self):
        """扫描文件夹内的图片和标签"""
        folder = self.manager_folder_entry.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("警告", "请先选择一个有效的文件夹")
            return
        
        # 扫描图片文件
        img_exts = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp'}
        self.image_files = []
        for f in os.listdir(folder):
            name, ext = os.path.splitext(f)
            if ext.lower() in img_exts:
                txt_path = os.path.join(folder, name + '.txt')
                if os.path.exists(txt_path):
                    self.image_files.append((f, txt_path))
        
        # 更新图片列表
        self.image_listbox.delete("1.0", "end")
        for i, (img, _) in enumerate(self.image_files):
            self.image_listbox.insert("end", f"{i+1:3d}. {img}\n")
        
        # 扫描全部标签
        self.tag_counts.clear()
        for _, txt_path in self.image_files:
            try:
                with open(txt_path, 'r', encoding='utf-8') as f:
                    tags = [t.strip() for t in f.read().split(',') if t.strip()]
                self.tag_counts.update(tags)
            except:
                pass
        
        self.filter_tag_list()
        self.current_image_idx = -1
        self.single_tag_box.delete("1.0", "end")
        self.tag_count_label.configure(text=f"{len(self.image_files)} 图 / {len(self.tag_counts)} 标签")
        self.log(f"[标签管理器] 扫描完成: {len(self.image_files)} 个图片, {len(self.tag_counts)} 个不同标签")
    
    def on_image_select(self, event):
        """选择图片时显示其标签和缩略图"""
        try:
            # 获取点击位置的行号
            index = self.image_listbox.index("@%d,%d" % (event.x, event.y))
            line = int(index.split('.')[0]) - 1
            if 0 <= line < len(self.image_files):
                self.current_image_idx = line
                self.show_image_tags(line)
                self.show_image_preview(line)
        except:
            pass
    
    def show_image_preview(self, idx):
        """显示图片缩略图预览"""
        if idx < 0 or idx >= len(self.image_files):
            return
        
        img_name, txt_path = self.image_files[idx]
        folder = self.manager_folder_entry.get().strip()
        img_path = os.path.join(folder, img_name)
        self.current_img_path = img_path
        self.preview_scale = 1.0  # 重置缩放
        self.preview_offset = [0, 0]  # 重置偏移
        self._update_preview_image()
    
    def _update_preview_image(self):
        """根据当前缩放比例更新预览图（Canvas版本）"""
        if not self.current_img_path or not os.path.exists(self.current_img_path):
            return
        
        try:
            img = Image.open(self.current_img_path)
            # 使用 Canvas 实际大小作为基准，尽量铺满预览区域
            canvas_w = self.preview_canvas.winfo_width() or 350
            canvas_h = self.preview_canvas.winfo_height() or 175
            # 预留少量边距，避免贴边
            avail_w = max(10, canvas_w - 8)
            avail_h = max(10, canvas_h - 8)
            max_w = int(avail_w * self.preview_scale)
            max_h = int(avail_h * self.preview_scale)
            ratio = min(max_w / img.width, max_h / img.height)
            new_size = (int(img.width * ratio), int(img.height * ratio))
            img_resized = img.resize(new_size, Image.Resampling.LANCZOS)
            
            # 使用 ImageTk.PhotoImage 用于 Canvas
            self.current_preview = ImageTk.PhotoImage(img_resized)
            
            # 清除 Canvas 并绘制图片
            self.preview_canvas.delete("all")
            # 计算居中位置 + 偏移
            x = canvas_w // 2 + self.preview_offset[0]
            y = canvas_h // 2 + self.preview_offset[1]
            
            self.preview_canvas.create_image(x, y, image=self.current_preview, anchor="center")
        except Exception as e:
            self.preview_canvas.delete("all")
            self.preview_canvas.create_text(175, 87, text="无法加载图片", fill=COLORS['text_dim'])
    
    def on_preview_scroll(self, event):
        """鼠标滚轮缩放预览图"""
        if not self.current_img_path:
            return
        
        # 滚轮向上放大，向下缩小
        if event.delta > 0:
            self.preview_scale = min(5.0, self.preview_scale * 1.2)
        else:
            self.preview_scale = max(0.3, self.preview_scale / 1.2)
        
        self._update_preview_image()
    
    def on_preview_drag_start(self, event):
        """开始拖拽"""
        self.drag_start = [event.x, event.y]
    
    def on_preview_drag(self, event):
        """拖拽移动图片"""
        if not self.current_img_path:
            return
        
        dx = event.x - self.drag_start[0]
        dy = event.y - self.drag_start[1]
        self.drag_start = [event.x, event.y]
        
        self.preview_offset[0] += dx
        self.preview_offset[1] += dy
        
        self._update_preview_image()
    
    def show_image_tags(self, idx):
        """显示指定图片的标签"""
        if idx < 0 or idx >= len(self.image_files):
            return
        
        img_name, txt_path = self.image_files[idx]
        self.single_tag_box.delete("1.0", "end")
        
        try:
            with open(txt_path, 'r', encoding='utf-8') as f:
                tags = [t.strip() for t in f.read().split(',') if t.strip()]
            for i, tag in enumerate(tags):
                self.single_tag_box.insert("end", f"{i:2d}. {tag}\n")
        except:
            self.single_tag_box.insert("end", "无法读取标签文件")
    
    def filter_tag_list(self):
        """过滤全部标签列表"""
        search = self.tag_search_var.get().lower()
        
        # 过滤
        if search:
            self.filtered_tags = [(tag, count) for tag, count in self.tag_counts.items() 
                                   if search in tag.lower()]
        else:
            self.filtered_tags = list(self.tag_counts.items())
        
        # 按次数降序排序
        self.filtered_tags.sort(key=lambda x: x[1], reverse=True)
        
        # 更新列表显示
        self.all_tags_box.delete("1.0", "end")
        for tag, count in self.filtered_tags:
            self.all_tags_box.insert("end", f"[{count:3d}] {tag}\n")
    
    def _save_for_undo(self, txt_path):
        """保存文件内容到撤销栈"""
        try:
            with open(txt_path, 'r', encoding='utf-8') as f:
                old_content = f.read()
            self.undo_stack.append((txt_path, old_content))
            # 限制撤销栈大小
            if len(self.undo_stack) > 100:
                self.undo_stack.pop(0)
            self.log(f"[撤销] 已保存状态，栈深度: {len(self.undo_stack)}")
        except Exception as e:
            self.log(f"[撤销] 保存失败: {e}")
    
    def undo_tag_change(self):
        """撤销上一次标签修改"""
        if not self.undo_stack:
            messagebox.showinfo("提示", "没有可撤销的操作")
            return
        
        txt_path, old_content = self.undo_stack.pop()
        try:
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(old_content)
            self.log(f"[标签管理器] 已撤销修改: {os.path.basename(txt_path)}")
            self.log(f"[撤销] 剩余可撤销: {len(self.undo_stack)}")
            # 刷新显示
            if self.current_image_idx >= 0:
                self.show_image_tags(self.current_image_idx)
            # 不重新扫描整个文件夹，只刷新标签统计
            self._refresh_tag_counts()
        except Exception as e:
            messagebox.showerror("错误", f"撤销失败: {e}")
    
    def _refresh_tag_counts(self):
        """刷新标签统计（不重新扫描图片列表）"""
        self.tag_counts.clear()
        for _, txt_path in self.image_files:
            try:
                with open(txt_path, 'r', encoding='utf-8') as f:
                    tags = [t.strip() for t in f.read().split(',') if t.strip()]
                self.tag_counts.update(tags)
            except:
                pass
        self.filter_tag_list()
        self.tag_count_label.configure(text=f"{len(self.image_files)} 图 / {len(self.tag_counts)} 标签")
    
    def add_tag_to_selected(self):
        """添加标签到选中的图片"""
        new_tag = self.manager_add_entry.get().strip()
        if not new_tag:
            messagebox.showwarning("警告", "请输入要添加的标签")
            return
        
        if self.current_image_idx < 0:
            messagebox.showwarning("警告", "请先选择一张图片")
            return
        
        _, txt_path = self.image_files[self.current_image_idx]
        position = self.manager_pos_var.get()
        
        try:
            with open(txt_path, 'r', encoding='utf-8') as f:
                tags = [t.strip() for t in f.read().split(',') if t.strip()]
            
            # 避免重复添加
            if new_tag in tags:
                messagebox.showinfo("提示", f"标签 '{new_tag}' 已存在")
                return
            
            # 保存撤销状态
            self._save_for_undo(txt_path)
            
            # 根据位置插入
            if position == "start":
                tags.insert(0, new_tag)
            elif position == "end":
                tags.append(new_tag)
            elif position == "index":
                try:
                    idx = int(self.manager_index_entry.get())
                    idx = max(0, min(idx, len(tags)))
                    tags.insert(idx, new_tag)
                except:
                    tags.append(new_tag)
            
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(', '.join(tags))
            
            self.show_image_tags(self.current_image_idx)
            self.log(f"[标签管理器] 已添加标签: {new_tag}")
        except Exception as e:
            messagebox.showerror("错误", f"添加标签失败: {e}")
    
    def batch_add_tag(self):
        """批量添加标签到所有图片"""
        new_tag = self.manager_add_entry.get().strip()
        if not new_tag:
            messagebox.showwarning("警告", "请输入要添加的标签")
            return
        
        if not self.image_files:
            messagebox.showwarning("警告", "请先扫描文件夹")
            return
        
        if not messagebox.askyesno("确认批量添加", f"确定要将标签 '{new_tag}' 添加到所有 {len(self.image_files)} 张图片吗？"):
            return
        
        position = self.manager_pos_var.get()
        added_count = 0
        
        for _, txt_path in self.image_files:
            try:
                with open(txt_path, 'r', encoding='utf-8') as f:
                    tags = [t.strip() for t in f.read().split(',') if t.strip()]
                
                if new_tag in tags:
                    continue  # 已存在则跳过
                
                # 保存撤销状态
                self._save_for_undo(txt_path)
                
                if position == "start":
                    tags.insert(0, new_tag)
                elif position == "end":
                    tags.append(new_tag)
                elif position == "index":
                    try:
                        idx = int(self.manager_index_entry.get())
                        idx = max(0, min(idx, len(tags)))
                        tags.insert(idx, new_tag)
                    except:
                        tags.append(new_tag)
                
                with open(txt_path, 'w', encoding='utf-8') as f:
                    f.write(', '.join(tags))
                added_count += 1
            except:
                pass
        
        self.log(f"[标签管理器] 批量添加标签 '{new_tag}' 到 {added_count} 个文件")
        messagebox.showinfo("完成", f"已将标签添加到 {added_count} 个文件\n可多次点击撤销恢复")
        self.scan_folder_images()
    
    def move_tag_up(self):
        """将选中的标签上移"""
        self._move_tag(-1)
    
    def move_tag_down(self):
        """将选中的标签下移"""
        self._move_tag(1)
    
    def _move_tag(self, direction):
        """移动标签位置"""
        if self.current_image_idx < 0:
            messagebox.showwarning("警告", "请先选择一张图片")
            return
        
        try:
            selected = self.single_tag_box.selection_get()
        except:
            messagebox.showwarning("警告", "请选中要移动的标签")
            return
        
        # 获取选中的第一个标签
        tag_to_move = None
        for line in selected.strip().split('\n'):
            if '. ' in line:
                tag_to_move = line.split('. ', 1)[1].strip()
                break
        
        if not tag_to_move:
            return
        
        _, txt_path = self.image_files[self.current_image_idx]
        
        try:
            with open(txt_path, 'r', encoding='utf-8') as f:
                tags = [t.strip() for t in f.read().split(',') if t.strip()]
            
            if tag_to_move not in tags:
                return
            
            idx = tags.index(tag_to_move)
            new_idx = idx + direction
            
            if 0 <= new_idx < len(tags):
                # 保存撤销状态
                self._save_for_undo(txt_path)
                
                tags[idx], tags[new_idx] = tags[new_idx], tags[idx]
                
                with open(txt_path, 'w', encoding='utf-8') as f:
                    f.write(', '.join(tags))
                
                self.show_image_tags(self.current_image_idx)
                
                # 保持选中状态：选中移动后的标签行
                line_num = new_idx + 1  # 1-indexed
                self.single_tag_box.tag_add("sel", f"{line_num}.0", f"{line_num}.end")
                self.single_tag_box.see(f"{line_num}.0")
        except Exception as e:
            messagebox.showerror("错误", f"移动标签失败: {e}")
    
    def delete_selected_tags(self):
        """从当前图片删除选中的标签"""
        if self.current_image_idx < 0:
            messagebox.showwarning("警告", "请先选择一张图片")
            return
        
        try:
            selected = self.single_tag_box.selection_get()
        except:
            messagebox.showwarning("警告", "请在中间栏选中要删除的标签")
            return
        
        # 解析选中的标签
        tags_to_delete = []
        for line in selected.strip().split('\n'):
            if '. ' in line:
                tag = line.split('. ', 1)[1].strip()
                if tag:
                    tags_to_delete.append(tag)
        
        if not tags_to_delete:
            return
        
        _, txt_path = self.image_files[self.current_image_idx]
        
        try:
            # 保存撤销状态
            self._save_for_undo(txt_path)
            
            with open(txt_path, 'r', encoding='utf-8') as f:
                tags = [t.strip() for t in f.read().split(',') if t.strip()]
            
            new_tags = [t for t in tags if t not in tags_to_delete]
            
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(', '.join(new_tags))
            
            self.show_image_tags(self.current_image_idx)
            self.log(f"[标签管理器] 已删除 {len(tags_to_delete)} 个标签")
        except Exception as e:
            messagebox.showerror("错误", f"删除标签失败: {e}")
    
    def batch_delete_tags(self):
        """批量删除标签（从全部图片中删除选中的标签）"""
        try:
            selected = self.all_tags_box.selection_get()
        except:
            messagebox.showwarning("警告", "请在右侧栏选中要批量删除的标签")
            return
        
        # 解析选中的标签
        tags_to_delete = []
        for line in selected.strip().split('\n'):
            if ']' in line:
                tag = line.split(']', 1)[1].strip()
                if tag:
                    tags_to_delete.append(tag)
        
        if not tags_to_delete:
            return
        
        if not messagebox.askyesno("确认批量删除", 
                                   f"确定要从所有图片中删除以下 {len(tags_to_delete)} 个标签吗？\n\n" + 
                                   "\n".join(tags_to_delete[:10]) + 
                                   (f"\n... 等共 {len(tags_to_delete)} 个" if len(tags_to_delete) > 10 else "")):
            return
        
        folder = self.manager_folder_entry.get().strip()
        modified_count = 0
        
        for _, txt_path in self.image_files:
            try:
                with open(txt_path, 'r', encoding='utf-8') as f:
                    tags = [t.strip() for t in f.read().split(',') if t.strip()]
                new_tags = [t for t in tags if t not in tags_to_delete]
                if len(new_tags) != len(tags):
                    # 保存撤销状态
                    self._save_for_undo(txt_path)
                    with open(txt_path, 'w', encoding='utf-8') as f:
                        f.write(', '.join(new_tags))
                    modified_count += 1
            except:
                pass
        
        self.log(f"[标签管理器] 已从 {modified_count} 个文件中批量删除 {len(tags_to_delete)} 个标签")
        messagebox.showinfo("完成", f"已从 {modified_count} 个文件中删除标签\n可多次点击撤销恢复")
        self.scan_folder_images()
    
    def create_advanced_tab(self):
        """高级选项卡"""
        tab = self.tab_advanced
        
        ctk.CTkLabel(tab, text="⚙️ 高级设置", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=10, pady=(10, 8))
        
        # 打标模型
        model_frame = ctk.CTkFrame(tab, fg_color="transparent")
        model_frame.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(model_frame, text="打标模型:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.tagging_model_var = ctk.StringVar(value="wd14_v3_swinv2")
        models = ['wd14_v3_swinv2', 'wd14_v3_convnext', 'wd14_v3_vit', 'deepdanbooru', 'mldanbooru']
        ctk.CTkOptionMenu(model_frame, variable=self.tagging_model_var, values=models,
                          width=150, height=28, fg_color=COLORS['bg_card']).pack(side="left", padx=(8, 0))
        
        # 阈值设置（滑条）
        thresh_frame = ctk.CTkFrame(tab, fg_color="transparent")
        thresh_frame.pack(fill="x", padx=10, pady=8)
        ctk.CTkLabel(thresh_frame, text="通用阈值:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.general_thresh_var = ctk.DoubleVar(value=0.35)
        ctk.CTkSlider(thresh_frame, from_=0.1, to=0.9, number_of_steps=80,
                      variable=self.general_thresh_var, width=80,
                      command=self._update_general_thresh_label).pack(side="left", padx=5)
        self.general_thresh_label = ctk.CTkLabel(thresh_frame, text="0.35", font=ctk.CTkFont(size=11), width=35)
        self.general_thresh_label.pack(side="left")
        
        ctk.CTkLabel(thresh_frame, text="角色阈值:", font=ctk.CTkFont(size=11)).pack(side="left", padx=(10, 0))
        self.char_thresh_var = ctk.DoubleVar(value=0.85)
        ctk.CTkSlider(thresh_frame, from_=0.1, to=0.99, number_of_steps=89,
                      variable=self.char_thresh_var, width=80,
                      command=self._update_char_thresh_label).pack(side="left", padx=5)
        self.char_thresh_label = ctk.CTkLabel(thresh_frame, text="0.85", font=ctk.CTkFont(size=11), width=35)
        self.char_thresh_label.pack(side="left")
        
        # 延时控制（每张图片前额外延时，秒）
        rate_frame = ctk.CTkFrame(tab, fg_color="transparent")
        rate_frame.pack(fill="x", padx=10, pady=8)
        ctk.CTkLabel(rate_frame, text="延时(秒):", font=ctk.CTkFont(size=11)).pack(side="left")
        # 默认 0 = 不额外 sleep，满速
        self.crawl_rate_var = ctk.DoubleVar(value=0.0)
        ctk.CTkSlider(rate_frame, from_=0.0, to=2.0, number_of_steps=40,
                      variable=self.crawl_rate_var, width=100,
                      command=self._update_crawl_rate_label).pack(side="left", padx=5)
        self.crawl_rate_label = ctk.CTkLabel(rate_frame, text="0.00 s", font=ctk.CTkFont(size=11), width=70)
        self.crawl_rate_label.pack(side="left")
        ctk.CTkLabel(rate_frame, text="（0-2 秒，0 = 不延时）", font=ctk.CTkFont(size=10), 
                     text_color=COLORS['text_dim']).pack(side="left", padx=(5, 0))
        
        # API 配置
        ctk.CTkLabel(tab, text="🔑 API 配置", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS['accent']).pack(anchor="w", padx=10, pady=(15, 8))
        
        # Danbooru
        db_frame = ctk.CTkFrame(tab, fg_color="transparent")
        db_frame.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(db_frame, text="Danbooru用户:", font=ctk.CTkFont(size=11), width=90).pack(side="left")
        self.username_entry = ctk.CTkEntry(db_frame, fg_color=COLORS['bg_card'],
                                            border_color=COLORS['border'], height=28, show="*")
        self.username_entry.pack(side="left", fill="x", expand=True)
        self.username_entry.insert(0, self.saved_config.get('danbooru_username', ''))
        
        key_frame = ctk.CTkFrame(tab, fg_color="transparent")
        key_frame.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(key_frame, text="API Key:", font=ctk.CTkFont(size=11), width=90).pack(side="left")
        self.apikey_entry = ctk.CTkEntry(key_frame, fg_color=COLORS['bg_card'],
                                          border_color=COLORS['border'], height=28, show="*")
        self.apikey_entry.pack(side="left", fill="x", expand=True)
        self.apikey_entry.insert(0, self.saved_config.get('danbooru_api_key', ''))
        
        hf_frame = ctk.CTkFrame(tab, fg_color="transparent")
        hf_frame.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(hf_frame, text="HF Token:", font=ctk.CTkFont(size=11), width=90).pack(side="left")
        self.hf_token_entry = ctk.CTkEntry(hf_frame, fg_color=COLORS['bg_card'],
                                            border_color=COLORS['border'], height=28, show="*")
        self.hf_token_entry.pack(side="left", fill="x", expand=True)
        self.hf_token_entry.insert(0, self.saved_config.get('hf_token', ''))
        
        # Pixiv refresh_token
        pixiv_frame = ctk.CTkFrame(tab, fg_color="transparent")
        pixiv_frame.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(pixiv_frame, text="Pixiv Token:", font=ctk.CTkFont(size=11), width=90).pack(side="left")
        self.pixiv_token_entry = ctk.CTkEntry(pixiv_frame, fg_color=COLORS['bg_card'],
                                               border_color=COLORS['border'], height=28, show="*")
        self.pixiv_token_entry.pack(side="left", fill="x", expand=True)
        self.pixiv_token_entry.insert(0, self.saved_config.get('pixiv_token', ''))
        ctk.CTkLabel(tab, text="💡 Pixiv refresh_token 用于 Pixiv 数据源", 
                     font=ctk.CTkFont(size=10), text_color=COLORS['text_dim']).pack(anchor="w", padx=15)
        
        # 按钮区域
        btn_frame = ctk.CTkFrame(tab, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=(15, 5))
        ctk.CTkButton(btn_frame, text="💾 保存配置", height=32, width=100, fg_color=COLORS['success'],
                      command=self.save_current_config).pack(side="left")
        ctk.CTkButton(btn_frame, text="🔄 恢复默认", height=32, width=100, fg_color=COLORS['bg_card'],
                      hover_color=COLORS['border'], command=self.reset_to_defaults).pack(side="left", padx=(10, 0))
    
    def on_tab_change(self):
        """选项卡切换时更新按钮显示"""
        current_tab = self.tabview.get()
        
        # 标签管理器选项卡下禁用开始任务按钮
        if current_tab == "📊 管理":
            self.start_btn.configure(state="disabled", fg_color=COLORS['bg_card'])
        else:
            self.start_btn.configure(state="normal", fg_color=COLORS['primary'])
        
        # 仅标签处理模式下禁用图像选项卡
        mode = self.mode_var.get()
        if mode == "tag_only":
            self.tabview._segmented_button._buttons_dict["🖼️ 图像"].configure(state="disabled")
        else:
            self.tabview._segmented_button._buttons_dict["🖼️ 图像"].configure(state="normal")
    
    def create_right_panel(self):
        """创建右侧日志面板"""
        # 标题
        header = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 10))
        
        ctk.CTkLabel(
            header,
            text="📋 运行日志",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS['text']
        ).pack(side="left")
        
        ctk.CTkButton(
            header,
            text="清空",
            width=60,
            height=28,
            font=ctk.CTkFont(size=11),
            fg_color=COLORS['bg_card'],
            hover_color=COLORS['border'],
            command=self.clear_log
        ).pack(side="right")
        
        # 日志文本框
        self.log_text = ctk.CTkTextbox(
            self.right_panel,
            fg_color=COLORS['bg_card'],
            text_color=COLORS['text'],
            font=ctk.CTkFont(family="Consolas", size=11),
            corner_radius=10,
            border_width=1,
            border_color=COLORS['border']
        )
        self.log_text.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # 欢迎信息
        self.log("欢迎使用 Danbooru 图片爬取工具！")
        self.log("选择工作模式，配置参数，然后点击「开始任务」")
        self.log("-" * 50)
    
    # ==================== 事件处理 ====================
    
    def on_mode_change(self):
        """模式切换"""
        mode = self.mode_var.get()
        
        # 先隐藏所有动态控件
        self.source_frame.pack_forget()
        self.tag_frame.pack_forget()
        self.char_list_frame.pack_forget()
        self.local_input_frame.pack_forget()
        self.output_frame.pack_forget()
        self.num_frame.pack_forget()
        self.local_limit_frame.pack_forget()
        
        if mode == "download":
            # 下载模式：数据源 + 搜索标签 + 角色列表 + 输出目录 + 数量限制
            self.source_frame.pack(fill="x", padx=10, pady=(8, 3), after=self.path_label)
            self.tag_frame.pack(fill="x", padx=10, pady=3, after=self.source_frame)
            self.char_list_frame.pack(fill="x", padx=10, pady=3, after=self.tag_frame)
            self.output_frame.pack(fill="x", padx=10, pady=3, after=self.char_list_frame)
            self.num_frame.pack(fill="x", padx=10, pady=(10, 3), after=self.output_frame)
        elif mode == "local_process":
            # 本地处理模式：输入文件夹 + 输出目录 + 可选数量限制
            self.local_input_label.configure(text="输入文件夹:")
            self.local_input_frame.pack(fill="x", padx=10, pady=3, after=self.path_label)
            self.output_frame.pack(fill="x", padx=10, pady=3, after=self.local_input_frame)
            self.local_limit_frame.pack(fill="x", padx=10, pady=(10, 3), after=self.output_frame)
        else:  # tag_only
            # 仅标签模式：只需要处理文件夹（原地处理，无输出目录和数量限制）
            self.local_input_label.configure(text="处理文件夹:")
            self.local_input_frame.pack(fill="x", padx=10, pady=3, after=self.path_label)
        
        # 仅标签处理模式下禁用图像选项卡
        if mode == "tag_only":
            self.tabview._segmented_button._buttons_dict["🖼️ 图像"].configure(state="disabled")
        else:
            self.tabview._segmented_button._buttons_dict["🖼️ 图像"].configure(state="normal")
    
    def on_source_change(self, source):
        """数据源切换"""
        hints = {
            "Danbooru": "需要API Key（可选）。标签用下划线，如 hatsune_miku。",
            "Safebooru": "全年龄，无需账号。标签同 Danbooru。",
            "Yande": "高质量壁纸，无需账号。标签同 Danbooru。",
            "TBIB": "无需账号。标签同 Danbooru。",
            "Xbooru": "无需账号。标签同 Danbooru。",
            "WallHaven": "壁纸站，无需账号。输入英文关键词，如 'anime girl'。",
            "Pixiv搜索": "需要 refresh_token。输入日文/英文关键词，如 '初音ミク'。",
            "Pixiv用户": "需要 refresh_token。输入数字用户ID。",
            "Duitang": "堆糖，中文关键词搜索，例如 '原神 菲米尼'。"
        }
        placeholders = {
            "Danbooru": "hatsune_miku",
            "Safebooru": "hatsune_miku",
            "Yande": "hatsune_miku",
            "TBIB": "hatsune_miku",
            "Xbooru": "hatsune_miku",
            "WallHaven": "anime girl",
            "Pixiv搜索": "初音ミク",
            "Pixiv用户": "用户ID（数字）",
            "Duitang": "初音未来"
        }
        self.source_hint.configure(text=hints.get(source, ""))
        self.tag_entry.configure(placeholder_text=placeholders.get(source, "hatsune_miku"))
    
    def browse_output(self):
        path = filedialog.askdirectory()
        if path:
            self.output_entry.delete(0, "end")
            self.output_entry.insert(0, path)
    
    def browse_local_input(self):
        path = filedialog.askdirectory()
        if path:
            self.local_input_entry.delete(0, "end")
            self.local_input_entry.insert(0, path)
    
    def open_output(self):
        path = self.output_entry.get().strip()
        if not path:
            messagebox.showinfo("提示", "请先设置输出目录")
            return
        # 相对路径转绝对路径（相对于当前工作目录）
        if not os.path.isabs(path):
            path = os.path.abspath(path)
        if os.path.exists(path):
            os.startfile(path)
        else:
            # 目录不存在，询问是否创建
            if messagebox.askyesno("提示", f"目录不存在:\n{path}\n\n是否创建？"):
                os.makedirs(path, exist_ok=True)
                os.startfile(path)
    
    def _update_hair_eyes_label(self, value):
        """更新删除比例标签"""
        self.hair_eyes_label.configure(text=f"{int(float(value))}%")
    
    def _update_min_size_from_slider(self, value):
        """从滑条更新最小尺寸"""
        int_val = int(float(value))
        # 对齐到8的倍数
        int_val = (int_val // 8) * 8
        self.min_size_str_var.set(str(int_val))
    
    def _update_min_size_from_entry(self, *args):
        """从输入框更新最小尺寸"""
        value = self.min_size_str_var.get()
        # 过滤非数字
        filtered = ''.join(c for c in value if c.isdigit())
        if filtered != value:
            self.min_size_str_var.set(filtered)
            return
        if filtered:
            int_val = int(filtered)
            # 限制范围
            int_val = max(256, min(2048, int_val))
            self.min_size_var.set(int_val)
    
    def _adjust_min_size(self, delta):
        """调整最小尺寸"""
        try:
            current = int(self.min_size_str_var.get() or "800")
        except:
            current = 800
        new_val = max(256, min(2048, current + delta))
        self.min_size_var.set(new_val)
        self.min_size_str_var.set(str(new_val))
    
    def _update_general_thresh_label(self, value):
        """更新通用阈值标签"""
        self.general_thresh_label.configure(text=f"{float(value):.2f}")
    
    def _update_char_thresh_label(self, value):
        """更新角色阈值标签"""
        self.char_thresh_label.configure(text=f"{float(value):.2f}")
    
    def _update_crawl_rate_label(self, value):
        """更新延时标签"""
        self.crawl_rate_label.configure(text=f"{float(value):.2f} s")
    
    def _validate_max_images(self, *args):
        """验证最大数量输入，只允许正整数"""
        self._validate_number_input(self.max_images_var)
    
    def _validate_number_input(self, var):
        """通用数字输入验证，只允许正整数"""
        value = var.get()
        # 过滤非数字字符
        filtered = ''.join(c for c in value if c.isdigit())
        if filtered != value:
            var.set(filtered)
    
    def reset_to_defaults(self):
        """恢复默认配置（仅保留API密钥和用户名）"""
        # 基本选项 - 清空路径和恢复数据源
        self.tag_entry.delete(0, "end")
        self.char_list_text.delete("1.0", "end")  # 清空角色列表
        self.local_input_entry.delete(0, "end")
        self.output_entry.delete(0, "end")
        self.mode_var.set("download")
        self.source_var.set("Danbooru")
        self.on_source_change("Danbooru")
        self.on_mode_change()

        # 其他选项使用“单人裁剪预设”作为默认
        self.apply_single_crop_preset()

        # 文本类输入恢复为空
        self.add_tag_entry.delete(0, "end")
        self.delete_tags_entry.delete(0, "end")
        self.max_images_var.set("200")
        self.local_max_var.set("1000")  # 本地数量限制
        self.local_limit_var.set(False)
        
        self.log("[配置] 已恢复默认设置（仅保留API密钥和用户名）")
    
    def apply_single_crop_preset(self):
        """单人裁剪预设：适合从网站下载并裁剪成单人图的配置"""
        # 模式与数据源
        self.mode_var.set("download")
        self.on_mode_change()
        self.source_var.set("Danbooru")
        self.on_source_change("Danbooru")

        # 图像选项：开启过滤 + 去重 + 人像裁剪 + CCIP，只处理图片
        self.mode_convert_var.set(True)
        self.no_mono_var.set(True)
        self.class_filter_var.set(True)
        self.filter_similar_var.set(True)
        self.ccip_var.set(True)
        self.person_split_var.set(True)
        self.random_name_var.set(True)
        self.mirror_var.set(False)
        self.rating_var.set("all")
        self.min_size_var.set(800)
        self.min_size_str_var.set("800")
        self.process_mode_var.set("image")
        self.format_var.set(".jpg")

        # 标签选项：适合训练用的清理
        self.clean_meta_var.set(True)
        self.remove_underline_var.set(True)
        self.escape_tag_var.set(True)
        self.delete_hair_eyes_var.set(True)
        self.hair_eyes_ratio_var.set(33)
        self._update_hair_eyes_label(33)
        self.add_folder_name_var.set(True)
        self.recursive_var.set(False)
        self.conflict_var.set("ignore")

        # WD14 打标：开启
        self.enable_tagging_var.set(True)
        self.tagging_model_var.set("wd14_v3_swinv2")
        self.general_thresh_var.set(0.35)
        self._update_general_thresh_label(0.35)
        self.char_thresh_var.set(0.85)
        self._update_char_thresh_label(0.85)

        # 额外延时：0 秒，满速
        self.crawl_rate_var.set(0.0)
        self._update_crawl_rate_label(0.0)

        self.log("[预设] 已应用单人裁剪预设")

    def apply_danbooru_tag_preset(self):
        """Danbooru 标签+图片预设：只下载图片和标签，不裁剪/打标"""
        # 模式与数据源
        self.mode_var.set("download")
        self.on_mode_change()
        self.source_var.set("Danbooru")
        self.on_source_change("Danbooru")

        # 图像选项：基础过滤 + 去重，关闭 CCIP 和人像裁剪，只处理图片
        self.mode_convert_var.set(True)
        self.no_mono_var.set(True)
        self.class_filter_var.set(True)
        self.filter_similar_var.set(True)
        self.ccip_var.set(False)
        self.person_split_var.set(False)
        self.random_name_var.set(True)
        self.mirror_var.set(False)
        self.rating_var.set("all")
        self.min_size_var.set(800)
        self.min_size_str_var.set("800")
        self.process_mode_var.set("image")
        self.format_var.set(".jpg")

        # 标签选项：只做基础清理，不删发色瞳色，不按文件夹名加标签
        self.clean_meta_var.set(True)
        self.remove_underline_var.set(True)
        self.escape_tag_var.set(True)
        self.delete_hair_eyes_var.set(False)
        self.hair_eyes_ratio_var.set(1)
        self._update_hair_eyes_label(1)
        self.add_folder_name_var.set(False)
        self.recursive_var.set(False)
        self.conflict_var.set("ignore")

        # WD14 打标：关闭
        self.enable_tagging_var.set(False)

        # 额外延时：0 秒
        self.crawl_rate_var.set(0.0)
        self._update_crawl_rate_label(0.0)

        self.log("[预设] 已应用 Danbooru 标签+图片预设（不裁剪、不打标、不删发色瞳色）")

    def log(self, msg):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
    
    def clear_log(self):
        self.log_text.delete("1.0", "end")
    
    def save_current_config(self):
        """保存当前配置到 config.json"""
        config = {
            'base_output_dir': self.output_entry.get().strip(),
            'danbooru_username': self.username_entry.get().strip(),
            'danbooru_api_key': self.apikey_entry.get().strip(),
            'hf_token': self.hf_token_entry.get().strip(),
            'pixiv_token': self.pixiv_token_entry.get().strip(),
            'max_images': int(self.max_images_entry.get() or 100),
            'min_size': self.min_size_var.get(),
            'save_format': self.format_var.get(),
        }
        if save_config(config):
            self.saved_config = config
            messagebox.showinfo("成功", f"配置已保存到:\n{CONFIG_FILE}")
            self.log(f"[配置] 已保存到 {CONFIG_FILE}")
        else:
            messagebox.showerror("错误", "保存配置失败")
    
    def get_config(self):
        """获取当前配置"""
        mode = self.mode_var.get()
        
        try:
            max_images = int(self.max_images_entry.get())
        except:
            max_images = 100
        
        min_size = self.min_size_var.get()
        
        general_threshold = self.general_thresh_var.get()
        character_threshold = self.char_thresh_var.get()
        
        # 处理添加标签（支持 index 位置）
        add_tag = self.add_tag_entry.get().strip()
        auto_add_tags = []
        if add_tag:
            position = self.tag_position_var.get()
            if position == "index":
                try:
                    idx = int(self.tag_index_entry.get())
                    auto_add_tags = [(add_tag, idx)]
                except:
                    auto_add_tags = [(add_tag, 0)]
            else:
                auto_add_tags = [(add_tag, position)]
        
        # 本地模式数量限制
        local_limit_enabled = self.local_limit_var.get() if mode == 'local_process' else False
        try:
            local_max_images = int(self.local_max_entry.get())
        except:
            local_max_images = 1000
        
        # 发色瞳色删除比例（删除比例% -> 处理文件数的比例 1/n）
        # 例如：删除33% -> 处理33%的文件 -> 1/3的文件被处理
        delete_percent = self.hair_eyes_ratio_var.get()
        if delete_percent >= 100:
            hair_eyes_ratio = 1  # 100% -> 处理全部文件
        elif delete_percent <= 0:
            hair_eyes_ratio = 999  # 0% -> 几乎不处理
        else:
            # 删除33% -> 处理1/3的文件 -> ratio=3
            hair_eyes_ratio = max(1, round(100 / delete_percent))
        
        # 仅标签模式使用本地输入作为处理目录
        if mode == 'tag_only':
            tag_only_dir = self.local_input_entry.get().strip()
        else:
            tag_only_dir = self.output_entry.get().strip()
        
        return {
            'source_mode': mode,
            'data_source': self.source_var.get(),  # 数据源
            'character_tag': self.tag_entry.get().strip(),
            'base_output_dir': self.output_entry.get().strip(),
            'local_input_dir': self.local_input_entry.get().strip() if mode in ['local_process', 'tag_only'] else '',
            'local_output_dir': self.output_entry.get().strip(),
            'tag_only_dir': tag_only_dir,
            'max_images': max_images,
            'enable_ccip': self.ccip_var.get(),
            'filter_similar': self.filter_similar_var.get(),
            'auto_clean_meta': self.clean_meta_var.get(),
            'enable_person_split': self.person_split_var.get(),
            'no_monochrome': self.no_mono_var.get(),
            'random_filename': self.random_name_var.get(),
            'enable_mirror': self.mirror_var.get(),
            'rating_filter': self.rating_var.get(),
            'use_wd14_tagging': self.enable_tagging_var.get(),
            'remove_underline': self.remove_underline_var.get(),
            'min_size': min_size,
            'mode_convert': self.mode_convert_var.get(),
            'class_filter': self.class_filter_var.get(),
            'save_format': self.format_var.get(),
            'danbooru_username': self.username_entry.get().strip(),
            'danbooru_api_key': self.apikey_entry.get().strip(),
            'hf_token': self.hf_token_entry.get().strip(),
            'pixiv_token': self.pixiv_token_entry.get().strip(),
            'auto_add_tags': auto_add_tags,
            'delete_tags': self.delete_tags_entry.get().strip(),
            'delete_hair_eyes': self.delete_hair_eyes_var.get(),
            'hair_eyes_ratio': hair_eyes_ratio,
            'process_mode': self.process_mode_var.get(),
            'tagging_model': self.tagging_model_var.get(),
            'enable_tagging': self.enable_tagging_var.get(),
            'escape_tag': self.escape_tag_var.get(),
            'recursive': self.recursive_var.get(),
            'add_folder_name': self.add_folder_name_var.get(),
            'conflict_action': self.conflict_var.get(),
            'general_threshold': general_threshold,
            'character_threshold': character_threshold,
            'local_limit_enabled': local_limit_enabled,
            'local_max_images': local_max_images,
            'filter_similar_after_split': self.person_split_var.get() and self.filter_similar_var.get(),
            'crawl_delay': self.crawl_rate_var.get(),
        }
    
    def start_task(self):
        """开始任务"""
        if self.is_running:
            messagebox.showwarning("警告", "任务正在运行中")
            return
        
        config = self.get_config()
        mode = config['source_mode']
        
        # 获取角色列表（批量模式）
        char_list_text = self.char_list_text.get("1.0", "end").strip()
        character_list = parse_character_list(char_list_text) if char_list_text else []
        
        # 验证
        if mode == 'download':
            # 批量模式或单个模式至少要有一个
            if not config['character_tag'] and not character_list:
                messagebox.showerror("错误", "请输入搜索标签或角色列表")
                return
            if not config['base_output_dir']:
                messagebox.showerror("错误", "请选择输出目录")
                return
        elif mode == 'local_process':
            if not config['local_input_dir']:
                messagebox.showerror("错误", "请选择输入文件夹")
                return
            if not config['local_output_dir']:
                messagebox.showerror("错误", "请选择输出目录")
                return
        elif mode == 'tag_only':
            if not config['tag_only_dir']:
                messagebox.showerror("错误", "请选择处理文件夹")
                return
        
        self.is_running = True
        self.stop_requested = False
        self.start_btn.pack_forget()
        self.stop_btn.pack(side="right")
        self.clear_log()
        
        def run():
            try:
                if mode == 'download' and character_list:
                    # 批量模式：轮流爬取多个角色
                    self.log(f"📋 批量模式：共 {len(character_list)} 个角色")
                    run_batch_crawl(config, character_list, self.log, lambda: self.stop_requested)
                else:
                    # 单个模式
                    run_crawl(config, self.log, lambda: self.stop_requested)
            except Exception as e:
                if not self.stop_requested:
                    self.log(f"\n❌ 错误: {str(e)}")
            finally:
                # 在 UI 线程中重置状态
                def reset_ui():
                    self.is_running = False
                    was_stopped = self.stop_requested
                    self.stop_requested = False
                    self.stop_btn.configure(text="⏹️ 停止", state="normal")
                    self.stop_btn.pack_forget()
                    self.start_btn.pack(side="right")
                    if was_stopped:
                        self.log("\n⏹️ 任务已停止")
                self.after(0, reset_ui)
        
        Thread(target=run, daemon=True).start()
    
    def stop_task(self):
        """停止任务"""
        if self.is_running:
            self.stop_requested = True
            self.log("\n⏳ 正在停止任务...")
            self.stop_btn.configure(text="停止中...", state="disabled")


# ==================== 主入口 ====================

# 保留旧名称的别名，兼容性
ModernApp = WaifuGetterApp

def main():
    """GUI 入口函数"""
    app = WaifuGetterApp()
    app.mainloop()

if __name__ == "__main__":
    main()
