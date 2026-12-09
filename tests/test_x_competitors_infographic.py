# -*- coding: utf-8 -*-
"""Tests for the x-content-studio competitor analyzer and infographic renderer."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / ".claude/skills/x-content-studio/scripts"
TEMPLATES = ROOT / ".claude/skills/x-content-studio/templates"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ac = _load("analyze_competitors")
ri = _load("render_infographic")


def _tweet(text, likes, rts=0, replies=0, when="2026-12-01T17:00:00Z", url=""):
    return {"text": text, "url": url, "published_at": when,
            "raw": {"likes": likes, "retweets": rts, "replies": replies}}


def _write(path, items):
    path.write_text(json.dumps({"ok": True, "items": items}, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def raw_dir(tmp_path):
    small = [_tweet("تحديث عادي", 10) for _ in range(6)]
    small.append(_tweet("٣٫٢٪ نمو الاقتصاد\nوش يعني لك؟", 300, 40, 20, url="https://x.com/small/9"))
    big = [_tweet("AI news today", 1000, 100, 50) for _ in range(5)]
    big.append(_tweet("🧵 5 AI tools\n1/", "9.5K", 800, 200, url="https://x.com/big/7"))
    big.append(_tweet("RT @x: ignored", 99999))
    big.append(_tweet("@someone reply ignored", 99999))
    _write(tmp_path / "small.json", small)
    _write(tmp_path / "big.json", big)
    return tmp_path


def test_outlier_ratio_is_relative_to_each_accounts_median(raw_dir):
    accounts = ac.load_accounts(ac.collect_files([str(raw_dir)]))
    assert set(accounts) == {"small", "big"}
    assert len(accounts["big"]) == 6  # retweet and reply dropped
    hit = max(accounts["small"], key=lambda t: t["ratio"])
    assert hit["score"] == 420 and hit["ratio"] == pytest.approx(42.0)
    # the small account's hit outranks the big account's despite far fewer likes
    md = ac.build_report(accounts, top=5, date="2026-12-09")
    assert md.index("https://x.com/small/9") < md.index("https://x.com/big/7")
    assert "×42.0" in md and "@small" in md and "أفكار للتكييف" in md


def test_formats_and_buckets():
    assert ac.format_of("🧵 thread\n1/") == "ثريد"
    assert ac.format_of("نقاط:\n1. أ\n2. ب\n3. ج") == "قائمة"
    assert ac.format_of("خبر https://x.com/a") == "مع رابط"
    assert ac.length_bucket("قصير") == "قصيرة (<80)"


def test_report_escapes_table_pipes_and_handles_empty():
    assert "لا توجد تغريدات" in ac.build_report({})
    acc = {"a": [{"text": "a | b", "score": 5, "ratio": 5.0, "handle": "a", "url": "",
                  "created": None, "is_rt": False, "is_reply": False}]}
    assert "a ¦ b" in ac.build_report(acc, date="2026-12-09")


def test_cli_writes_report(raw_dir, tmp_path):
    out = tmp_path / "report.md"
    assert ac.main([str(raw_dir), "--out", str(out)]) == 0
    assert "رصد المنافسين" in out.read_text(encoding="utf-8")


@pytest.mark.parametrize("layout", ["stats", "list", "compare"])
def test_templates_render_to_html(layout):
    spec = json.loads((TEMPLATES / f"infographic-{layout}.json").read_text(encoding="utf-8"))
    doc = ri.build_html(spec, {"handle": "sammy93sa"})
    assert f'dir="{"rtl" if spec["lang"] == "ar" else "ltr"}"' in doc
    assert '<bdi dir="ltr">@sammy93sa</bdi>' in doc
    assert ri.SIZES[spec["size"]][0] and spec["source"] in doc


def test_html_is_escaped():
    doc = ri.build_html({"layout": "list", "title": "<script>x</script>", "points": ["a & b", "c"],
                         "source": "s"}, {})
    assert "<script>x" not in doc and "&lt;script&gt;" in doc and "a &amp; b" in doc


@pytest.mark.parametrize("bad, msg", [
    ({"title": "t", "stats": [{"value": "1"}]}, "source"),
    ({"source": "s", "stats": [{"value": "1"}]}, "title"),
    ({"title": "t", "source": "s", "stats": []}, "1-4"),
    ({"title": "t", "source": "s", "layout": "list", "points": ["one"]}, "2-6"),
    ({"title": "t", "source": "s", "layout": "compare", "compare": {"left": "a"}}, "compare"),
    ({"title": "t", "source": "s", "size": "banner", "stats": [{"value": "1"}]}, "size"),
])
def test_spec_validation(bad, msg):
    with pytest.raises(ri.SpecError, match=msg):
        ri.validate(bad)


def test_cli_html_only(tmp_path):
    spec = tmp_path / "s.json"
    spec.write_text(json.dumps({"title": "t", "source": "s", "stats": [{"value": "1%", "label": "x"}]}),
                    encoding="utf-8")
    assert ri.main([str(spec), "--out", str(tmp_path / "card"), "--html-only"]) == 0
    assert (tmp_path / "card.html").exists() and not (tmp_path / "card.png").exists()
    assert ri.main([str(tmp_path / "missing.json"), "--out", str(tmp_path / "x")]) == 1
