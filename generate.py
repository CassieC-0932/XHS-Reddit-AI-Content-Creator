#!/usr/bin/env python3
"""
AI知识每日一课 · 小红书图文生成器
用法: python3 generate.py 1        # 生成第1天内容
      python3 generate.py 1 3      # 批量生成第1~3天
      python3 generate.py all      # 生成全部已有内容
"""

import asyncio
import base64
import sys
from pathlib import Path
from playwright.async_api import async_playwright
import requests as _requests

# ── 画布尺寸 (HTML × 2倍率 = PNG) ─────────────────────────────────
W, H = 540, 720   # → 输出 1080×1440 PNG（3:4 小红书推荐比例）

# ── 全局配色 ──────────────────────────────────────────────────────
BG     = "#FFFBF0"
TEXT   = "#1C1C2E"
MUTED  = "#8A8AAA"
BORDER = "#EDE0C4"

# ── 每日课程数据 ──────────────────────────────────────────────────
DAYS = {

    5: {
        "topic":    "AI 编程准则",
        "subtitle": "让 Claude 代码质量翻倍的一个文件",
        "emoji":    "🧑‍💻",
        "accent":   "#F59E0B",
        "slides": [
            {
                "type":      "points",
                "name":      "是什么",
                "image_url": "https://opengraph.githubassets.com/6c8d3da35b72c768d6852de10f227ab73d8c9b21d8ee3b529751f0b48d8ac9fb/forrestchang/andrej-karpathy-skills",
                "image_cap": "github.com/forrestchang/andrej-karpathy-skills · ⭐ 93.3k",
                "title":     "这个仓库解决什么问题？",
                "points": [
                    ("背景", "Andrej Karpathy（特斯拉 AI 前负责人）总结了 AI 写代码的常见坑"),
                    ("内容", "一个 CLAUDE.md 文件，4条行为准则，放进项目根目录就生效"),
                    ("热度", "本周新增 29,944 颗星 — 开发者社区一周内自发传播验证"),
                ],
                "highlight": "一个文件，让 AI 从「差不多先生」变成「精准执行者」"
            },
            {
                "type":        "quote",
                "name":        "官方原文",
                "source":      "github.com/forrestchang/andrej-karpathy-skills",
                "source_date": "CLAUDE.md",
                "title":       "它具体说了什么？",
                "quotes": [
                    (
                        "Don't assume. Don't hide confusion. Surface tradeoffs.",
                        "别瞎猜，别藏困惑，把权衡摆出来 — <b>不确定就直接问</b>"
                    ),
                    (
                        "Minimum code that solves the problem. Nothing speculative.",
                        "<b>最少代码解决问题</b>，不加没人要的功能，不写「以防万一」的代码"
                    ),
                    (
                        "Every changed line should trace directly to the user's request.",
                        "每一行改动都要能<b>直接对应到用户需求</b>，不「顺手优化」无关的东西"
                    ),
                ],
                "highlight": "核心：让 AI 像高级工程师一样思考，而不是表演勤奋"
            },
            {
                "type":  "flow",
                "name":  "背后逻辑",
                "title": "为什么 AI 写代码总会「跑偏」？",
                "flow": [
                    ("🗣️", "你说「改一下」",   "需求描述模糊"),
                    ("🤔", "AI 过度解读",      "以为要重构整个模块"),
                    ("✨", "加了很多东西",     "「顺手」优化了一堆没要的"),
                    ("😤", "你不满意",         "「我只是想改个变量名」"),
                ],
                "highlight": "CLAUDE.md 就是给 AI 装上「少动手、先确认」的刹车"
            },
            {
                "type":  "grid",
                "name":  "怎么用",
                "title": "怎么用到自己的项目里？",
                "items": [
                    ("📥", "复制文件",   "把 CLAUDE.md 放进项目根目录"),
                    ("✏️", "按需修改",   "删不适用的规则，加项目特定说明"),
                    ("🤖", "自动生效",   "Claude Code 启动时自动读取遵守"),
                    ("🔁", "持续迭代",   "遇到新问题随时更新这个文件"),
                ],
                "highlight": "一次配置，长期生效 — 不用每次对话重复交代"
            },
        ],
        "copy": """这周有个仓库爆了——

一个叫 andrej-karpathy-skills 的 GitHub 项目，7天涨了近 3 万颗星。

它只有一个文件：CLAUDE.md。

这个文件是有人从 Andrej Karpathy（特斯拉 AI 前负责人）的言论里提炼出来的，专门解决一个问题：

为什么 AI 写的代码，总感觉「差那么一口气」？

原因其实很简单——AI 喜欢「表演勤奋」。

你说改个变量名，它顺手重构了三个函数；你说修个 bug，它加了五个你没要的功能。

CLAUDE.md 给 AI 装了 4 条行为准则：
① 不确定就问，别瞎猜
② 最少代码解决问题
③ 只改必须改的
④ 先定义「完成标准」再动手

把这个文件丢进项目根目录，Claude Code 会自动遵守，从此告别「AI 自由发挥」。

你有没有遇到过 AI 帮倒忙的经历 👇

#Claude #AI编程 #开发者工具 #Karpathy #ClaudeCode"""
    },

    4: {
        "topic":    "云端 AI 降级",
        "subtitle": "你花钱买的 AI，被偷偷调笨了？",
        "emoji":    "🤫",
        "accent":   "#7C3AED",
        "slides": [
            {
                "type":      "points",
                "name":      "事件还原",
                "image_url": "https://cdn.sanity.io/images/4zrzovbb/website/3f522820d47355885631ebda60e5d1f3e5c0fbc2-2000x1050.heif",
                "image_cap": "来源：Anthropic Engineering Blog",
                "title":     "Anthropic 官方承认了什么？",
                "points": [
                    ("事件", "为省服务器费用，把 Claude 推理等级从「高」静默降为「中」，全程未通知用户"),
                    ("时间线", "3月4日悄悄调低 → 用户狂投诉说「变笨了」→ 4月7日才偷偷改回来"),
                    ("态度", "不是被曝光的，是他们自己发工程博客承认的——但没有任何道歉"),
                ],
                "highlight": "整整一个月，你花钱买到的是降级版 Claude"
            },
            {
                "type":        "quote",
                "name":        "官方原文",
                "source":      "Anthropic Engineering Blog",
                "source_date": "April 23, 2025",
                "title":       "他们是怎么说的？",
                "quotes": [
                    (
                        "medium effort achieved slightly lower intelligence with significantly less latency",
                        "中等推理 = <b>更低智能</b>，这是 Anthropic 自己写下来的"
                    ),
                    (
                        "users began reporting that Claude Code felt less intelligent",
                        "用户反映 Claude「感觉变笨了」，他们知道，但拖了一个月"
                    ),
                    (
                        "keep final responses to ≤100 words unless the task requires more detail",
                        "系统提示词还<b>限制了回答长度</b>，你问再复杂的问题，答案也被截断"
                    ),
                ],
                "highlight": "三条原文，三处降级，没有一条事先告知用户"
            },
            {
                "type":  "flow",
                "name":  "背后逻辑",
                "title": "这件事为什么能发生？",
                "flow": [
                    ("🏢", "模型跑在厂商服务器", "你看不到，摸不着"),
                    ("⚙️", "推理深度随时可调",   "一行配置改掉，没有通知"),
                    ("💰", "成本压力持续存在",   "厂商永远有动力往下调"),
                    ("👤", "用户只能凭感觉",     "「好像变笨了？」但说不清楚"),
                ],
                "highlight": "云端 AI = 租来的服务，房东说了算"
            },
            {
                "type":  "grid",
                "name":  "自保指南",
                "title": "普通用户能怎么自保？",
                "items": [
                    ("📋", "盯 changelog",  "官方更新日志，藏着很多「悄悄话」"),
                    ("🧪", "建测试题库",   "固定10道题，隔月测一次对比"),
                    ("🔓", "认识开源模型", "权重下载到本地，厂商改不了"),
                    ("🔀", "不押宝一家",   "至少用两个 AI，互相对照"),
                ],
                "highlight": "不是要你变技术宅，是要有「被坑」的意识"
            },
        ],
        "copy": """上个月，我一个朋友一直在抱怨 Claude 变笨了。

她说：「明明上个月还能帮我写出挺好的代码，现在怎么感觉像换了个人？」

我以为她在瞎说。直到 Anthropic 官方发了一篇「事故报告」——

他们亲口承认了：

3月4日，为了降低服务器延迟（说白了就是省钱），他们把 Claude 的「思考等级」从高悄悄调成了中。

没有弹窗，没有邮件，没有任何通知。

整整一个月后，用户投诉声音大到没法忽视，4月7日才悄悄改回来。

这件事让我想到一个很多人没意识到的事：

我们花钱订阅的 AI，根本不是一个「固定产品」。

它更像你租了间公寓，但房东可以在你不在家的时候把所有家具换掉，而你回来只是隐约觉得「哪里不太对」。

怎么自保？
① 养成看官方 changelog 的习惯（很无聊，但值得）
② 固定几道测试题，每隔一段时间对比 AI 的回答
③ 至少了解开源模型是什么——不是要你变技术宅，只是作为一个付了钱的用户，要有这个意识

你用 Claude 有没有发现过类似的变化？

#AI科普 #Claude #人工智能 #AI工具 #科技生活"""
    },

    1: {
        "topic":    "人工智能",
        "subtitle": "AI 到底是什么？",
        "emoji":    "🤖",
        "accent":   "#FF6B6B",
        "slides": [
            {
                "type":   "points",
                "title":  "人工智能是什么？",
                "points": [
                    ("字面拆解", "「人工」= 人类制造，「智能」= 像人一样思考"),
                    ("技术本质", "让程序具备感知、理解、推理、学习的能力"),
                    ("一句话",   "用代码教会机器做原来只有人能做的事"),
                ],
                "highlight": "AI = 用程序模拟人脑部分能力"
            },
            {
                "type":  "flow",
                "title": "AI 是怎么学习的？",
                "flow": [
                    ("📦", "喂数据",   "大量样本"),
                    ("⚙️", "找规律",   "机器训练"),
                    ("🧠", "变模型",   "存储知识"),
                    ("💡", "解问题",   "实际应用"),
                ],
                "highlight": "数据是 AI 的食物，规律是 AI 的智慧"
            },
            {
                "type":  "grid",
                "title": "AI 已经在哪里了？",
                "items": [
                    ("📱", "手机解锁",  "人脸识别 AI"),
                    ("🗺️",  "实时导航",  "预测拥堵 AI"),
                    ("🛍️",  "购物推荐",  "兴趣匹配 AI"),
                    ("💬", "语音助手",  "理解语言 AI"),
                ],
                "highlight": "你每天都在用 AI，只是不知道"
            },
        ],
        "copy": """🤖 Day 01 · 人工智能

你今天至少已经用了 3 次 AI！

刷到这篇推荐、手机解锁、问导航……
这些背后都是人工智能在工作。

AI 的核心逻辑其实很简单——
用海量数据训练机器找规律
再让机器用规律帮你做决策

它不是科幻，它已经在你手机里了 📱

从今天起，每天 1 个知识点，零基础也能搞懂 AI 💡

#人工智能 #AI科普 #零基础学AI #每日一课 #小红书学习"""
    },

    2: {
        "topic":    "机器学习",
        "subtitle": "AI 是怎么自己学会的？",
        "emoji":    "📚",
        "accent":   "#4ECDC4",
        "slides": [
            {
                "type":   "points",
                "title":  "机器学习是什么？",
                "points": [
                    ("定义",   "让机器从数据中自动找规律，而不是靠人写死规则"),
                    ("关键词", "「自动」「数据」「规律」— 三者缺一不可"),
                    ("区别",   "传统程序：人告诉机器怎么做\nML：机器自己从例子里学"),
                ],
                "highlight": "机器学习 = 让 AI 自己总结经验"
            },
            {
                "type":  "flow",
                "title": "机器学习三步走",
                "flow": [
                    ("🏷️", "标注数据", "告诉机器答案"),
                    ("🔁", "反复训练", "不断调整参数"),
                    ("✅", "验证效果", "测试准确率"),
                    ("🚀", "上线部署", "投入使用"),
                ],
                "highlight": "就像小孩做题 → 对答案 → 找错误 → 进步"
            },
            {
                "type":  "grid",
                "title": "机器学习的三大类型",
                "items": [
                    ("👨‍🏫", "监督学习", "有标准答案"),
                    ("🔍", "无监督学习", "自己找规律"),
                    ("🎮", "强化学习",  "奖惩中进步"),
                    ("🤝", "迁移学习",  "借用已有知识"),
                ],
                "highlight": "ChatGPT 背后用的正是监督 + 强化学习"
            },
        ],
        "copy": """📚 Day 02 · 机器学习

传统程序 vs 机器学习，差在哪？

传统程序：程序员写规则 → 机器执行
机器学习：给机器看例子 → 机器自己总结规则

就像教孩子认猫——
你不用解释「猫有胡须、四条腿……」
给他看 1000 张猫的图片，他自然就会认了 🐱

这就是机器学习的核心思路！

#机器学习 #AI科普 #零基础学AI #每日一课"""
    },

    3: {
        "topic":    "深度学习",
        "subtitle": "AI 的大脑长什么样？",
        "emoji":    "🧠",
        "accent":   "#7C3AED",
        "slides": [
            {
                "type":   "points",
                "title":  "深度学习是什么？",
                "points": [
                    ("关系",   "深度学习是机器学习的一个分支，用「神经网络」实现"),
                    ("「深度」", "指神经网络有很多「层」，层数越多越深"),
                    ("能力",   "图像识别、语音理解、语言生成……几乎无所不能"),
                ],
                "highlight": "深度学习 = 多层神经网络 + 海量数据"
            },
            {
                "type":  "flow",
                "title": "数据如何流过神经网络",
                "flow": [
                    ("🖼️", "输入层",  "原始数据"),
                    ("🔗", "隐藏层",  "提取特征"),
                    ("🔗", "更多层",  "抽象理解"),
                    ("🎯", "输出层",  "给出结果"),
                ],
                "highlight": "层数越深，AI 理解越抽象、越精准"
            },
            {
                "type":  "grid",
                "title": "深度学习的代表应用",
                "items": [
                    ("👁️", "图像识别", "人脸 / 医学影像"),
                    ("🗣️", "语音识别", "Siri / 实时翻译"),
                    ("✍️", "文字生成", "ChatGPT / Claude"),
                    ("🎨", "图像生成", "Midjourney / DALL·E"),
                ],
                "highlight": "你用的所有 AI 产品，背后几乎都是深度学习"
            },
        ],
        "copy": """🧠 Day 03 · 深度学习

为什么 AI 能认出你的脸？能写出文章？

答案是：深度学习。

想象一个流水线——
原始图片进去 → 第1层识别边缘 → 第2层识别形状
→ 第3层识别器官 → 最终：「这是人脸」

每一「层」都在做更抽象的理解
层数越多，AI 看得越「深」越「准」

这就是为什么叫「深度」学习 🔍

#深度学习 #神经网络 #AI科普 #零基础学AI #每日一课"""
    },

}


