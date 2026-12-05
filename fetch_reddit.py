#!/usr/bin/env python3
"""
AI 热点内容抓取器（Reddit + Hacker News + GitHub Trending）
用法: python3 fetch_reddit.py
"""

import re
import requests
import json
from datetime import datetime, timedelta, timezone
from egg_ai_rank import rank
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AI-Content-Bot/1.0"
}

# ── Reddit ──────────────────────────────────────────────────────────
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

# ── GitHub Trending ─────────────────────────────────────────────────
GITHUB_AI_KEYWORDS = [
    "llm", "ai", " ml", "machine learning", "deep learning", "neural",
    "gpt", "claude", "gemini", "llama", "mistral", "transformer",
    "agent", "rag", "diffusion", "embedding", "fine-tun", "inference",
    "openai", "anthropic", "hugging", "chat", "copilot", "code model",
    "language model", "multimodal", "vision model", "text-to",
]

MIN_STARS_GAINED = 1000   # 近期新增星标阈值


# ═══════════════════════════════════════════════════════════════════
# GitHub Trending
# ═══════════════════════════════════════════════════════════════════

def parse_stars(text: str) -> int:
    """'10,335 stars this week' → 10335"""
    m = re.search(r'[\d,]+', text.replace('\n', ' '))
    return int(m.group().replace(',', '')) if m else 0


def is_ai_repo(name: str, desc: str) -> bool:
    combined = (name + " " + desc).lower()
    return any(k in combined for k in GITHUB_AI_KEYWORDS)


def fetch_github_trending(period: str = "weekly") -> list:
    """
    period: 'daily' | 'weekly'
    抓 GitHub Trending，过滤 AI 相关 + 星标增加 > MIN_STARS_GAINED
    """
    url = f"https://github.com/trending?since={period}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        articles = soup.find_all("article", class_="Box-row")

        results = []
        for article in articles:
            # 仓库名
            h2 = article.find("h2")
            if not h2:
                continue
            repo_path = h2.find("a")["href"].lstrip("/") if h2.find("a") else ""
            repo_name = repo_path.replace("/", " / ")

            # 描述
            desc_tag = article.find("p")
            desc = desc_tag.get_text(strip=True) if desc_tag else ""

            # 新增星标（float-sm-right span）
            gained_span = article.find("span", class_=lambda c: c and "float-sm-right" in c)
            gained_text = gained_span.get_text(strip=True) if gained_span else ""
            stars_gained = parse_stars(gained_text)

            # 总星标
            star_link = article.find("a", href=lambda h: h and "/stargazers" in str(h))
            total_stars = parse_stars(star_link.get_text(strip=True)) if star_link else 0

            # 主语言
            lang_span = article.find("span", itemprop="programmingLanguage")
            language = lang_span.get_text(strip=True) if lang_span else ""

            if stars_gained < MIN_STARS_GAINED:
                continue
            if not is_ai_repo(repo_name, desc):
                continue

            results.append({
                "title":       f"{repo_name}",
                "subreddit":   "GitHub",
                "score":       stars_gained,      # 用新增星标作为"热度分"
                "comments":    total_stars,
                "url":         f"https://github.com/{repo_path}",
                "body":        desc,
                "created":     datetime.now().strftime("%Y-%m-%d"),
                "stars_gained": stars_gained,
                "total_stars": total_stars,
                "language":    language,
                "period":      period,
                "_boost":      0,
                "_source":     "github",
            })

        period_label = "daily" if period == "daily" else "weekly"
        print(f"  ✅ GitHub Trending ({period_label}): 找到 {len(results)} 个 AI 项目 (≥{MIN_STARS_GAINED} stars)")
        return results

    except Exception as e:
        print(f"  ⚠️  GitHub Trending 失败: {e}")
        return []


# ═══════════════════════════════════════════════════════════════════
# Reddit
# ═══════════════════════════════════════════════════════════════════

def fetch_reddit(subreddit: str, sort: str = "top", t: str = "week") -> list:
    url = f"https://www.reddit.com/r/{subreddit}/{sort}.json?t={t}&limit=20"
    try:
        r = requests.get(url, headers=HEADERS, timeout=12)
        r.raise_for_status()
        return [p["data"] for p in r.json()["data"]["children"]]
    except Exception as e:
        print(f"  ⚠️  r/{subreddit} 失败: {e}")
        return []


# ═══════════════════════════════════════════════════════════════════
# Hacker News
# ═══════════════════════════════════════════════════════════════════

def fetch_hackernews() -> list:
    try:
        ids = requests.get(
            "https://hacker-news.firebaseio.com/v0/topstories.json",
            timeout=10
        ).json()[:60]

        ai_keywords = [
            "ai", "llm", "gpt", "claude", "gemini", "llama", "mistral",
            "machine learning", "neural", "model", "openai", "anthropic",
            "diffusion", "agent", "transformer", "inference", "training",
            "deepmind", "nlp", "benchmark",
        ]

        posts = []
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
                    "title":    item.get("title", ""),
                    "subreddit": "HackerNews",
                    "score":    item.get("score", 0),
                    "comments": item.get("descendants", 0),
                    "url":      item.get("url") or f"https://news.ycombinator.com/item?id={item_id}",
                    "discussion_url": f"https://news.ycombinator.com/item?id={item_id}",
                    "published_at": datetime.fromtimestamp(item.get("time", 0), timezone.utc).isoformat(),
                    "body":     item.get("text", "") or "",
                    "created":  datetime.fromtimestamp(item.get("time", 0)).strftime("%Y-%m-%d"),
                    "_boost":   0,
                    "_source":  "hn",
                })
            except Exception:
                continue

        print(f"  ✅ HackerNews: 找到 {len(posts)} 篇 AI 相关帖")
        return posts

    except Exception as e:
        print(f"  ⚠️  HackerNews 失败: {e}")
        return []


