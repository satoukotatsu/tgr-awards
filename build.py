#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data/awards.json から index.html（表紙）・年別ページ YYYY.html・awards-data.md・
sitemap.xml・robots.txt・llms.txt を再生成する。

使い方: python build.py
標準ライブラリのみ使用。
"""
import html
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "awards.json"

# ブラウザのタブや検索結果で公式サイトと取り違えられないよう、<title> には必ず付ける
UNOFFICIAL = "（非公式）"

# 公開先（CNAME と同じ）。canonical・OGP・sitemap は絶対 URL が必要なため
SITE_URL = "https://tgr.iq5000.jp/"
OGP_IMAGE = SITE_URL + "ogp.png"  # tools/make_ogp.py で作る

GENERATED_NOTICE ="このファイルは build.py により data/awards.json から自動生成されています。直接編集しないでください。"


def esc(s):
    return html.escape(s, quote=True)


def source_html(src):
    """出典項目をHTML化。urlがlabel内に含まれる場合はその部分をリンク化する。"""
    label = src["label"]
    url = src.get("url")
    if url and url in label:
        link = '<a href="{0}">{0}</a>'.format(esc(url))
        return esc(label).replace(esc(url), link)
    if url:
        return '<a href="{0}">{1}</a>'.format(esc(url), esc(label))
    return esc(label)


FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@300;500'
         '&family=Shippori+Mincho:wght@400;500;700&display=swap" rel="stylesheet">')


def contact_html(meta):
    """誤りの指摘・掲載取り下げの連絡先。text 内の {link} をリンクに置き換える。"""
    c = meta["contact"]
    link = '<a href="{}">{}</a>'.format(esc(c["url"]), esc(c["label"]))
    return esc(c["text"]).replace("{link}", link)


def edition(y):
    """第N回。2006年が第1回で、ページ番号（ノンブル）にも使う。"""
    return y["year"] - 2005


def page_file(y):
    return "{}.html".format(y["year"])


def spine_html(years, current=None):
    """PCの縦の背表紙と、スマホの上部バー（年の選択つき）。
    current が None のときは表紙（目次）を現在ページとして扱う。"""
    toc_cur = ' aria-current="page"' if current is None else ""
    links = []
    for y in reversed(years):
        cur = ' aria-current="page"' if y is current else ""
        links.append('<a href="{}"{}>{}</a>'.format(page_file(y), cur, y["year"]))

    out = ['<nav class="spine" aria-label="年">',
           '  <a class="spine-toc" href="index.html"{}>目次</a>'.format(toc_cur)]
    out += ["  " + a for a in links]
    out.append("</nav>")

    # スマホでは背表紙の代わりにこのバーを出す。JSなしで開閉できるよう <details> を使う
    if current:
        summary = '{}<span class="bar-unit">年</span>'.format(current["year"])
    else:
        summary = "年を選ぶ"
    out += ['<header class="bar">',
            '  <a class="bar-site" href="index.html">TGR受賞歴</a>',
            '  <details class="bar-years">',
            "    <summary>{}</summary>".format(summary),
            '    <nav aria-label="年">']
    out += ["      " + a for a in links]
    out += ["    </nav>", "  </details>", "</header>"]
    return "\n".join(out)


def work_class(base, work):
    # 明朝の『は字面の左半分が空きなので、そのまま置くと上の団体名より字下がりして見える。
    # 『で始まる作品欄だけ CSS で半角ぶら下げるための印
    return base + " quoted" if work.startswith("『") else base


def winner_html(i, r):
    cls = []
    if r.get("grand"):
        cls.append("grand")
    if r["recipient"] == "該当なし":
        cls.append("none")
    attr = ' class="{}"'.format(" ".join(cls)) if cls else ""
    body = '<p class="name">{}</p>'.format(esc(r["recipient"]))
    if r.get("work"):
        body += '<p class="{}">{}</p>'.format(work_class("work", r["work"]), esc(r["work"]))
    # 「オーディエンス賞 ホームラン賞」のように親賞と部門が空白で並ぶ賞名は、
    # 1行で団体名の欄に迫らないよう部門を下段に落とす
    award = "<br>".join(esc(a) for a in r["award"].split(" "))
    return ('    <li{} style="--i: {}">\n'
            '      <span class="award">{}</span>\n'
            '      <div>{}</div>\n'
            '    </li>').format(attr, i, award, body)


def sources_html(y):
    if not y.get("sources"):
        return ""
    out = ['  <section class="sources">', "    <h2>出典</h2>", "    <ol>"]
    out += ["      <li>{}</li>".format(source_html(s)) for s in y["sources"]]
    out += ["    </ol>", "  </section>"]
    return "\n".join(out)


def turn_html(prev, nxt):
    left = '<a href="{}" rel="prev">← {}</a>'.format(page_file(prev), prev["year"]) if prev else "<span></span>"
    right = '<a href="{}" rel="next">{} →</a>'.format(page_file(nxt), nxt["year"]) if nxt else "<span></span>"
    return '  <nav class="turn" aria-label="前後の年">\n    {}\n    {}\n  </nav>'.format(left, right)


def page_url(path):
    """index.html はディレクトリの URL（末尾 /）を正規の URL とする。"""
    return SITE_URL if path == "index.html" else SITE_URL + path


def award_line(r):
    """「大賞：MAM『法王庁の避妊法』」の形の1行。『…』で始まらない作品欄は括弧書きにする。"""
    work = r.get("work", "")
    if work and not work.startswith("『"):
        work = "（{}）".format(work)
    return "{}：{}{}".format(r["award"], r["recipient"], work)


def jsonld_html(obj):
    """構造化データ（schema.org）。</script> で途切れないよう </ をエスケープする。"""
    body = json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return '<script type="application/ld+json">\n{}\n</script>'.format(body)


def website_ld(meta):
    return {"@type": "WebSite", "name": meta["title"] + UNOFFICIAL, "url": SITE_URL, "inLanguage": "ja"}


def year_ld(meta, y, title, desc):
    """年ページ：その回の受賞一覧（ItemList）と出典（citation）。"""
    name = "TGR札幌劇場祭{}（第{}回）".format(y["year"], edition(y))
    return {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "description": desc,
        "url": page_url(page_file(y)),
        "inLanguage": "ja",
        "dateModified": meta["updated"],
        "isPartOf": website_ld(meta),
        "about": {"@type": "Event", "name": name, "location": {"@type": "Place", "name": "札幌市"}},
        "mainEntity": {
            "@type": "ItemList",
            "name": name + " 受賞一覧",
            "itemListElement": [{"@type": "ListItem", "position": i, "name": award_line(r)}
                                for i, r in enumerate(y["rows"], 1)],
        },
        "citation": [s["url"] for s in y.get("sources", []) if s.get("url")],
    }


def cover_ld(meta, years):
    """表紙：サイト全体と、各年ページへの一覧（年と大賞）。"""
    site = dict(website_ld(meta), **{"@context": "https://schema.org", "description": meta["description"]})
    toc = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": meta["title"] + " 年別一覧",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "url": page_url(page_file(y)),
             "name": "{}年（第{}回） {}".format(y["year"], edition(y),
                                             award_line(next(r for r in y["rows"] if r.get("grand"))))}
            for i, y in enumerate(reversed(years), 1)],
    }
    return [site, toc]


def page_shell(title, desc, spine, main, path, site_name, ld):
    url = page_url(path)
    return """<!DOCTYPE html>
