#!/usr/bin/env python3
"""AI検品タグ（最小版）

AIの答えの中の数字が、元の文書にあるかどうかだけを見る。
判定するのはAIではなく、このプログラムである。同じ入力なら毎回同じ判定になる。

使い方:
    python kenpin.py 元の文書.txt AIの答え.txt

終了コード:
    0 = PASS（数字が全部、元の文書にある）
    1 = FAIL（元の文書にない数字がある）
    2 = ツール自体のエラー（ファイルがない等）
"""

import re
import sys
import unicodedata
from decimal import Decimal
from pathlib import Path

# IDらしいもの（英字を含む英数字の塊）。中の数字は数えない。
# 例: REQ-2026-001, ABC123, GPT-4
ID_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*")

# 数字。カンマ区切りと小数に対応する。例: 10, 5,000, 3.14
NUMBER_PATTERN = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")


def normalize(text: str) -> str:
    """全角を半角にそろえる。例: １０％ → 10%"""
    return unicodedata.normalize("NFKC", text)


def canonical(number_text: str) -> str:
    """数字の表記ゆれをそろえる。例: 10,000 → 10000、10.0 → 10"""
    value = Decimal(number_text.replace(",", ""))
    return format(value.normalize(), "f")


def extract_numbers(text: str) -> list[tuple[str, str]]:
    """文章から数字を拾う。(書かれていた形, そろえた形) の一覧を返す。

    IDの中の数字は拾わない。
    """
    normalized = normalize(text)
    masked = ID_PATTERN.sub(lambda m: " " * len(m.group()), normalized)
    return [(m.group(), canonical(m.group())) for m in NUMBER_PATTERN.finditer(masked)]


def check(source_text: str, answer_text: str) -> list[str]:
    """元の文書にない数字を、書かれていた形で返す。重複は除く。

    空の一覧が返れば PASS、1つでもあれば FAIL である。
    """
    source_numbers = {canonical_form for _, canonical_form in extract_numbers(source_text)}
    missing: list[str] = []
    seen: set[str] = set()
    for written, canonical_form in extract_numbers(answer_text):
        if canonical_form not in source_numbers and canonical_form not in seen:
            missing.append(written)
            seen.add(canonical_form)
    return missing


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("使い方: python kenpin.py 元の文書.txt AIの答え.txt", file=sys.stderr)
        return 2

    try:
        source_text = Path(argv[1]).read_text(encoding="utf-8")
        answer_text = Path(argv[2]).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        print(f"エラー: ファイルを読めませんでした（{error}）", file=sys.stderr)
        return 2

    missing = check(source_text, answer_text)
    checked = len(extract_numbers(answer_text))

    if not missing:
        print(f"PASS（数字{checked}件、すべて元の文書にあります）")
        return 0

    print("FAIL")
    for written in missing:
        print(f"  {written} は元の文書にありません")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
