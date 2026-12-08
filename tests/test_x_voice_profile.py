# -*- coding: utf-8 -*-
"""Tests for the x-content-studio voice-profile builder (stdlib script under .claude/skills)."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".claude/skills/x-content-studio/scripts/build_voice_profile.py"
FIXTURE = Path(__file__).parent / "fixtures/sample_x_tweets.json"

spec = importlib.util.spec_from_file_location("build_voice_profile", SCRIPT)
bvp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bvp)


def test_loads_agent_reach_envelope_and_engagement():
    tweets = bvp.load_tweets(FIXTURE)
    assert len(tweets) == 5
    assert tweets[0]["likes"] == 1200  # "1.2K" from raw
    assert tweets[3]["is_rt"] and tweets[4]["is_reply"]


def test_loads_x_archive_format(tmp_path):
    archive = [{"tweet": {"full_text": "مرحبا بالجميع", "created_at": "Wed Oct 10 20:19:24 +0000 2026",
                          "favorite_count": "7", "retweet_count": "1"}}]
    p = tmp_path / "tweets.js"
    p.write_text("window.YTD.tweets.part0 = " + json.dumps(archive, ensure_ascii=False), encoding="utf-8")
    t = bvp.load_tweets(p)
    assert t[0]["likes"] == 7 and t[0]["created"].year == 2026


def test_language_and_hooks():
    assert bvp.language_of("الذكاء الاصطناعي") == "ar"
    assert bvp.language_of("AI is here") == "en"
    assert bvp.hook_type("هل الذكاء الاصطناعي بياخذ وظيفتك؟") == "سؤال"
    assert bvp.hook_type("٣٫٢٪ نمو الاقتصاد") == "رقم/إحصائية"


def test_profile_excludes_rts_and_replies_and_ranks_by_engagement():
    md = bvp.build_profile(bvp.load_tweets(FIXTURE), "sammy93sa")
    assert "from 3 original tweets" in md
    assert "retweeted text" not in md
    refs = md.split("## Reference tweets")[1]
    assert refs.index("٣٫٢٪") < refs.index("هل الذكاء")
    assert "21:00" in md  # 18:10Z -> 21:10 Riyadh, top engagement hour


def test_cli_writes_file(tmp_path):
    out = tmp_path / "voice.md"
    assert bvp.main([str(FIXTURE), "--out", str(out)]) == 0
    assert out.read_text(encoding="utf-8").startswith("# Voice profile — @sammy93sa")