# ═══════════════════════════════════════════════════════════════════
# HTML 生成函数
# ═══════════════════════════════════════════════════════════════════

def _base_css(accent: str) -> str:
    return f"""
    * {{ margin:0; padding:0; box-sizing:border-box; }}
    body {{
        width:{W}px; height:{H}px; overflow:hidden;
        background:{BG};
        font-family:-apple-system,'PingFang SC','Hiragino Sans GB',
                    'Microsoft YaHei','Helvetica Neue',sans-serif;
        color:{TEXT}; position:relative;
    }}
    .deco {{
        position:absolute; border-radius:50%;
        opacity:.07; background:{accent};
    }}
    .header {{
        display:flex; justify-content:space-between; align-items:center;
        padding:24px 32px 0;
    }}
    .slide-no {{
        font-size:11px; letter-spacing:3px;
        color:{MUTED}; font-weight:600;
    }}
    .topic-tag {{
        font-size:11px; font-weight:700;
        background:{accent}22; color:{accent};
        padding:4px 12px; border-radius:12px;
        letter-spacing:1px;
    }}
    .card-title {{
        font-size:26px; font-weight:800;
        line-height:1.3; padding:20px 32px 0;
        letter-spacing:-.5px;
    }}
    .highlight {{
        margin:0 32px;
        background:{accent}18;
        border-left:4px solid {accent};
        border-radius:0 10px 10px 0;
        padding:14px 18px;
        font-size:14px; font-weight:700;
        color:{accent}; line-height:1.5;
    }}
    """