<!-- {notice} -->
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{desc}">
<title>{title}</title>
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{site_name}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
{ld}
{fonts}
<link rel="stylesheet" href="style.css">
</head>
<body>
{spine}

{main}
</body>
</html>
""".format(notice=GENERATED_NOTICE, desc=esc(desc), title=esc(title),
           url=esc(url), og_type="website" if path == "index.html" else "article",
           site_name=esc(site_name), image=esc(OGP_IMAGE), ld=jsonld_html(ld),
           fonts=FONTS, spine=spine, main=main)


def year_page_html(data, idx):
    meta = data["meta"]
    years = data["years"]
    y = years[idx]
    prev = years[idx - 1] if idx > 0 else None
    nxt = years[idx + 1] if idx + 1 < len(years) else None
    g = next(r for r in y["rows"] if r.get("grand"))

    out = ['<main class="page">',
           '  <section class="year">',
           '    <p class="eyebrow">第{}回</p>'.format(edition(y)),
           "    <h1>{}</h1>".format(y["year"]),
           '    <span class="year-unit">年</span>']
    if y.get("label"):
        out.append('    <p class="year-label">{}</p>'.format(esc(y["label"])))
    out += ["  </section>", "", '  <ol class="winners">']
    out += [winner_html(i, r) for i, r in enumerate(y["rows"], 1)]
    out.append("  </ol>")
    for note in y.get("notes", []):
        out.append('  <p class="notes">{}</p>'.format(esc(note)))
    out += ["", sources_html(y), "", turn_html(prev, nxt), "",
            '  <p class="disclaimer">{}<br>{}</p>'.format(esc(meta["lead"]), contact_html(meta)),
            '  <footer class="folio">— {} —</footer>'.format(edition(y)),
            "</main>"]

    title = "{}年 | {}{}".format(y["year"], meta["title"], UNOFFICIAL)
    desc = "{} {}年（第{}回）の受賞結果。大賞：{}{}。非公式のまとめ。".format(
        meta["title"], y["year"], edition(y), g["recipient"], g.get("work", ""))
    return page_shell(title, desc, spine_html(years, y), "\n".join(out),
                      page_file(y), meta["title"] + UNOFFICIAL, year_ld(meta, y, title, desc))


def system_notes_html(notes):
    out = ['    <dl>']
    for n in notes:
        out.append("      <dt>{}</dt>".format(esc(n["head"])))
        dd = esc(n["body"])
        if n.get("children"):
            dd += "<ul>" + "".join("<li><strong>{}</strong>：{}</li>".format(
                esc(c["head"]), esc(c["body"])) for c in n["children"]) + "</ul>"
        out.append("      <dd>{}</dd>".format(dd))
    out.append("    </dl>")
    return "\n".join(out)


def cover_html(data):
    """表紙：題名・はしがき・目次・賞のしくみ・奥付。"""
    meta = data["meta"]
    years = data["years"]
    y0, y1 = years[0]["year"], years[-1]["year"]

    toc = []
    for y in reversed(years):
        g = next(r for r in y["rows"] if r.get("grand"))
        grand = '<span class="toc-name">{}</span>'.format(esc(g["recipient"]))
        if g.get("work"):
            grand += '<span class="{}">{}</span>'.format(work_class("toc-work", g["work"]), esc(g["work"]))
        toc.append('      <li><a href="{}"><span class="toc-year">{}</span>'
                   '<span class="toc-grand">{}</span><span class="toc-folio">{}</span></a></li>'.format(
                       page_file(y), y["year"], grand, edition(y)))

    main = """<main class="page cover">
  <section class="cover-title">
    <p class="eyebrow">札幌劇場祭 TGR　第1回–第{e1}回</p>
    <p class="cover-years">{y0}<span>–</span>{y1}</p>
    <h1>{title_phrases}</h1>
    <p class="intro">{intro}</p>
  </section>

  <section class="toc">
    <h2>目次</h2>
    <p class="toc-head" aria-hidden="true"><span>年</span><span>大賞</span><span>頁</span></p>
    <ol>
{toc}
    </ol>
  </section>

  <section class="system">
    <h2>賞のしくみ</h2>
{system}
  </section>

  <footer class="colophon">
    <p>{lead}</p>
    <p>{contact}</p>
    <p>{footer}</p>
    <p>最終更新 {updated}</p>
  </footer>
