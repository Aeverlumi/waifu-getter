"""
后处理脚本：删除/添加标签
用法：
  删除 meta 标签：python clean_meta_tags.py clean <图片文件夹路径>
  添加标签：python clean_meta_tags.py add <图片文件夹路径> <标签> [位置]
  
位置选项：
  start - 开头
  end - 结尾（默认）
  index:N - 第N个位置（0开始）
  before:标签名 - 在指定标签之前
  after:标签名 - 在指定标签之后
"""
import os
import sys
import re


def load_meta_tags(meta_tags_file):
    """加载 meta 标签列表"""
    meta_tags = set()
    if os.path.exists(meta_tags_file):
        with open(meta_tags_file, 'r', encoding='utf-8') as f:
            for line in f:
                tag = line.strip()
                if tag:
                    # 添加多种格式：原始、空格版、带转义括号版
                    meta_tags.add(tag)
                    meta_tags.add(tag.replace('_', ' '))
                    # 处理括号转义格式 (medium) -> \(medium\)
                    escaped = tag.replace('(', r'\(').replace(')', r'\)')
                    meta_tags.add(escaped)
                    meta_tags.add(escaped.replace('_', ' '))
    return meta_tags


def normalize_tag(tag):
    """标准化标签用于比较"""
    # 移除转义字符
    tag = tag.replace(r'\(', '(').replace(r'\)', ')')
    # 统一空格和下划线
    return tag.strip()


def clean_tags_in_file(txt_file, meta_tags, verbose=True):
    """清理单个 txt 文件中的冗余标签"""
    with open(txt_file, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    
    if not content:
        return 0
    
    # 分割标签
    if ',' in content:
        tags = [t.strip() for t in content.split(',')]
        separator = ', '
    else:
        tags = [t.strip() for t in content.split('\n')]
        separator = '\n'
    
    cleaned_tags = []
    removed_tags = []
    
    for tag in tags:
        tag_stripped = tag.strip()
        if not tag_stripped:
            continue
            
        # 标准化后检查
        tag_normalized = normalize_tag(tag_stripped)
        tag_with_underscore = tag_normalized.replace(' ', '_')
        tag_with_space = tag_normalized.replace('_', ' ')
        
        # 检查是否匹配 meta 标签
        is_meta = (tag_normalized in meta_tags or 
                   tag_with_underscore in meta_tags or 
                   tag_with_space in meta_tags or
                   tag_stripped in meta_tags)
        
        if is_meta:
            removed_tags.append(tag_stripped)
        else:
            cleaned_tags.append(tag_stripped)
    
    removed_count = len(removed_tags)
    if removed_count > 0:
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write(separator.join(cleaned_tags))
        if verbose:
            print(f"  {os.path.basename(txt_file)}: 删除 {removed_count} 个 -> {removed_tags}")
    
    return removed_count


def add_tag_to_file(txt_file, new_tag, position='end', verbose=True):
    """向单个 txt 文件添加标签"""
    with open(txt_file, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    
    if not content:
        tags = []
        separator = ', '
    elif ',' in content:
        tags = [t.strip() for t in content.split(',')]
        separator = ', '
    else:
        tags = [t.strip() for t in content.split('\n')]
        separator = '\n'
    
    # 检查标签是否已存在
    if new_tag in tags:
        return False
    
    # 根据位置插入
    if position == 'start':
        tags.insert(0, new_tag)
    elif position == 'end':
        tags.append(new_tag)
    elif position == 'center':
        idx = len(tags) // 2
        tags.insert(idx, new_tag)
    elif position.startswith('index:'):
        idx = int(position.split(':')[1])
        idx = min(idx, len(tags))
        tags.insert(idx, new_tag)
    elif position.startswith('before:'):
        target = position.split(':', 1)[1]
        for i, t in enumerate(tags):
            if normalize_tag(t) == normalize_tag(target) or t == target:
                tags.insert(i, new_tag)
                break
        else:
            tags.append(new_tag)  # 找不到就加到末尾
    elif position.startswith('after:'):
        target = position.split(':', 1)[1]
        for i, t in enumerate(tags):
            if normalize_tag(t) == normalize_tag(target) or t == target:
                tags.insert(i + 1, new_tag)
                break
        else:
            tags.append(new_tag)
    else:
        tags.append(new_tag)
    
    with open(txt_file, 'w', encoding='utf-8') as f:
        f.write(separator.join(tags))
    
    if verbose:
        print(f"  {os.path.basename(txt_file)}: 添加 '{new_tag}' 到 {position}")
    return True


def clean_folder(folder_path, meta_tags_file=None):
    """遍历文件夹，清理所有 txt 文件"""
    if meta_tags_file is None:
        # 包内使用同目录下的 danbooru_meta_tags.txt
        meta_tags_file = os.path.join(os.path.dirname(__file__), 'danbooru_meta_tags.txt')
    
    meta_tags = load_meta_tags(meta_tags_file)
    print(f"已加载 {len(meta_tags)} 个 meta 标签（含变体）")
    
    if not os.path.exists(folder_path):
        print(f"错误：文件夹不存在 - {folder_path}")
        return
    
    total_removed = 0
    file_count = 0
    
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith('.txt'):
                txt_path = os.path.join(root, file)
                removed = clean_tags_in_file(txt_path, meta_tags)
                total_removed += removed
                if removed > 0:
                    file_count += 1
    
    print(f"\n完成！共处理 {file_count} 个文件，删除 {total_removed} 个冗余标签")


def add_tag_to_folder(folder_path, new_tag, position='end'):
    """遍历文件夹，向所有 txt 文件添加标签"""
    if not os.path.exists(folder_path):
        print(f"错误：文件夹不存在 - {folder_path}")
        return
    
    added_count = 0
    
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith('.txt'):
                txt_path = os.path.join(root, file)
                if add_tag_to_file(txt_path, new_tag, position):
                    added_count += 1
    
    print(f"\n完成！共向 {added_count} 个文件添加标签 '{new_tag}'")


def print_usage():
    print("""用法：
  删除 meta 标签：python clean_meta_tags.py clean <图片文件夹路径>
  添加标签：python clean_meta_tags.py add <图片文件夹路径> <标签> [位置]
  
位置选项：
  start - 开头
  end - 结尾（默认）
  index:N - 第N个位置（0开始）
  before:标签名 - 在指定标签之前
  after:标签名 - 在指定标签之后
  
示例：
  python clean_meta_tags.py clean "D:\\AI date\\cyrene"
  python clean_meta_tags.py add "D:\\AI date\\cyrene" "1girl" start
  python clean_meta_tags.py add "D:\\AI date\\cyrene" "best quality" index:1
  python clean_meta_tags.py add "D:\\AI date\\cyrene" "masterpiece" before:1girl
""")


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print_usage()
        sys.exit(1)
    
    action = sys.argv[1].lower()
    folder_path = sys.argv[2]
    
    if action == 'clean':
        clean_folder(folder_path)
    elif action == 'add':
        if len(sys.argv) < 4:
            print("错误：添加标签需要指定标签名")
            print_usage()
            sys.exit(1)
        new_tag = sys.argv[3]
        position = sys.argv[4] if len(sys.argv) > 4 else 'end'
        add_tag_to_folder(folder_path, new_tag, position)
    else:
        print(f"未知操作：{action}")
        print_usage()
        sys.exit(1)