def cover_html(day: int, topic: str, subtitle: str, emoji: str, accent: str) -> str:
    css = f"""
    * {{ margin:0; padding:0; box-sizing:border-box; }}
    body {{
        width:{W}px; height:{H}px; overflow:hidden;
        background:
            radial-gradient(circle at 15% 20%, {accent}22 0%, transparent 50%),
            radial-gradient(circle at 85% 80%, {accent}18 0%, transparent 45%),
            radial-gradient(circle at 75% 10%, rgba(255,180,80,.10) 0%, transparent 40%),
            {BG};
        font-family:-apple-system,'PingFang SC','Hiragino Sans GB',
                    'Microsoft YaHei','Helvetica Neue',sans-serif;
        color:{TEXT}; position:relative;
        display:flex; flex-direction:column;
    }}
    .top-bar {{
        display:flex; justify-content:space-between; align-items:center;
        padding:28px 32px 0;
    }}
    .series {{
        font-size:10px; letter-spacing:3px;
        color:{MUTED}; font-weight:600;
    }}
    .badge {{
        background:{accent}; color:#fff;
        font-size:11px; font-weight:800;
        padding:7px 16px; border-radius:20px; letter-spacing:2px;
    }}
    .main {{
        flex:1; display:flex; flex-direction:column;
        align-items:center; justify-content:center;
        padding:20px 40px; text-align:center;
    }}
    .emoji-card {{
        width:112px; height:112px;
        background:#fff; border-radius:28px;
        box-shadow: 0 8px 32px {accent}35, 0 2px 8px rgba(0,0,0,.06);
        display:flex; align-items:center; justify-content:center;
        font-size:62px; line-height:1; margin-bottom:30px;
    }}
    .topic {{
        font-size:50px; font-weight:900;
        letter-spacing:-2px; margin-bottom:14px; line-height:1.1;
    }}
    .subtitle {{
        font-size:17px; color:{MUTED};
        font-weight:400; line-height:1.6; max-width:340px;
    }}
    .bar {{
        width:44px; height:5px; background:{accent};
        border-radius:3px; margin:24px auto 0;
    }}
    .bottom-bar {{
        padding:18px 32px 28px; text-align:center;
    }}
    .foot-tag {{
        display:inline-block;
        font-size:11px; color:{MUTED}; letter-spacing:1.5px;
        background:{accent}14; padding:6px 18px; border-radius:20px;
    }}
    """
    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<style>{css}</style></head><body>
