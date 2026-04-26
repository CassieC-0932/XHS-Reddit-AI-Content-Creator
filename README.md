# AI 知识每日一课 · 小红书图文生成器

从 Reddit / Hacker News 抓取 AI 热点内容，自动生成适配小红书的图文素材（封面 + 多张内容图 + 文案）。

## 效果预览

每套内容包含：
- **封面图**：渐变背景 + 主题词，吸引点击
- **事件还原**：带来源配图的要点卡片
- **官方原文**：关键引用 + 中文解读（证据卡）
- **背后逻辑**：流程图分析
- **自保指南**：四宫格实用建议
- **文案**：白话叙事风格，≤300字

## 快速开始

### 1. 安装依赖

```bash
pip3 install -r requirements.txt
python3 -m playwright install chromium
```

### 2. 抓取 Reddit 热帖

```bash
python3 fetch_reddit.py
```

从 `r/MachineLearning`、`r/LocalLLaMA`、`r/artificial`、`r/singularity` 以及 Hacker News 抓取本周高质量 AI 内容，综合热度与内容质量排序。

### 3. 在对话中选帖子 + 提炼内容

在 Claude Code 对话里告诉 Claude 选哪篇帖子，Claude 会直接提炼成图文结构并写入 `generate.py`。

### 4. 生成图片

```bash
python3 generate.py 4        # 生成第4天内容
python3 generate.py 1 5      # 批量生成第1~5天
python3 generate.py all      # 生成全部
```

输出在 `output/day{N}/` 文件夹，直接上传小红书。

## 卡片类型

| 类型 | 说明 |
|------|------|
| `points` | 要点卡片，支持嵌入来源图片 |
| `flow` | 流程图，适合讲逻辑链条 |
| `grid` | 四宫格，适合并列建议 |
| `quote` | 引用卡，展示英文原文 + 中文解读 |

## 配色系统

底色乳白（`#FFFBF0`），每日主题色不同：

| 主题 | 配色 |
|------|------|
| AI 入门系列 | 珊瑚红 `#FF6B6B` |
| 工具/产品   | 青绿 `#4ECDC4` |
| 模型/技术   | 紫色 `#7C3AED` |
| 行业动态    | 琥珀 `#F59E0B` |

## 内容来源

- [r/MachineLearning](https://reddit.com/r/MachineLearning)
- [r/LocalLLaMA](https://reddit.com/r/LocalLLaMA)
- [r/artificial](https://reddit.com/r/artificial)
- [Hacker News](https://news.ycombinator.com)

## 技术栈

- **Playwright** — 无头浏览器，将 HTML 卡片截图为 PNG
- **Requests + BeautifulSoup** — 抓取 Reddit / HN / 文章 OG 图
- **纯 CSS** — 所有卡片设计，无外部 UI 依赖

## 使用 Claude Code Skill

如果你安装了本项目的 Skill 文件，可以在 Claude Code 对话中直接输入：

```
/ai-xiaohongshu
```

Claude 会自动引导你完成整个工作流。
