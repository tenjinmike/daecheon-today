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

# 1) 기사별 정적 페이지
art_tpl = re.sub(r"<!--home-meta-->.*?<!--/home-meta-->\n?", "", tpl, count=1, flags=re.S)  # 메인 전용 메타 제거
shutil.rmtree("a", ignore_errors=True)
for a in arts:
    url = f"{BASE}/a/{a['id']}/"
    desc = desc_of(a)
    pub = a["date"] + "T09:00:00+09:00"
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": a["title"][:110], "description": desc,
          "datePublished": pub, "dateModified": pub, "inLanguage": "ko-KR", "articleSection": a["section"],
          "image": [img_url(a)], "isAccessibleForFree": True,
          "author": {"@type": "Organization" if "편집국" in a.get("byline", "") else "Person", "name": a.get("byline", "대천투데이")},
          "publisher": {"@type": "NewsMediaOrganization", "name": "대천투데이", "url": BASE + "/", "logo": {"@type": "ImageObject", "url": DEFAULT_IMG}},
          "mainEntityOfPage": url}
    bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
          {"@type": "ListItem", "position": 1, "name": "대천투데이", "item": BASE + "/"},
          {"@type": "ListItem", "position": 2, "name": a["section"], "item": f"{BASE}/#/s/{a['section']}"},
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
    pre = (f'<article><p><a href="/">대천투데이</a> › {e(a["section"])}</p><h1>{e(a["title"])}</h1><p>{e(a.get("subtitle",""))}</p>'
           f'<p><time datetime="{pub}">{a["date"]}</time> · {e(a.get("byline",""))}</p>' + img
           + "".join(f"<p>{e(p)}</p>" for p in a["body"]) + (f"<p>출처: {e(a['source'])}</p>" if a.get("source") else "") + note + "</article>"
           + (f'<section><h2>{e(a["section"])} 관련 기사</h2>{links(same)}</section>' if same else "")
           + f'<section><h2>최신 보령 뉴스</h2>{links(latest)}</section>')
    page = re.sub(r"<title>.*?</title>\s*<meta name=\"description\"[^>]*>\s*<meta property=\"og:site_name\"[^>]*>\s*<meta property=\"og:title\"[^>]*>\s*<meta property=\"og:type\"[^>]*>", lambda m: head + '\n<meta property="og:site_name" content="대천투데이">', art_tpl, count=1, flags=re.S)
    page = page.replace('<link rel="canonical" href="https://daecheon.co.kr/">\n', '', 1)  # 메인 canonical 제거(기사는 자체 canonical)
    assert "PAGE_ID" in page and "<!--home-meta-->" not in page
    page = page.replace('<main class="wrap" id="app"></main>', f'<main class="wrap" id="app">{pre}</main>', 1)
    os.makedirs(f"a/{a['id']}", exist_ok=True)
    open(f"a/{a['id']}/index.html", "w", encoding="utf-8").write(page)

# 2) 메인 페이지 사전렌더(검색로봇용 최신 기사 목록; 화면은 스크립트가 바로 다시 그림)
home_pre = ('<h1>대천투데이 — 보령 뉴스·보령시 소식</h1><p>충남 보령 지역 인터넷신문. 보령시·보령시의회·대천해수욕장·읍면동 소식을 전합니다.</p>'
            + "".join(f'<article><h2><a href="/a/{a["id"]}/">{e(a["title"])}</a></h2><p><time datetime="{a["date"]}">{a["date"]}</time> · {e(a["section"])} · {e(desc_of(a))}</p></article>' for a in arts[:40]))
home = tpl.replace('<main class="wrap" id="app"></main>', f'<main class="wrap" id="app">{home_pre}</main>', 1)
open("index.html", "w", encoding="utf-8").write(home)

# 3) sitemap.xml
latest_date = arts[0]["date"] if arts else ""
urls = [f"<url><loc>{BASE}/</loc><lastmod>{latest_date}</lastmod><changefreq>daily</changefreq></url>"] + [f"<url><loc>{BASE}/a/{a['id']}/</loc><lastmod>{a['date']}</lastmod></url>" for a in arts]
open("sitemap.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")

# 4) rss.xml (네이버 서치어드바이저·구글에 제출)
def rfc822(d): return format_datetime(datetime.fromisoformat(d + "T09:00:00").replace(tzinfo=KST))
items = "".join(f'<item><title>{e(a["title"])}</title><link>{BASE}/a/{a["id"]}/</link><guid isPermaLink="true">{BASE}/a/{a["id"]}/</guid>'
                f'<pubDate>{rfc822(a["date"])}</pubDate><category>{e(a["section"])}</category><description>{e(desc_of(a))}</description></item>\n' for a in arts[:50])
open("rss.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>대천투데이 | 보령 뉴스</title>'
    f'<link>{BASE}/</link><description>충남 보령 지역 인터넷신문 대천투데이</description><language>ko</language>'
    f'<lastBuildDate>{rfc822(latest_date) if latest_date else ""}</lastBuildDate>\n{items}</channel></rss>\n')
open("robots.txt", "w").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
print("built", len(arts), "pages")