<div class="top-bar">
  <span class="series">AI 知识每日一课</span>
  <span class="badge">DAY {day:02d}</span>
</div>
<div class="main">
  <div class="emoji-card">{emoji}</div>
  <div class="topic">{topic}</div>
  <div class="subtitle">{subtitle}</div>
  <div class="bar"></div>
</div>
<div class="bottom-bar">
  <span class="foot-tag">零基础也能懂的 AI 课 · 第 {day} 天</span>
</div>
</body></html>"""


def _content_header(slide_idx: int, total: int, topic: str, accent: str) -> str:
    return f"""
<div class="deco" style="width:180px;height:180px;top:-60px;right:-60px;"></div>
<div class="header">
  <span class="slide-no">0{slide_idx + 2} / 0{total + 1}</span>
  <span class="topic-tag">{topic}</span>
</div>"""


def _image_block(image_url: str, caption: str, accent: str) -> str:
    return f"""
<div style="margin:14px 32px 0; border-radius:14px; overflow:hidden;
            border:1px solid {BORDER}; position:relative; height:168px;">
  <img src="{image_url}" alt=""
       style="width:100%; height:100%; object-fit:cover; display:block;">
  <div style="position:absolute; bottom:0; left:0; right:0;
              padding:6px 12px; font-size:10px; letter-spacing:.5px;
              color:rgba(255,255,255,.85);
              background:linear-gradient(transparent, rgba(0,0,0,.55));">
    {caption}
  </div>
