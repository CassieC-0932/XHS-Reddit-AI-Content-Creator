# 更新日志

## v2.1.0 · 2026-04-28

### 图片加载优化：防盗链问题修复

新增 `fetch_image_b64()` 函数，在渲染前将 `image_url` 预下载并转为 base64 Data URI 内嵌进 HTML，彻底解决 GitHub OG 图、Anthropic CDN 图等外部图片因防盗链导致的空白问题。

渲染流程变化：

```
之前：HTML <img src="https://...">  →  Playwright 渲染时网络请求被拒
现在：提前 requests 下载 → base64 内嵌 → Playwright 离线渲染
```

### 内容案例：Day 05 · AI 编程准则

> 话题来源：GitHub Trending ⭐ +29,944 本周  
> 仓库：[forrestchang/andrej-karpathy-skills](https://github.com/forrestchang/andrej-karpathy-skills)  
> 内容：Andrej Karpathy（特斯拉 AI 前负责人）总结的 AI 编程行为准则 CLAUDE.md

#### 封面

![封面](examples/day05/00_封面.png)

#### 01 · 是什么（含 GitHub 仓库预览图）

![是什么](examples/day05/01_是什么.png)

#### 02 · 官方原文（CLAUDE.md 关键原句）

![官方原文](examples/day05/02_官方原文.png)

#### 03 · 背后逻辑

![背后逻辑](examples/day05/03_背后逻辑.png)

#### 04 · 怎么用

![怎么用](examples/day05/04_怎么用.png)

#### 文案

> 这周有个仓库爆了——
>
> 一个叫 andrej-karpathy-skills 的 GitHub 项目，7天涨了近 3 万颗星。它只有一个文件：CLAUDE.md。
>
> 这个文件是有人从 Andrej Karpathy（特斯拉 AI 前负责人）的言论里提炼出来的，专门解决一个问题：为什么 AI 写的代码，总感觉「差那么一口气」？
>
> 原因其实很简单——AI 喜欢「表演勤奋」。你说改个变量名，它顺手重构了三个函数；你说修个 bug，它加了五个你没要的功能。
>
> CLAUDE.md 给 AI 装了 4 条行为准则：① 不确定就问，别瞎猜 ② 最少代码解决问题 ③ 只改必须改的 ④ 先定义「完成标准」再动手
>
> 把这个文件丢进项目根目录，Claude Code 会自动遵守，从此告别「AI 自由发挥」。
>
> 你有没有遇到过 AI 帮倒忙的经历 👇

---

## v2.0.0 · 2026-04-28

### 新增内容源：GitHub Trending

本次更新最大的变化是**内容源从 Reddit + HN 双源，扩展为 Reddit + HN + GitHub Trending 三源**。

#### 为什么加 GitHub Trending？

Reddit 热帖擅长捕捉「社区讨论」和「事件反应」，但对于**正在爆发的开源项目**不够敏感。  
GitHub Trending 直接反映开发者社区在投票——一个项目短时间内暴涨几千颗星，说明它解决了真实痛点，或者触动了某个集体情绪。这类内容在小红书上有天然的「数字佐证」（⭐ +10,000），比纯文字讨论更有说服力。

#### 技术细节

- 同时抓取 **Daily** 和 **Weekly** 两个维度，Daily 优先，Weekly 补充新项目
- 过滤条件：**3天内新增星标 ≥ 1,000**
- AI 相关判断：匹配 `llm / agent / rag / diffusion / transformer` 等 20+ 关键词
- GitHub 项目在综合排序中按新增星标额外加权（每 1,000 星 +1 分）

#### 来源展示对比

| 来源 | 代表内容 | 适合话题 |
|------|---------|---------|
| Reddit r/LocalLLaMA | 开发者吐槽、模型对比 | 深度技术讨论 |
| Hacker News | 行业评论、技术文章 | 有据可查的科技新闻 |
| **GitHub Trending** ✨ | 爆款开源项目 | 工具介绍、趋势分析 |

---

### 图文卡片新增：`quote` 类型

新增专门用于展示**官方原文引用**的卡片类型，适合做「有据可查」类内容。

特点：
- 等宽字体展示英文原句，增强可信度
- 深色来源栏标注出处（平台 + 日期）
- 中文注释加粗关键词
- 右下角「📄 以上均为官方原文」徽章

---

### 内容案例：Day 04 · 云端 AI 降级

> 话题来源：Reddit r/LocalLLaMA ⬆ 1,239  
> 原帖：*Anthropic admits to have made hosted models more stupid*  
> 原始资料：[Anthropic Engineering Blog · April 23, 2025](https://www.anthropic.com/engineering/april-23-postmortem)

本期内容共 5 张图 + 文案，完整展示了新版工作流的输出效果：

#### 封面

![封面](examples/day04/00_封面.png)

#### 01 · 事件还原（含来源配图）

![事件还原](examples/day04/01_事件还原.png)

#### 02 · 官方原文（新 quote 卡片类型）

![官方原文](examples/day04/02_官方原文.png)

#### 03 · 背后逻辑

![背后逻辑](examples/day04/03_背后逻辑.png)

#### 04 · 自保指南

![自保指南](examples/day04/04_自保指南.png)

#### 文案

> 上个月，我一个朋友一直在抱怨 Claude 变笨了。
>
> 她说：「明明上个月还能帮我写出挺好的代码，现在怎么感觉像换了个人？」
>
> 我以为她在瞎说。直到 Anthropic 官方发了一篇「事故报告」——
>
> 他们亲口承认了：3月4日，为了降低服务器延迟（说白了就是省钱），他们把 Claude 的「思考等级」从高悄悄调成了中。没有弹窗，没有邮件，没有任何通知。整整一个月后，用户投诉声音大到没法忽视，4月7日才悄悄改回来。
>
> 这件事让我想到一个很多人没意识到的事：我们花钱订阅的 AI，根本不是一个「固定产品」。它更像你租了间公寓，但房东可以在你不在家的时候把所有家具换掉，而你回来只是隐约觉得「哪里不太对」。
>
> 怎么自保？① 养成看官方 changelog 的习惯 ② 固定几道测试题，每隔一段时间对比 AI 的回答 ③ 至少了解开源模型是什么——不是要你变技术宅，只是作为一个付了钱的用户，要有这个意识。
>
> 你用 Claude 有没有发现过类似的变化？

---

## v1.0.0 · 2026-04-26

初始版本：Reddit + Hacker News 双源抓取，支持 `points` / `flow` / `grid` 三种卡片类型，Playwright 渲染 1080×1440 PNG。
