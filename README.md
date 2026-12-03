# TGR札幌劇場祭 受賞歴

札幌劇場祭（TGR / Theater Go Round）2006–2026年の受賞結果を年別に一覧化した非公式まとめ。静的サイトとして公開・継続更新できる構成。

## 構成

```
data/awards.json   唯一のデータソース（全受賞行・注記・出典・確度）
build.py           生成スクリプト（標準ライブラリのみ）
style.css          表紙・年別ページ共通のスタイル（冊子風）
favicon.svg        ファビコン（朱の角丸に白の T）。favicon.ico・apple-touch-icon.png は同じ図形の PNG/ICO 版
index.html         生成物：表紙（題名・目次・賞のしくみ・奥付）。直接編集しない
2006.html…         生成物：1年＝1ページ（第N回＝ページ番号）。直接編集しない
mock/              冊子風リデザインのモックと方向性メモ
awards-data.md     生成物（調査記録。直接編集しない）
sitemap.xml        生成物：全ページの URL（検索エンジン向け）。直接編集しない
robots.txt         生成物：クローラーへの案内と sitemap の場所。直接編集しない
llms.txt           生成物：AI 向けの案内（awards-data.md・JSON の場所と各年の大賞）。直接編集しない
ogp.png            SNS でシェアしたときのカード画像（1200x630）。tools/make_ogp.py で作る
```

## 更新手順

1. `data/awards.json` を編集する（`meta.updated` の日付も更新）
2. `python build.py` を実行 → `index.html`・`YYYY.html`・`awards-data.md`・`sitemap.xml`・`robots.txt`・`llms.txt` が再生成される

JSON の各行は `{"award": 賞名, "recipient": 受賞者・団体, "work": 作品, "acc": "◎|○|△", "grand": true（大賞のみ）}`。年の補足は `label`、表の下の注記は `notes`、出典は `sources`（`url` が無い項目は `label` のみ）。

## 公開方法

`index.html`・`YYYY.html`・`style.css`・favicon の3ファイル・`ogp.png`・`sitemap.xml`・`robots.txt`・`llms.txt`・`awards-data.md`・`data/` をそのまま GitHub Pages 等の静的ホスティングに置く。JavaScript不使用のためビルド不要。

公開先の URL は `build.py` の `SITE_URL`（CNAME と同じ）。canonical・OGP・sitemap・構造化データ・llms.txt の絶対 URL はここから作るので、ドメインを変えたらここも直す。
