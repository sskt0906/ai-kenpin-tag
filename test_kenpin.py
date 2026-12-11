"""AI検品タグ（最小版）のテスト"""

import subprocess
import sys
from pathlib import Path

from kenpin import check, extract_numbers

HERE = Path(__file__).parent


def test_pass_when_all_numbers_are_in_source():
    assert check("割引は10％、上限は5,000円", "10％割引、上限5000円です") == []


def test_fail_when_number_is_not_in_source():
    assert check("割引は10％", "割引は20％です") == ["20"]


def test_fullwidth_and_halfwidth_are_the_same():
    assert check("割引は10％", "割引は１０％です") == []


def test_commas_are_ignored():
    assert check("上限は10000円", "上限は10,000円です") == []


def test_decimal_trailing_zero_is_the_same():
    assert check("税率は10％", "税率は10.0％です") == []


def test_digits_inside_id_are_not_counted():
    # REQ-2026-001 の 2026 と 001 は、数字として数えない
    assert check("割引は10％", "要件REQ-2026-001により10％割引です") == []


def test_missing_numbers_are_reported_once():
    assert check("割引は10％", "20％、20％、30％です") == ["20", "30"]


def test_no_numbers_in_answer_is_pass():
    assert check("割引は10％", "割引が受けられます") == []


def test_extract_numbers_keeps_written_form():
    assert extract_numbers("上限は10,000円") == [("10,000", "10000")]


def test_cli_pass_exit_code():
    result = subprocess.run(
        [sys.executable, str(HERE / "kenpin.py"),
         str(HERE / "samples" / "source.txt"),
         str(HERE / "samples" / "answer-pass.txt")],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert result.stdout.startswith("PASS")


def test_cli_fail_exit_code():
    result = subprocess.run(
        [sys.executable, str(HERE / "kenpin.py"),
         str(HERE / "samples" / "source.txt"),
         str(HERE / "samples" / "answer-fail.txt")],
        capture_output=True, text=True,
    )
    assert result.returncode == 1
    assert "20 は元の文書にありません" in result.stdout
    assert "10,000 は元の文書にありません" in result.stdout


def test_cli_missing_file_exit_code():
    result = subprocess.run(
        [sys.executable, str(HERE / "kenpin.py"), "ない.txt", "ない2.txt"],
        capture_output=True, text=True,
    )
    assert result.returncode == 2
