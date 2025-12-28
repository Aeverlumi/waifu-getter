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

# 安装依赖（推荐）
pip install -r requirements.txt
```

### waifuc 安装方式与可选 extras

本项目依赖的核心库是 [waifuc](https://github.com/deepghs/waifuc)。
`requirements.txt` 默认使用 **基础版** 安装方式：

```bash
pip install git+https://github.com/deepghs/waifuc.git@main#egg=waifuc
```

如果你有额外需求，可以按 waifuc 提供的 extras 进行安装：

- **基础版（默认）**：仅图片、标签等核心功能
  ```bash
  pip install git+https://github.com/deepghs/waifuc.git@main#egg=waifuc
  ```

- **GPU 版**：在可用 CUDA 的环境下，加速打标等算力相关操作
  ```bash
  pip install git+https://github.com/deepghs/waifuc.git@main#egg=waifuc[gpu]
  ```

- **视频版**：启用视频处理 / 拆帧支持
  ```bash
  pip install git+https://github.com/deepghs/waifuc.git@main#egg=waifuc[video]
  ```

- **GPU + 视频**：同时启用 GPU 加速与视频支持（适合本地高性能环境）
  ```bash
  pip install git+https://github.com/deepghs/waifuc.git@main#egg=waifuc[gpu,video]
  ```

> 注意：
> - extras 不是强制要求，`pip install -r requirements.txt` 只安装基础版，以提高安装成功率。
> - 如果你只需要图片，基础版已经足够；
> - 如果需要视频模式，请至少安装 `waifuc[video]` 或额外执行 `pip install av`；
> - GPU 相关依赖可能需要正确的 CUDA / 驱动环境，请根据 waifuc 官方文档配置。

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