</div>"""


def points_slide_html(day: int, topic: str, slide: dict, slide_idx: int,
                      total: int, accent: str) -> str:
    accent_list = ["#FF6B6B", "#4ECDC4", "#7C3AED", "#F59E0B", "#10B981"]
    css = _base_css(accent) + f"""
    .points {{ padding:20px 32px 0; display:flex; flex-direction:column; gap:16px; }}
    .point {{
        display:flex; gap:14px; align-items:flex-start;
        background:#fff; border:1px solid {BORDER};
        border-radius:14px; padding:16px 18px;
        box-shadow:0 2px 8px rgba(0,0,0,.04);
    }}
    .label {{
        font-size:11px; font-weight:800; white-space:nowrap;
        padding:4px 10px; border-radius:10px; color:#fff;
        margin-top:1px; letter-spacing:.5px;
    }}
    .ptext {{
        font-size:14px; line-height:1.7; color:{TEXT};
        white-space:pre-line;
    }}
    .spacer {{ flex:1; }}
    """
    img_html = _image_block(slide["image_url"], slide.get("image_cap", ""), accent) \
               if slide.get("image_url") else ""
    has_img = bool(slide.get("image_url"))

    points_html = ""
    for i, (label, text) in enumerate(slide["points"]):
        color = accent_list[i % len(accent_list)]
        points_html += f"""
        <div class="point">
          <span class="label" style="background:{color};">{label}</span>
          <span class="ptext">{text}</span>
        </div>"""

    pt = "12px" if has_img else "20px"
    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<style>{css}</style></head><body>
{_content_header(slide_idx, total, topic, accent)}
{img_html}
<div class="card-title" style="padding-top:{pt};">{slide['title']}</div>
<div class="points">{points_html}</div>
<div class="spacer"></div>
<div style="padding:16px 32px;">
  <div class="highlight">💡 {slide['highlight']}</div>
</div>
</body></html>"""