# ═══════════════════════════════════════════════════════════════════
# 质量过滤 + 打分
# ═══════════════════════════════════════════════════════════════════

def is_quality(post: dict) -> bool:
    title = (post.get("title") or "").lower()
    if any(k in title for k in EXCLUDE_KEYWORDS):
        return False
    if post.get("score", 0) < 50:
        return False
    return True


def boost_score(post: dict) -> float:
    title  = (post.get("title") or "").lower()
    score  = post.get("score", 0)
    body   = (post.get("body") or "").strip()

    boost = 1.0
    if len(body) > 100:
        boost += 0.6
    if any(k in title for k in BOOST_KEYWORDS):
        boost += 1.0
    if post.get("subreddit") in ["MachineLearning", "LocalLLaMA", "HackerNews"]:
        boost += 0.8
    # GitHub 项目额外加权：新增星标越多越有话题价值
    if post.get("_source") == "github":
        gained = post.get("stars_gained", 0)
        boost += min(gained / 1000, 5.0)   # 上限 +5

    return score * boost


def summarize_reddit_post(post: dict) -> dict:
    body = (post.get("selftext") or post.get("body") or "").strip()
    if len(body) > 600:
        body = body[:600] + "..."
    return {
        "title":    post["title"],
        "subreddit": post.get("subreddit", ""),
        "score":    post.get("score", 0),
        "comments": post.get("num_comments") or post.get("comments", 0),
        "url":      post.get("url") or f"https://reddit.com{post.get('permalink', '')}",
        "discussion_url": "https://www.reddit.com" + post["permalink"] if post.get("permalink") else None,
        "published_at": datetime.fromtimestamp(post["created_utc"], timezone.utc).isoformat() if post.get("created_utc") else None,
        "body":     body,
        "created":  datetime.fromtimestamp(post.get("created_utc", 0)).strftime("%Y-%m-%d"),
        "_boost":   0,
        "_source":  "reddit",
    }


# ═══════════════════════════════════════════════════════════════════
# 主流程
# ═══════════════════════════════════════════════════════════════════

def main():
    print("\n🔍 正在抓取高质量 AI 内容...\n")
    all_posts = []

    # ── Reddit ──
    for sub, sort, t in REDDIT_SOURCES:
        print(f"  📡 r/{sub} ({sort}/{t})")
        raw = fetch_reddit(sub, sort, t)
        for p in raw:
            if is_quality(p):
                s = summarize_reddit_post(p)
                s["period"] = t
                all_posts.append(s)

    # ── Hacker News ──
    print(f"  📡 Hacker News")
    for p in fetch_hackernews():
        if is_quality(p):
            all_posts.append(p)

    # ── GitHub Trending（daily + weekly 各抓一次，去重）──
    print(f"  📡 GitHub Trending (daily)")
    gh_daily = fetch_github_trending("daily")
    print(f"  📡 GitHub Trending (weekly)")
    gh_weekly = fetch_github_trending("weekly")

    # daily 优先，weekly 补充（避免同一项目重复）
    seen_repos = set()
    for p in gh_daily + gh_weekly:
        if p["url"] not in seen_repos:
            seen_repos.add(p["url"])
            p["_boost"] = boost_score(p)
            all_posts.append(p)

    # 新版五维排序：先对完整候选池评分，再合并话题并截取 Top 15
    top = rank(all_posts, datetime.now(timezone.utc))[:15]
    for p in top:
        p["_boost"] = p["rank_score"]  # 保留旧字段，供下游兼容

    # ── 展示 ──
    print(f"\n{'─'*74}")
    print(f"  共筛出 {len(top)} 条优质 AI 内容：")
    print(f"{'─'*74}\n")

    for i, p in enumerate(top, 1):
        src = p.get("_source", "")
        if src == "github":
            gained = p.get("stars_gained", 0)
            total  = p.get("comments", 0)   # total_stars stored here
            lang   = p.get("language", "")
            tag    = f"GitHub {'★' * min(gained // 2000 + 1, 5)}"
            meta   = f"⭐ +{gained:,} (共{total:,})  {lang}"
        elif src == "hn":
            tag  = "HackerNews"
            meta = f"⬆ {p['score']}  💬 {p['comments']}"
        else:
            tag  = f"r/{p['subreddit']}"
            meta = f"⬆ {p['score']}  💬 {p['comments']}"

        body_preview = f"\n     └─ {p['body'][:88]}..." if p.get("body") else ""
        print(f"  [{i:02d}]  {tag:<24} {p['created']}  {meta}")
        print(f"        [{p['rank_score']:.2f}] {p['title']}{body_preview}")
        print()

    print(f"{'─'*74}")

    with open("reddit_posts.json", "w", encoding="utf-8") as f:
        json.dump(top, f, ensure_ascii=False, indent=2)
    print(f"\n  💾 已保存至 reddit_posts.json\n")


if __name__ == "__main__":
    main()