</main>""".format(
        e1=edition(years[-1]), y0=y0, y1=y1,
        # 狭い画面で「受／賞歴」のように語の途中で折り返さないよう、空白区切りの語ごとに包む
        title_phrases=" ".join('<span class="phrase">{}</span>'.format(esc(w)) for w in meta["title"].split()),
        intro=esc(meta["intro"]), toc="\n".join(toc),
        system=system_notes_html(meta["system_notes"]),
        lead=esc(meta["lead"]), contact=contact_html(meta), footer=esc(meta["footer"]), updated=esc(meta["updated"]))
    return page_shell(meta["title"] + UNOFFICIAL, meta["description"], spine_html(years), main,
                      "index.html", meta["title"] + UNOFFICIAL, cover_ld(meta, years))


def system_notes_md(notes):
    lines = []
    for n in notes:
        lines.append("- **{}**: {}".format(n["head"], n["body"]))
        for c in n.get("children", []):
            lines.append("  - **{}**: {}".format(c["head"], c["body"]))
    return "\n".join(lines)


def row_md(r):
    work = r.get("work", "")
    # 『…』で始まらない作品欄（俳優賞の所属団体名など）は括弧書きとして出力
    if work and not work.startswith("『"):
        work = "（{}）".format(work)
    line = "- {} {}： {}{}".format(r["acc"], r["award"], r["recipient"], work)
    # 根拠・出処の注記は調査記録（md）にのみ残す
    if r.get("ev"):
        line += "（{}）".format(r["ev"])
    return line


def build_md(data):
    meta = data["meta"]
    legend = meta["legend"]
    legend_md = "、".join("{}={}".format(k, v) for k, v in legend.items())

    parts = [
        "<!-- {} -->".format(GENERATED_NOTICE),
        "# {}データ（調査結果）".format(meta["title"]),
        meta["intro_md"],
        "## 賞の仕組み・名称変遷（年表に記す凡例）",
        system_notes_md(meta["system_notes"]),
        "凡例： " + legend_md,
        "---",
    ]

    for y in data["years"]:
        head = "## {}年".format(y["year"])
        if y.get("label"):
            head += "（{}）".format(y["label"])
        lines = [head, ""]
        lines.extend(row_md(r) for r in y["rows"])
        for note in y.get("notes", []) + y.get("research_notes", []):
            if note.startswith("公式注記"):
                lines.append("- " + note)
            else:
                lines.append("- 注記： " + note)
        if y.get("sources"):
            def src_md(s):
                return s["label"] + ("（{}）".format(s["url"]) if s.get("url") else "")
            lines.append("- 出典: " + ", ".join(src_md(s) for s in y["sources"]))
        parts.append("\n".join(lines))

    parts.append("---\n\n" + data["appendix_md"])
    return "\n\n".join(parts) + "\n"


def sitemap_xml(data):
    """全ページの URL。lastmod はデータ全体の最終更新日（meta.updated）をそのまま使う。"""
    paths = ["index.html"] + [page_file(y) for y in reversed(data["years"])]
    urls = "\n".join("  <url><loc>{}</loc><lastmod>{}</lastmod></url>".format(
        esc(page_url(p)), esc(data["meta"]["updated"])) for p in paths)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            "{}\n</urlset>\n".format(urls))


def llms_txt(data):
    """AI 向けの案内（llmstxt.org の形式）。全年の結果をまとめた awards-data.md と JSON の場所を示す。"""
    meta = data["meta"]
    years = data["years"]
    lines = [
        "# " + meta["title"] + UNOFFICIAL, "",
        "> " + meta["description"], "",
        meta["intro"], "",
        meta["footer"], "",
        "最終更新: {}。凡例（確度）: {}".format(
            meta["updated"], "、".join("{}={}".format(k, v) for k, v in meta["legend"].items())), "",
        "## データ", "",
        "- [受賞歴データ（全年・Markdown）]({}awards-data.md): 全年の受賞・注記・出典・確度を1ファイルにまとめた調査記録".format(SITE_URL),
        "- [受賞歴データ（JSON）]({}data/awards.json): サイトの元データ".format(SITE_URL), "",
        "## 年別ページ", "",
    ]
    for y in reversed(years):
        g = next(r for r in y["rows"] if r.get("grand"))
        lines.append("- [{}年（第{}回）]({}): {}".format(
            y["year"], edition(y), page_url(page_file(y)), award_line(g)))
    return "\n".join(lines) + "\n"


def robots_txt():
    # 検索エンジンも AI のクローラーも含め、すべて許可する
    return "User-agent: *\nAllow: /\n\nSitemap: {}sitemap.xml\n".format(SITE_URL)


def main():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    (BASE / "index.html").write_text(cover_html(data), encoding="utf-8")
    for i, y in enumerate(data["years"]):
        (BASE / page_file(y)).write_text(year_page_html(data, i), encoding="utf-8")
    (BASE / "awards-data.md").write_text(build_md(data), encoding="utf-8")
    (BASE / "sitemap.xml").write_text(sitemap_xml(data), encoding="utf-8")
    (BASE / "robots.txt").write_text(robots_txt(), encoding="utf-8")
    (BASE / "llms.txt").write_text(llms_txt(data), encoding="utf-8")
    print("generated: index.html, {}-{}.html, awards-data.md, sitemap.xml, robots.txt, llms.txt".format(
        data["years"][0]["year"], data["years"][-1]["year"]))


if __name__ == "__main__":
    main()
