#!/usr/bin/env python3
"""기사별 정적 페이지(a/<id>/index.html)·메인 사전렌더·sitemap.xml·rss.xml·robots.txt 생성. 기사 추가 후 반드시 실행: python3 build.py"""
import json, subprocess, html, os, shutil, re, time
from email.utils import format_datetime
from datetime import datetime, timezone, timedelta
BASE = "https://daecheon.co.kr"
KST = timezone(timedelta(hours=9))
DEFAULT_IMG = f"{BASE}/img/og-default.jpg"
js = "const window={};" + open("data/articles.js", encoding="utf-8").read() + ";console.log(JSON.stringify(window.ARTICLES))"
arts = json.loads(subprocess.run(["node"], input=js, capture_output=True, text=True, encoding="utf-8", check=True).stdout)  # stdin으로 넘김: 파일이 커져도 인자 길이 제한 없음
tpl = open("index.html", encoding="utf-8").read()
V = str(int(time.time()))
tpl = re.sub(r'(data/\w+\.js)(\?v=\d+)?"', lambda m: m.group(1) + "?v=" + V + '"', tpl)  # 캐시 무효화용 버전 번호
tpl = re.sub(r'<main class="wrap" id="app">.*?</main>', '<main class="wrap" id="app"></main>', tpl, count=1, flags=re.S)  # 이전 사전렌더 제거
e = html.escape
AI_NOTE = "<p>AI 활용 고지: 이 기사는 생성형 AI의 도움을 받아 작성했으며, 최종 책임은 대천투데이 발행인·편집인에게 있습니다.</p>"
AI_NOTE_OP = "<p>AI 활용 고지: 이 글은 필자의 의견을 바탕으로 생성형 AI의 도움을 받아 정리했으며, 책임은 필자와 대천투데이 발행인·편집인에게 있습니다.</p>"
def img_url(a): return f"{BASE}/{a['image']}" if a.get("image") else DEFAULT_IMG
def desc_of(a): return a.get("subtitle") or a["body"][0][:120]
def links(lst): return "<ul>" + "".join(f'<li><a href="/a/{x["id"]}/">{e(x["title"])}</a> <small>{x["date"]} · {e(x["section"])}</small></li>' for x in lst) + "</ul>"

SLUG = {"보령": "boryeong", "관광": "tour", "충남": "chungnam", "스포츠": "sports", "생활": "life", "의회": "council", "오피니언": "opinion"}
secs = [s for s in SLUG if any(a["section"] == s for a in arts)]
sec_nav = '<nav><a href="/">전체</a> ' + " ".join(f'<a href="/s/{SLUG[s]}/">{e(s)}</a>' for s in secs) + "</nav>"

