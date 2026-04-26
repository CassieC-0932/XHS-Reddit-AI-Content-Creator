#!/usr/bin/env python3
"""
AI 热点内容抓取器（Reddit + Hacker News）
用法: python3 fetch_reddit.py
"""

import requests
import json
from datetime import datetime

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AI-Content-Bot/1.0"
}

# ── Reddit：用 top/week 代替 hot，内容质量更稳定 ───────────────────
REDDIT_SOURCES = [
    ("MachineLearning", "top", "week"),
    ("LocalLLaMA",      "top", "week"),
    ("artificial",      "top", "week"),
    ("singularity",     "top", "week"),
]

EXCLUDE_KEYWORDS = [
    "hiring", "job", "meme", "poll", "ama", "weekly thread", "daily",
    "monthly", "megathread", "lmao", "lol", "girlfriend", "fascism",
    "trump", "fired", "politics",
]

BOOST_KEYWORDS = [
    "model", "research", "paper", "benchmark", "release", "open source",
    "agent", "llm", "tool", "dataset", "training", "inference",
    "breakthrough", "study", "report", "new", "update", "launch",
    "gpt", "claude", "gemini", "mistral", "llama", "diffusion",
]


def fetch_reddit(subreddit: str, sort: str = "top", t: str = "week") -> list:
    url = f"https://www.reddit.com/r/{subreddit}/{sort}.json?t={t}&limit=20"
    try:
        r = requests.get(url, headers=HEADERS, timeout=12)
        r.raise_for_status()
        return [p["data"] for p in r.json()["data"]["children"]]
    except Exception as e:
        print(f"  ⚠️  r/{subreddit} 失败: {e}")
        return []


def fetch_hackernews() -> list:
    """抓取 HN 的 AI 相关热帖（Ask HN / Show HN + 高分帖）"""
    try:
        # 获取今日热帖 ID 列表
        ids = requests.get(
            "https://hacker-news.firebaseio.com/v0/topstories.json",
            timeout=10
        ).json()[:60]  # 取前60个

        posts = []
        ai_keywords = [
            "ai", "llm", "gpt", "claude", "gemini", "llama", "mistral",
            "machine learning", "neural", "model", "openai", "anthropic",
            "diffusion", "agent", "transformer", "inference", "training",
            "deepmind", "ml ", "nlp", "benchmark",
        ]

        for item_id in ids:
            try:
                item = requests.get(
                    f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json",
                    timeout=5
                ).json()
                if not item or item.get("type") != "story":
                    continue
                title = (item.get("title") or "").lower()
                if not any(k in title for k in ai_keywords):
                    continue
                if item.get("score", 0) < 100:
                    continue

                posts.append({
                    "title":     item.get("title", ""),
                    "subreddit": "HackerNews",
                    "score":     item.get("score", 0),
                    "comments":  item.get("descendants", 0),
                    "url":       item.get("url") or f"https://news.ycombinator.com/item?id={item_id}",
                    "body":      item.get("text", "") or "",
                    "created":   datetime.fromtimestamp(item.get("time", 0)).strftime("%Y-%m-%d"),
                    "_boost":    0,
                })
            except Exception:
                continue

        print(f"  ✅ HackerNews: 找到 {len(posts)} 篇 AI 相关帖")
        return posts

    except Exception as e:
        print(f"  ⚠️  HackerNews 失败: {e}")
        return []


def is_quality(post: dict) -> bool:
    title = (post.get("title") or "").lower()
    if any(k in title for k in EXCLUDE_KEYWORDS):
        return False
    if post.get("score", 0) < 50:
        return False
    return True


def boost_score(post: dict) -> float:
    title = (post.get("title") or "").lower()
    score = post.get("score", 0)
    has_body = len((post.get("body") or "").strip()) > 100

    boost = 1.0
    if has_body:
        boost += 0.6
    if any(k in title for k in BOOST_KEYWORDS):
        boost += 1.0
    if post.get("subreddit") in ["MachineLearning", "LocalLLaMA", "HackerNews"]:
        boost += 0.8

    return score * boost


def summarize_post(post: dict) -> dict:
    body = (post.get("selftext") or post.get("body") or "").strip()
    if len(body) > 600:
        body = body[:600] + "..."
    return {
        "title":     post["title"],
        "subreddit": post.get("subreddit", ""),
        "score":     post.get("score", 0),
        "comments":  post.get("num_comments") or post.get("comments", 0),
        "url":       post.get("url") or f"https://reddit.com{post.get('permalink','')}",
        "body":      body,
        "created":   datetime.fromtimestamp(
                         post.get("created_utc", 0)).strftime("%Y-%m-%d"),
        "_boost":    0,
    }


def main():
    print("\n🔍 正在抓取高质量 AI 内容...\n")

    all_posts = []

    # Reddit
    for sub, sort, t in REDDIT_SOURCES:
        print(f"  📡 r/{sub} ({sort}/{t})")
        raw = fetch_reddit(sub, sort, t)
        for p in raw:
            if is_quality(p):
                s = summarize_post(p)
                s["_boost"] = boost_score(p)
                all_posts.append(s)

    # Hacker News
    print(f"  📡 Hacker News (top/AI)")
    hn_posts = fetch_hackernews()
    for p in hn_posts:
        if is_quality(p):
            p["_boost"] = boost_score(p)
            all_posts.append(p)

    # 去重 + 排序
    seen, unique = set(), []
    for p in sorted(all_posts, key=lambda x: x["_boost"], reverse=True):
        if p["title"] not in seen:
            seen.add(p["title"])
            unique.append(p)

    top = unique[:12]

    print(f"\n{'─'*72}")
    print(f"  共找到 {len(top)} 篇优质 AI 内容：")
    print(f"{'─'*72}\n")

    for i, p in enumerate(top, 1):
        source = f"r/{p['subreddit']}" if p['subreddit'] != "HackerNews" else "HackerNews"
        body_preview = f"\n     └─ {p['body'][:90]}..." if p["body"] else ""
        print(f"  [{i:02d}]  ⬆ {p['score']:<6} 💬 {p['comments']:<5} "
              f"{source:<22} {p['created']}")
        print(f"        {p['title']}{body_preview}")
        print()

    print(f"{'─'*72}")

    with open("reddit_posts.json", "w", encoding="utf-8") as f:
        json.dump(top, f, ensure_ascii=False, indent=2)
    print(f"\n  💾 已保存至 reddit_posts.json\n")


if __name__ == "__main__":
    main()
