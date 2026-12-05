#!/usr/bin/env python3
"""Offline reranker; optional live collection via original fetch_reddit.py. Python 3.9+."""
import argparse, json, re, math, importlib.util, statistics
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from urllib.parse import urlsplit, parse_qsl, urlencode
from pathlib import Path

WEIGHTS = dict(relevance=.30, knowledge=.25, heat=.20, freshness=.15, credibility=.10)
BOOST = 'model|research|paper|benchmark|release|open source|agent|llm|tool|dataset|training|inference|breakthrough|study|report|new|update|launch|gpt|claude|gemini|mistral|llama|diffusion'.split('|')
REL = ['work','office','email','student','study','learning','everyday','privacy','personal','cost','price','free','beginner','job','writing','search','school','teacher','family','用户','工作','学习','隐私','生活','免费']
KNOW = ['how','why','what','guide','explain','tutorial','compare','comparison','mistake','myth','test','evidence','study','research','benchmark','tips','example','difference','原理','为什么','如何','区别','教程','误区']
TECH = ['cuda','kernel','quantization','throughput','inference engine','tensor','compiler','gpu cluster']
OFFICIAL = {'openai.com','anthropic.com','deepmind.google','blog.google','ai.google.dev','docs.anthropic.com','help.openai.com','platform.openai.com'}
RESEARCH = {'arxiv.org','nature.com','science.org','aclanthology.org'}
MEDIA = {'reuters.com','apnews.com','theverge.com','wired.com','arstechnica.com'}

def hits(s, words):
    return [w for w in words if re.search(r'(?<![a-z0-9])'+re.escape(w)+r'(?![a-z0-9])',s)]
def host(u): return (urlsplit(u or '').hostname or '').lower()
def canon(u):
    p=urlsplit(u or '')
    if not p.hostname: return ''
    q=urlencode(sorted((k,v) for k,v in parse_qsl(p.query) if not k.startswith('utm_') and k not in ('ref','fbclid','gclid')))
    return p.hostname.lower().removeprefix('www.')+p.path.rstrip('/')+('?' + q if q else '')
def source(p): return p.get('_source','reddit')
def old_score(p):
    b=1+.6*(len((p.get('body') or '').strip())>100)+1*any(k in p['title'].lower() for k in BOOST)+.8*(p.get('subreddit') in ['MachineLearning','LocalLLaMA','HackerNews'])
    if source(p)=='github': b+=min(p.get('stars_gained',0)/1000,5)
    return p.get('score',0)*b

def date(s):
    try:
        d=datetime.fromisoformat(str(s).replace('Z','+00:00'))
        return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)
    except (ValueError,TypeError): return None

def percent(values,x):
    # Midrank, ties equal; singleton neutral. Shrink small cohorts toward 50.
    n=len(values)
    raw=100*(sum(v<x for v in values)+.5*sum(v==x for v in values))/n
    return 50+(raw-50)*n/(n+4)

def cohort(p): return (source(p),p.get('period','week' if source(p)=='reddit' else 'top'))
def credibility(p):
    h=host(p.get('url'))
    match=lambda domains:any(h==d or h.endswith('.'+d) for d in domains)
    if hits(p['title'].lower(),['rumor','leak','unconfirmed','传闻']): return 20,'unverified claim'
    if match(OFFICIAL): return 90,'official-domain candidate'
    if match(RESEARCH): return 75,'research-domain candidate; not fact checked'
    if match(MEDIA): return 70,'media-domain candidate'
    if source(p)=='github': return 55,'repository; claims not verified'
    return 40,'community or unknown source'

def tokens(p):
    stop=set('a an the is are to of for in on with and how why what new this that it you your just now released release launches launch'.split())
    return set(re.findall(r'[a-z0-9]+|[\u4e00-\u9fff]',p['title'].lower()))-stop

def duplicate(a,b):
    u,v=canon(a.get('url')),canon(b.get('url'))
    if u and u==v:return True
    x,y=tokens(a),tokens(b)
    return bool(x and y and len(x&y)>=3 and len(x&y)/len(x|y)>=.65) or a['title'].strip().casefold()==b['title'].strip().casefold()