# 1) 기사별 정적 페이지
art_tpl = re.sub(r"<!--home-meta-->.*?<!--/home-meta-->\n?", "", tpl, count=1, flags=re.S)  # 메인 전용 메타 제거
shutil.rmtree("a", ignore_errors=True)
for a in arts:
    url = f"{BASE}/a/{a['id']}/"
    desc = desc_of(a)
    pub = a["date"]  # 실제 게시 시각을 기록하지 않으므로 날짜만 표시
    mod = a.get("modified", pub)
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": a["title"][:110], "description": desc,
          "datePublished": pub, "dateModified": mod, "inLanguage": "ko-KR", "articleSection": a["section"],
          "image": [img_url(a)], "isAccessibleForFree": True,
          "author": {"@type": "Organization" if "편집국" in a.get("byline", "") else "Person", "name": a.get("byline", "대천투데이")},
          "publisher": {"@type": "NewsMediaOrganization", "name": "대천투데이", "url": BASE + "/", "logo": {"@type": "ImageObject", "url": DEFAULT_IMG}},
          "mainEntityOfPage": url}
    bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
          {"@type": "ListItem", "position": 1, "name": "대천투데이", "item": BASE + "/"},
          {"@type": "ListItem", "position": 2, "name": a["section"], "item": f"{BASE}/s/{SLUG[a['section']]}/"},
          {"@type": "ListItem", "position": 3, "name": a["title"], "item": url}]}
    head = (f'<title>{e(a["title"])} | 대천투데이</title>\n<meta name="description" content="{e(desc)}">\n<link rel="canonical" href="{url}">\n'
            f'<meta property="og:title" content="{e(a["title"])}">\n<meta property="og:description" content="{e(desc)}">\n<meta property="og:type" content="article">\n<meta property="og:url" content="{url}">\n'
            f'<meta property="og:image" content="{img_url(a)}">\n<meta property="article:published_time" content="{pub}">\n<meta property="article:section" content="{e(a["section"])}">\n'
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n<script type="application/ld+json">{json.dumps(bc, ensure_ascii=False)}</script>\n'
            f'<script>window.PAGE_ID={json.dumps(a["id"])}</script>')
    note = "" if a.get("ai") is False else (AI_NOTE_OP if a.get("section") == "오피니언" else AI_NOTE)
    img = (f'<figure><img src="/{a["image"]}" alt="{e(a.get("caption") or a["title"])}" width="1400" loading="lazy"><figcaption>{e(a.get("caption",""))}</figcaption></figure>' if a.get("image") else "")
    others = [x for x in arts if x["id"] != a["id"]]
    same = [x for x in others if x["section"] == a["section"]][:5]
    latest = [x for x in others if x not in same][:8]
    pre = (sec_nav + f'<article><p><a href="/">대천투데이</a> › <a href="/s/{SLUG[a["section"]]}/">{e(a["section"])}</a></p><h1>{e(a["title"])}</h1><p>{e(a.get("subtitle",""))}</p>'
           f'<p><time datetime="{pub}">{a["date"]}</time> · {e(a.get("byline",""))}</p>' + img
           + "".join(f"<p>{e(p)}</p>" for p in a["body"]) + "".join(f'<figure><img src="/{p["src"]}" alt="{e(p.get("caption",""))}" loading="lazy"><figcaption>{e(p.get("caption",""))}</figcaption></figure>' for p in a.get("photos", [])) + (f"<p>{e(a['correction'])}</p>" if a.get("correction") else "") + (f"<p>출처: {e(a['source'])}</p>" if a.get("source") else "") + note + "</article>"
           + (f'<section><h2>{e(a["section"])} 관련 기사</h2>{links(same)}</section>' if same else "")
           + f'<section><h2>최신 보령 뉴스</h2>{links(latest)}</section>')
    page = re.sub(r"<title>.*?</title>\s*<meta name=\"description\"[^>]*>\s*<meta property=\"og:site_name\"[^>]*>\s*<meta property=\"og:title\"[^>]*>\s*<meta property=\"og:type\"[^>]*>", lambda m: head + '\n<meta property="og:site_name" content="대천투데이">', art_tpl, count=1, flags=re.S)
    page = page.replace('<link rel="canonical" href="https://daecheon.co.kr/">\n', '', 1)  # 메인 canonical 제거(기사는 자체 canonical)
    assert "PAGE_ID" in page and "<!--home-meta-->" not in page
    page = page.replace('<main class="wrap" id="app"></main>', f'<main class="wrap" id="app">{pre}</main>', 1)
    os.makedirs(f"a/{a['id']}", exist_ok=True)
    open(f"a/{a['id']}/index.html", "w", encoding="utf-8").write(page)

# 2) 섹션별 정적 페이지 /s/<slug>/ (검색로봇이 따라갈 수 있는 실제 주소)
def item(a): return f'<article><h2><a href="/a/{a["id"]}/">{e(a["title"])}</a></h2><p><time datetime="{a["date"]}">{a["date"]}</time> · {e(a["section"])} · {e(desc_of(a))}</p></article>'
shutil.rmtree("s", ignore_errors=True)
for s in secs:
    L = [a for a in arts if a["section"] == s]
    url = f"{BASE}/s/{SLUG[s]}/"
    title = f"{s} 뉴스 | 대천투데이 보령 뉴스"
    desc = f"대천투데이 {s} 섹션 — 충남 보령 지역 인터넷신문의 {s} 관련 최신 기사 모음."
    head = (f'<title>{e(title)}</title>\n<meta name="description" content="{e(desc)}">\n<link rel="canonical" href="{url}">\n'
            f'<meta property="og:title" content="{e(title)}">\n<meta property="og:description" content="{e(desc)}">\n<meta property="og:type" content="website">\n<meta property="og:url" content="{url}">\n'
            f'<meta property="og:image" content="{DEFAULT_IMG}">\n<script>window.SEC_ID={json.dumps(s)}</script>')
    pre = sec_nav + f'<h1>{e(s)} 뉴스</h1>' + "".join(item(a) for a in L)
    page = re.sub(r"<title>.*?</title>\s*<meta name=\"description\"[^>]*>\s*<meta property=\"og:site_name\"[^>]*>\s*<meta property=\"og:title\"[^>]*>\s*<meta property=\"og:type\"[^>]*>", lambda m: head + '\n<meta property="og:site_name" content="대천투데이">', art_tpl, count=1, flags=re.S)
    page = page.replace('<link rel="canonical" href="https://daecheon.co.kr/">\n', '', 1)
    assert "SEC_ID" in page
    page = page.replace('<main class="wrap" id="app"></main>', f'<main class="wrap" id="app">{pre}</main>', 1)
    os.makedirs(f"s/{SLUG[s]}", exist_ok=True)
    open(f"s/{SLUG[s]}/index.html", "w", encoding="utf-8").write(page)

