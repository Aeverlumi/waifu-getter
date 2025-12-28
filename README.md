# Waifu-Getter

多站点二次元图像下载器，基于 [waifuc](https://github.com/deepghs/waifuc) 库。

## 功能特点

- **多站点支持**：Danbooru、Safebooru、Yande、TBIB、Xbooru、WallHaven、Pixiv、堆糖
- **图像处理**：去重、裁剪、过滤、尺寸调整
- **标签管理**：WD14 自动打标、标签清理、批量编辑
- **双模式运行**：
  - Windows：图形界面 (GUI)
  - Linux：命令行模式

## 安装

```bash
# 克隆仓库
git clone https://github.com/Aeverlumi/waifu-getter.git
cd waifu-getter

# 安装依赖
pip install -r requirements.txt
```

## 使用方法

### Windows (GUI)

```bash
python waifu_getter/run.py
# 或
python -m waifu_getter --gui
```

### Linux (命令行)

```bash
# 使用配置文件
python -m waifu_getter --config config.json

# 直接指定参数
python -m waifu_getter --tag "hatsune_miku" --source Danbooru --output ./output --max 50

# 查看帮助
python -m waifu_getter --help
```

### 配置文件

创建 `config.json`：

```json
{
  "data_source": "Danbooru",
  "character_tag": "hatsune_miku",
  "base_output_dir": "./output",
  "max_images": 100,
  "min_size": 800,
  "crawl_delay": 1.0
}
```

## 支持的数据源

| 站点 | 标签格式 | 说明 |
|------|----------|------|
| Danbooru | `tag_name` | 需要 API Key（可选） |
| Safebooru | `tag_name` | 全年龄，无需账号 |
| Yande | `tag_name` | 高质量壁纸 |
| TBIB | `tag_name` | 无需账号 |
| Xbooru | `tag_name` | 无需账号 |
| WallHaven | `关键词` | 壁纸站，英文关键词 |
| Pixiv搜索 | `关键词` | 需要 refresh_token |
| Pixiv用户 | `用户ID` | 需要 refresh_token |
| Duitang | `中文关键词` | 堆糖，中文搜索 |

## 依赖

- Python 3.8+
- waifuc
- customtkinter (GUI)
- Pillow

## 许可证

本项目采用 [AGPL-3.0](LICENSE) 许可证。

依赖项目：
- [waifuc](https://github.com/deepghs/waifuc) - MIT License

## 致谢

- 作者：牢流会莹 / [Aeverlumi](https://github.com/Aeverlumi)
- [DeepGHS/waifuc](https://github.com/deepghs/waifuc) - 核心爬取库
