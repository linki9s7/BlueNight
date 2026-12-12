#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docs/STORY.md の会話ウィンドウの文字数を数える。

台本の記法（STORY.md 0.2 節）:
  > 話者「本文」            … 会話ウィンドウ 1 つ。
  本文の中の ／             … わざと入れる改行（無くてもよい。長い文はゲームが自動で折り返す）。
  >（……）                 … ト書き（画面に出ない。数えない）。

ルール（会話ウィンドウ 1 つにつき）:
  - 1 行の幅は 31 まで（全角を 1、半角 ASCII を 0.5 として数える）。超えた分は次の行へ折り返す。
  - 折り返したあとの行数が 2 行まで（3 行目は板の下にはみ出す）。

折り返し方はゲーム（Assets/002_Scripts/Dialogue/DialogueRunner.cs の ForDisplay）と同じにしてある:
行の頭に句読点・小さい字などが来るときは、前の行の最後の 1 字といっしょに次の行へ送る。
どちらかを変えたら、もう片方も合わせること。
（2026-12-13 までは 16 ドットの字で 1 行 22 字だった。ユーザーの希望で 12 ドットの字・1 行 31 字に変えた。）

使い方:
  python Tools/Story/count_lines.py [STORY.md のパス]
終了コード: 違反が無ければ 0、あれば 1。
"""

import sys
import os
import re

MAX_WIDTH = 31.0          # 1 行の幅（全角 31 文字分。DialogueRunner.CharsPerLine と同じ）
MAX_LINES = 2             # 1 ウィンドウの行数
MAX_SPEAKER = 8           # 話者名の長さの上限（これを超える「 行は本文とみなさず飛ばす）


def char_width(ch):
    """全角は 1、半角 ASCII は 0.5。"""
    return 0.5 if ord(ch) < 0x80 else 1.0


def line_width(s):
    return sum(char_width(c) for c in s)


NO_LINE_HEAD = "、。，．！？…‥ー」』）ゃゅょっぁぃぅぇぉゎャュョッァィゥェォヮ々"


def wrap(content):
    """ゲームと同じ折り返しをして、画面に出る行のリストを返す（／ は改行）。"""
    lines = [""]
    width = 0.0
    for c in content:
        if c == "／":
            lines.append("")
            width = 0.0
            continue
        w = char_width(c)
        if width + w > MAX_WIDTH:
            if c == " ":
                continue
            if c in NO_LINE_HEAD and lines[-1]:
                last = lines[-1][-1]
                lines[-1] = lines[-1][:-1]
                lines.append(last)
                width = char_width(last)
            else:
                lines.append("")
                width = 0.0
        lines[-1] += c
        width += w
    return lines


def iter_windows(path):
    """(行番号, 話者, 本文) を返す。"""
    with open(path, encoding="utf-8") as f:
        for no, raw in enumerate(f.readlines(), start=1):
            line = raw.rstrip("\n").rstrip("\r")
            line = re.sub(r"〔[^〕]*〕", "", line)  # 表情タグ〔expr〕は文字数に数えない
            stripped = line.lstrip()
            if not stripped.startswith(">"):
                continue
            body = stripped[1:].lstrip()        # 「>」と、そのあとの空白を外す
            if body.startswith("（") or body.startswith("("):
                continue                        # ト書き
            if "「" not in body:
                continue                        # セリフではない（ト書き・設計の文など）
            speaker, _, rest = body.partition("「")
            if len(speaker) > MAX_SPEAKER:
                continue                        # 本文中の「」を含む散文など
            # 最後の 」 までを本文とする（本文中の 『 』 はそのまま数える）
            if "」" not in rest:
                continue
            content = rest[: rest.rindex("」")]
            yield no, speaker.strip(), content


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(__file__), "..", "..", "docs", "STORY.md")
    path = os.path.normpath(path)

    total = 0
    problems = []
    for no, speaker, content in iter_windows(path):
        total += 1
        shown = wrap(content)
        if len(shown) > MAX_LINES:
            problems.append((no, speaker, content,
                             "行数 %d（2 行まで）：%s" % (len(shown), " ｜ ".join(shown))))

    print("STORY: %s" % path)
    print("会話ウィンドウ: %d 個を確認" % total)
    if not problems:
        print("OK: 2 行（1 行 31 文字）を超えるウィンドウはありません。")
        return 0
    print("NG: %d 件の違反" % len(problems))
    for no, speaker, content, why in problems:
        print("  %d 行目  %s「%s」 … %s" % (no, speaker, content, why))
    return 1


if __name__ == "__main__":
    sys.exit(main())