def flow_slide_html(day: int, topic: str, slide: dict, slide_idx: int,
                    total: int, accent: str) -> str:
    css = _base_css(accent) + f"""
    .flow-wrap {{
        padding:24px 32px 0;
        display:flex; flex-direction:column; gap:8px;
    }}
    .step {{
        display:flex; align-items:center; gap:16px;
        background:#fff; border:1px solid {BORDER};
        border-radius:14px; padding:16px 20px;
        box-shadow:0 2px 8px rgba(0,0,0,.04);
    }}
    .step-emoji {{ font-size:26px; width:36px; text-align:center; }}
    .step-label {{
        font-size:16px; font-weight:800; color:{TEXT}; min-width:72px;
    }}
    .step-desc {{
        font-size:13px; color:{MUTED}; flex:1;
    }}
    .step-num {{
        font-size:11px; font-weight:800;
        width:24px; height:24px; border-radius:50%;
        background:{accent}; color:#fff;
        display:flex; align-items:center; justify-content:center;
    }}
    .arrow {{
        text-align:center; font-size:18px; color:{accent};
        opacity:.5; height:12px; line-height:12px;
        margin-left:52px;
    }}
    .spacer {{ flex:1; }}
    """
    steps_html = ""
    for i, (emoji, label, desc) in enumerate(slide["flow"]):
        if i > 0:
            steps_html += '<div class="arrow">↓</div>'
        steps_html += f"""
        <div class="step">
          <span class="step-num">{i+1}</span>
          <span class="step-emoji">{emoji}</span>
          <span class="step-label">{label}</span>
          <span class="step-desc">{desc}</span>
        </div>"""

    img_html = _image_block(slide["image_url"], slide.get("image_cap", ""), accent) \
               if slide.get("image_url") else ""
    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<style>{css}</style></head><body>
{_content_header(slide_idx, total, topic, accent)}
{img_html}
<div class="card-title">{slide['title']}</div>
<div class="flow-wrap">{steps_html}</div>
<div style="padding:16px 32px;">
  <div class="highlight">💡 {slide['highlight']}</div>
