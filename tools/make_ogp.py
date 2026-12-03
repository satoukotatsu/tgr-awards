#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SNS でシェアしたときのカード画像 ogp.png（1200x630）を作る。

使い方: python tools/make_ogp.py
build.py と違い Pillow と Windows の游明朝（yumindb.ttf / yumin.ttf）を使う。
年が増えても作り直さなくて済むよう、終わりの年は画像に入れていない。
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
FONTS = Path("C:/Windows/Fonts")
W, H = 1200, 630
INK, MUTED, RULE, VERMILION, PAPER = "#1d1d1f", "#6e6e73", "#d2d2d7", "#d70015", "#ffffff"


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def center(d, y, text, f, fill):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)


im = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(im)
d.rectangle([40, 40, W - 41, H - 41], outline=RULE, width=2)
center(d, 120, "非公式まとめ", font("yumin.ttf", 34), MUTED)
center(d, 200, "TGR札幌劇場祭", font("yumindb.ttf", 104), INK)
center(d, 330, "受 賞 歴", font("yumindb.ttf", 84), INK)
d.rectangle([W / 2 - 40, 455, W / 2 + 40, 459], fill=VERMILION)
center(d, 490, "2006年から、大賞と各賞を年別に", font("yumin.ttf", 36), MUTED)
im.save(BASE / "ogp.png", optimize=True)
print("ok")
