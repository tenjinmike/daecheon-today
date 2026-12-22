#!/usr/bin/env python3
"""기사별 정적 페이지(a/<id>/index.html)·sitemap.xml·robots.txt 생성. 기사 추가 후 반드시 실행: python3 build.py"""
import json, subprocess, html, os, shutil, re
BASE = "https://daecheon.co.kr"
js = "const window={};" + open("data/articles.js", encoding="utf-8").read() + ";console.log(JSON.stringify(window.ARTICLES))"
arts = json.loads(subprocess.run(["node"], input=js, capture_output=True, text=True, encoding="utf-8", check=True).stdout)  # stdin으로 넘김: 파일이 커져도 인자 길이 제한 없음
tpl = open("index.html", encoding="utf-8").read()
import time
V = str(int(time.time()))
tpl = re.sub(r'(data/\w+\.js)(\?v=\d+)?"', lambda m: m.group(1) + "?v=" + V + '"', tpl)
open("index.html", "w", encoding="utf-8").write(tpl)  # 캐시 무효화용 버전 번호
e = html.escape
shutil.rmtree("a", ignore_errors=True)
for a in arts:
    url = f"{BASE}/a/{a['id']}/"
    desc = a.get("subtitle") or a["body"][0][:120]
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": a["title"], "datePublished": a["date"] + "T09:00:00+09:00",
          "author": {"@type": "Organization", "name": a.get("byline", "대천투데이")}, "publisher": {"@type": "Organization", "name": "대천투데이"}, "mainEntityOfPage": url}
    if a.get("image"): ld["image"] = f"{BASE}/{a['image']}"
    head = (f'<title>{e(a["title"])} | 대천투데이</title>\n<meta name="description" content="{e(desc)}">\n<link rel="canonical" href="{url}">\n'
            f'<meta property="og:title" content="{e(a["title"])}">\n<meta property="og:description" content="{e(desc)}">\n<meta property="og:type" content="article">\n<meta property="og:url" content="{url}">\n'
            + (f'<meta property="og:image" content="{BASE}/{a["image"]}">\n' if a.get("image") else "")
            + f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n<script>window.PAGE_ID={json.dumps(a["id"])}</script>')
    pre = f'<article><h1>{e(a["title"])}</h1><p>{e(a.get("subtitle",""))}</p>' + "".join(f"<p>{e(p)}</p>" for p in a["body"]) + (f"<p>출처: {e(a['source'])}</p>" if a.get("source") else "") + ("" if a.get("ai") is False else ("<p>AI 활용 고지: 이 글은 필자의 의견을 바탕으로 생성형 AI의 도움을 받아 정리했으며, 책임은 필자와 대천투데이 발행인·편집인에게 있습니다.</p>" if a.get("section")=="오피니언" else "<p>AI 활용 고지: 이 기사는 생성형 AI의 도움을 받아 작성했으며, 최종 책임은 대천투데이 발행인·편집인에게 있습니다.</p>")) + "</article>"
    page = re.sub(r"<title>.*?</title>\s*<meta name=\"description\"[^>]*>\s*<meta property=\"og:site_name\"[^>]*>\s*<meta property=\"og:title\"[^>]*>\s*<meta property=\"og:type\"[^>]*>", lambda m: head + '\n<meta property="og:site_name" content="대천투데이">', tpl, count=1, flags=re.S)
    page = page.replace('<link rel="canonical" href="https://daecheon.co.kr/">\n', '', 1)  # 메인 canonical 제거(기사는 자체 canonical)
    assert "PAGE_ID" in page
    page = page.replace('<main class="wrap" id="app"></main>', f'<main class="wrap" id="app">{pre}</main>', 1)
    os.makedirs(f"a/{a['id']}", exist_ok=True)
    open(f"a/{a['id']}/index.html", "w", encoding="utf-8").write(page)
urls = [f"<url><loc>{BASE}/</loc><changefreq>daily</changefreq></url>"] + [f"<url><loc>{BASE}/a/{a['id']}/</loc><lastmod>{a['date']}</lastmod></url>" for a in arts]
open("sitemap.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")
open("robots.txt", "w").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
print("built", len(arts), "pages")