</div>
</body></html>"""


def grid_slide_html(day: int, topic: str, slide: dict, slide_idx: int,
                    total: int, accent: str) -> str:
    css = _base_css(accent) + f"""
    .grid {{
        padding:20px 32px 0;
        display:grid; grid-template-columns:1fr 1fr;
        gap:14px;
    }}
    .cell {{
        background:#fff; border:1px solid {BORDER};
        border-radius:16px; padding:20px 16px;
        text-align:center;
        box-shadow:0 2px 8px rgba(0,0,0,.04);
        display:flex; flex-direction:column;
        align-items:center; gap:8px;
    }}
    .cell-emoji {{ font-size:32px; }}
    .cell-name {{
        font-size:15px; font-weight:800; color:{TEXT};
    }}
    .cell-desc {{
        font-size:11px; color:{MUTED};
        background:{accent}15; padding:3px 10px;
        border-radius:10px; font-weight:600;
    }}
    .spacer {{ flex:1; min-height:8px; }}
    """
    cells_html = ""
    for emoji, name, desc in slide["items"]:
        cells_html += f"""
        <div class="cell">
          <span class="cell-emoji">{emoji}</span>
          <span class="cell-name">{name}</span>
          <span class="cell-desc">{desc}</span>
        </div>"""

    img_html = _image_block(slide["image_url"], slide.get("image_cap", ""), accent) \
               if slide.get("image_url") else ""
    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<style>{css}</style></head><body>
{_content_header(slide_idx, total, topic, accent)}
{img_html}
<div class="card-title">{slide['title']}</div>
<div class="grid">{cells_html}</div>
<div style="padding:16px 32px;">
  <div class="highlight">💡 {slide['highlight']}</div>
</div>
</body></html>"""


def quote_slide_html(day: int, topic: str, slide: dict, slide_idx: int,
                     total: int, accent: str) -> str:
    css = _base_css(accent) + f"""
    .source-bar {{
        margin: 14px 32px 0;
        display: flex; align-items: center; gap: 10px;
        padding: 10px 16px;
        background: {TEXT}; border-radius: 10px;
    }}
    .source-dot {{
        width: 8px; height: 8px; border-radius: 50%;
        background: {accent}; flex-shrink: 0;
    }}
    .source-label {{
        font-size: 11px; color: rgba(255,255,255,.75);
        letter-spacing: .5px; flex: 1;
    }}
    .source-date {{
        font-size: 10px; color: rgba(255,255,255,.45);
    }}
    .quotes {{ padding: 14px 32px 0; display: flex; flex-direction: column; gap: 12px; }}
    .q-block {{
        border-left: 3px solid {accent};
        padding: 12px 16px;
        background: #fff;
        border-radius: 0 12px 12px 0;
        box-shadow: 0 2px 8px rgba(0,0,0,.04);
    }}
    .q-en {{
        font-size: 12.5px; color: {TEXT};
        font-family: 'SF Mono', 'Fira Code', 'Courier New', monospace;
        line-height: 1.6; margin-bottom: 7px;
        word-break: break-word;
    }}
    .q-mark {{ color: {accent}; font-size: 16px; }}
    .q-zh {{
        font-size: 12px; color: {MUTED};
        line-height: 1.5; padding-top: 6px;
        border-top: 1px dashed {BORDER};
    }}
    .q-zh b {{ color: {accent}; font-weight: 700; }}
    .badge-row {{
        padding: 14px 32px 0;
        display: flex; justify-content: flex-end;
    }}
    .official-badge {{
        font-size: 10px; letter-spacing: 1px;
        color: {accent}; font-weight: 700;
        border: 1px solid {accent}44;
        padding: 4px 12px; border-radius: 10px;
        background: {accent}10;
    }}
    """
    quotes_html = ""
    for en, zh in slide["quotes"]:
        quotes_html += f"""
        <div class="q-block">
          <div class="q-en"><span class="q-mark">"</span>{en}<span class="q-mark">"</span></div>
          <div class="q-zh">{zh}</div>
        </div>"""

    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<style>{css}</style></head><body>
{_content_header(slide_idx, total, topic, accent)}
<div class="source-bar">
  <div class="source-dot"></div>
  <span class="source-label">{slide.get('source', 'Anthropic Engineering Blog')}</span>
  <span class="source-date">{slide.get('source_date', '')}</span>
</div>
<div class="card-title" style="padding-top:14px;">{slide['title']}</div>
<div class="quotes">{quotes_html}</div>
<div class="badge-row"><span class="official-badge">📄 以上均为官方原文</span></div>
<div style="padding:12px 32px;">
  <div class="highlight">💡 {slide['highlight']}</div>