def rank(posts,now):
    groups=defaultdict(list)
    for p in posts: groups[cohort(p)].append(p)
    scored=[]
    for p in posts:
        p=dict(p); g=groups[cohort(p)]; s=source(p)
        heat=percent([x.get('score',0) for x in g],p.get('score',0))
        if s!='github': heat=.7*heat+.3*percent([x.get('comments',0) for x in g],p.get('comments',0))
        t=(p['title']+' '+(p.get('body') or '')[:1500]).lower()
        r,k,tech=hits(t,REL),hits(t,KNOW),hits(t,TECH)
        relevance=max(0,min(100,25+18*len(r)-12*len(tech)))
        knowledge=min(100,25+17*len(k))
        d=date(p.get('published_at') or (p.get('created') if s!='github' else None))
        freshness=100*2**(-max(0,(now-d).total_seconds()/86400)/3) if d and d<=now else 35
        cred,reason=credibility(p)
        scores=dict(relevance=relevance,knowledge=knowledge,heat=heat,freshness=freshness,credibility=cred)
        p.update(rank_score=round(sum(scores[k]*WEIGHTS[k] for k in WEIGHTS),2),components={k:round(v,2) for k,v in scores.items()},relevance_hits=r,knowledge_hits=k,credibility_reason=reason,freshness_known=bool(d and d<=now),old_score=old_score(p))
        scored.append(p)
    unique=[]
    for p in sorted(scored,key=lambda x:(-x['rank_score'],x['title'],x.get('url',''))):
        link=dict(platform=source(p),title=p['title'],url=p.get('url'),discussion_url=p.get('discussion_url'))
        match=next((x for x in unique if duplicate(x,p)),None)
        if match is not None: match['related_sources'].append(link)
        else: p['related_sources']=[link]; unique.append(p)
    return unique

def collect(path):
    spec=importlib.util.spec_from_file_location('original_fetch',path); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    posts=[]
    for sub,sort,t in m.REDDIT_SOURCES:
        for raw in m.fetch_reddit(sub,sort,t):
            if m.is_quality(raw):
                p=m.summarize_reddit_post(raw);p['discussion_url']='https://www.reddit.com'+raw['permalink'] if raw.get('permalink') else None;p['period']=t;p['published_at']=datetime.fromtimestamp(raw['created_utc'],timezone.utc).isoformat() if raw.get('created_utc') else None;posts.append(p)
    # HN original function discards item ID. Fetch same candidate scope with IDs retained.
    ids=m.requests.get('https://hacker-news.firebaseio.com/v0/topstories.json',timeout=10).json()[:60]
    for i in ids:
        try:
            x=m.requests.get(f'https://hacker-news.firebaseio.com/v0/item/{i}.json',timeout=5).json()
            if not x or x.get('type')!='story' or x.get('score',0)<100 or not hits(x.get('title','').lower(),['ai','llm','gpt','claude','gemini','llama','mistral','machine learning','neural','model','openai','anthropic','diffusion','agent','transformer','inference','training','deepmind','nlp','benchmark']):continue
            u=f'https://news.ycombinator.com/item?id={i}';p=dict(title=x['title'],subreddit='HackerNews',score=x['score'],comments=x.get('descendants',0),url=x.get('url') or u,discussion_url=u,body=x.get('text',''),published_at=datetime.fromtimestamp(x['time'],timezone.utc).isoformat(),_source='hn')
            if m.is_quality(p):posts.append(p)
        except Exception as e: print('HN item failed:',i,e)
    seen=set()
    for period in ('daily','weekly'):
        for p in m.fetch_github_trending(period):
            if p['url'] not in seen:seen.add(p['url']);posts.append(p)
    return posts

def main():
    a=argparse.ArgumentParser();g=a.add_mutually_exclusive_group(required=True);g.add_argument('--input');g.add_argument('--fetcher');a.add_argument('--now');a.add_argument('--output',default='egg_ranked.json');a.add_argument('--top',type=int,default=15);args=a.parse_args()
    posts=json.loads(Path(args.input).read_text()) if args.input else collect(args.fetcher)
    now=date(args.now) if args.now else datetime.now(timezone.utc)
    if now is None: a.error('invalid --now')
    old=[];seen=set()
    for p in sorted(posts,key=old_score,reverse=True):
        if p['title'] not in seen:seen.add(p['title']);old.append(dict(p,old_score=old_score(p)))
    new=rank(posts,now)
    out=dict(candidate_count=len(posts),unique_count=len(new),old=old[:args.top],new=new[:args.top],weights=WEIGHTS)
    Path(args.output).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    for i,p in enumerate(new[:args.top],1):print(f'{i:2} {p["rank_score"]:6.2f} {p["title"]}')
if __name__=='__main__':main()