# 3) 메인 페이지 사전렌더(검색로봇용 최신 기사 목록; 화면은 스크립트가 바로 다시 그림)
home_pre = (sec_nav + '<h1>대천투데이 — 보령 뉴스·보령시 소식</h1><p>충남 보령 지역 인터넷신문. 보령시·보령시의회·대천해수욕장·읍면동 소식을 전합니다.</p>'
            + "".join(item(a) for a in arts[:40]))
home = tpl.replace('<main class="wrap" id="app"></main>', f'<main class="wrap" id="app">{home_pre}</main>', 1)
open("index.html", "w", encoding="utf-8").write(home)
# 404 페이지: 없는 주소로 와도 메인 화면과 기사 목록을 보여 줌(검색로봇에는 404 상태)
open("404.html", "w", encoding="utf-8").write(re.sub(r"<!--home-meta-->.*?<!--/home-meta-->\n?", "", home, count=1, flags=re.S)
    .replace('<link rel="canonical" href="https://daecheon.co.kr/">\n', '<meta name="robots" content="noindex">\n', 1))

# 4) sitemap.xml + 뉴스 사이트맵(최근 2일, 구글 뉴스용)
latest_date = arts[0]["date"] if arts else ""
urls = ([f"<url><loc>{BASE}/</loc><lastmod>{latest_date}</lastmod><changefreq>daily</changefreq></url>"]
        + [f"<url><loc>{BASE}/s/{SLUG[s]}/</loc><lastmod>{next(a['date'] for a in arts if a['section'] == s)}</lastmod><changefreq>daily</changefreq></url>" for s in secs]
        + [f"<url><loc>{BASE}/a/{a['id']}/</loc><lastmod>{a.get('modified', a['date'])}</lastmod></url>" for a in arts])
if latest_date:
    cut = (datetime.fromisoformat(latest_date) - timedelta(days=2)).date().isoformat()
    news = [a for a in arts if a["date"] >= cut]
    open("news-sitemap.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n'
        + "\n".join(f'<url><loc>{BASE}/a/{a["id"]}/</loc><news:news><news:publication><news:name>대천투데이</news:name><news:language>ko</news:language></news:publication>'
                    f'<news:publication_date>{a["date"]}</news:publication_date><news:title>{e(a["title"])}</news:title></news:news></url>' for a in news)
        + "\n</urlset>\n")
open("sitemap.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")

# 4) rss.xml (네이버 서치어드바이저·구글에 제출)
def rfc822(d): return format_datetime(datetime.fromisoformat(d + "T09:00:00").replace(tzinfo=KST))
items = "".join(f'<item><title>{e(a["title"])}</title><link>{BASE}/a/{a["id"]}/</link><guid isPermaLink="true">{BASE}/a/{a["id"]}/</guid>'
                f'<pubDate>{rfc822(a["date"])}</pubDate><category>{e(a["section"])}</category><description>{e(desc_of(a))}</description></item>\n' for a in arts[:50])
open("rss.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>대천투데이 | 보령 뉴스</title>'
    f'<link>{BASE}/</link><description>충남 보령 지역 인터넷신문 대천투데이</description><language>ko</language>'
    f'<lastBuildDate>{rfc822(latest_date) if latest_date else ""}</lastBuildDate>\n{items}</channel></rss>\n')
# AI 학습·수집 봇 차단 (사용자 결정 2026-12-31). 구글·네이버·다음·빙 검색 봇은 허용.
AI_BOTS = ["GPTBot", "ChatGPT-User", "OAI-SearchBot", "ClaudeBot", "Claude-User", "Claude-SearchBot", "anthropic-ai",
           "Google-Extended", "Applebot-Extended", "CCBot", "Bytespider", "PerplexityBot", "Perplexity-User",
           "meta-externalagent", "meta-externalfetcher", "FacebookBot", "Amazonbot", "cohere-ai", "cohere-training-data-crawler",
           "Diffbot", "YouBot", "Timpibot", "omgili", "omgilibot", "ImagesiftBot", "AI2Bot", "Ai2Bot-Dolma",
           "DeepSeekBot", "PanguBot", "Kangaroo Bot", "MistralAI-User", "DuckAssistBot", "Webzio-Extended"]
open("robots.txt", "w").write("".join(f"User-agent: {b}\n" for b in AI_BOTS) + "Disallow: /\n\n"
    f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\nSitemap: {BASE}/news-sitemap.xml\n")
print("built", len(arts), "pages")