</div>
</body></html>"""


def fetch_image_b64(url: str):
    """下载图片并返回 base64 data URI，供 HTML 内嵌使用"""
    try:
        r = _requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
        r.raise_for_status()
        ct = r.headers.get("content-type", "image/jpeg").split(";")[0]
        # HEIF 格式 Chromium 支持，但 mime 需修正
        if "heif" in ct or url.endswith(".heif"):
            ct = "image/heif"
        b64 = base64.b64encode(r.content).decode()
        return f"data:{ct};base64,{b64}"
    except Exception as e:
        print(f"  ⚠️  图片下载失败 ({url[:60]}...): {e}")
        return None


def _resolve_images(slides: list) -> list:
    """把所有 slide 中的 image_url 预下载为 base64，返回新列表"""
    resolved = []
    for slide in slides:
        s = dict(slide)
        if s.get("image_url"):
            b64 = fetch_image_b64(s["image_url"])
            if b64:
                s["image_url"] = b64   # 替换为 data URI
            else:
                s.pop("image_url", None)  # 下载失败则不显示
        resolved.append(s)
    return resolved


def make_html(day: int, card_idx: int) -> str:
    """card_idx: 0=封面, 1/2/3/...=内容图"""
    d = DAYS[day]
    if card_idx == 0:
        return cover_html(day, d["topic"], d["subtitle"], d["emoji"], d["accent"])
    slide = d["slides"][card_idx - 1]
    total = len(d["slides"])
    kwargs = dict(day=day, topic=d["topic"], slide=slide,
                  slide_idx=card_idx - 1, total=total, accent=d["accent"])
    t = slide["type"]
    if t == "points": return points_slide_html(**kwargs)
    if t == "flow":   return flow_slide_html(**kwargs)
    if t == "grid":   return grid_slide_html(**kwargs)
    if t == "quote":  return quote_slide_html(**kwargs)
    raise ValueError(f"未知 slide 类型: {t}")


# ═══════════════════════════════════════════════════════════════════
# Playwright 截图
# ═══════════════════════════════════════════════════════════════════

async def screenshot_html(html: str, out_path: Path):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(
            viewport={"width": W, "height": H},
            device_scale_factor=2.0,
        )
        await page.set_content(html, wait_until="networkidle")
        await page.screenshot(path=str(out_path), full_page=False)
        await browser.close()


async def generate_day(day: int):
    if day not in DAYS:
        print(f"❌  Day {day} 的内容还未录入，请告知 Claude 生成。")
        return

    d = dict(DAYS[day])
    out_dir = Path("output") / f"day{day:02d}"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 预下载所有 image_url → base64，避免 Playwright 被防盗链拦截
    print(f"\n📅 Day {day:02d} · {d['topic']}")
    print(f"   🌐 预下载图片资源...")
    d["slides"] = _resolve_images(d["slides"])
    # 临时替换 DAYS[day] 供 make_html 使用
    DAYS[day] = d

    total = len(d["slides"]) + 1  # 封面 + 内容图
    names = [f"{i:02d}_{'封面' if i == 0 else d['slides'][i-1].get('name', f'内容{i}')}"
             for i in range(total)]

    for i in range(total):
        html = make_html(day, i)
        png_path = out_dir / f"{names[i]}.png"
        await screenshot_html(html, png_path)
        print(f"   ✅  {names[i]}.png")

    copy_path = out_dir / "文案.txt"
    copy_path.write_text(d["copy"], encoding="utf-8")
    print(f"   ✅  文案.txt")
    print(f"   📁  输出目录: {out_dir.resolve()}")


# ═══════════════════════════════════════════════════════════════════
# 主入口
# ═══════════════════════════════════════════════════════════════════

async def main():
    args = sys.argv[1:]
    if not args:
        print("用法: python3 generate.py <天数>")
        print("示例: python3 generate.py 1")
        print("      python3 generate.py 1 3   (批量第1~3天)")
        print("      python3 generate.py all   (所有已有内容)")
        return

    if args[0] == "all":
        days = sorted(DAYS.keys())
    elif len(args) == 2:
        days = list(range(int(args[0]), int(args[1]) + 1))
    else:
        days = [int(args[0])]

    for day in days:
        await generate_day(day)

    print("\n🎉 全部完成！打开 output 文件夹查看图片。")


if __name__ == "__main__":
    asyncio.run(main())
