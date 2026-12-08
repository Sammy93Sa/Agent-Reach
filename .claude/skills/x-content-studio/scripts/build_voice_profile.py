#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a writing-voice profile (Markdown) from a user's own tweets.

Input, any of:
  * `agent-reach twitter tweets <user> --limit N` JSON output ({"ok":..,"items":[..]})
  * a plain JSON list of tweet objects
  * the official X archive file `data/tweets.js` (window.YTD.tweets.part0 = [...])

Usage:
  python3 build_voice_profile.py tweets.json [--handle sammy93sa] [--out voice-profile.md]

Standard library only, so it runs anywhere the agent runs.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

RIYADH = timezone(timedelta(hours=3))

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
LATIN_RE = re.compile(r"[A-Za-z]")
HASHTAG_RE = re.compile(r"#([\w\u0621-\u064A\u0660-\u0669]+)")
MENTION_RE = re.compile(r"@(\w+)")
URL_RE = re.compile(r"https?://\S+")
EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF\U00002B00-\U00002BFF]"
)
WORD_RE = re.compile(r"[A-Za-z\u0621-\u064A\u0671-\u06D3_]+")

# Common words that say nothing about voice (Arabic + English).
STOPWORDS = set(
    """
    في من على الى إلى عن مع هذا هذه ذلك التي الذي ان أن إن او أو ما لا لم لن قد كل كان كانت
    هو هي هم ثم بعد قبل حتى عند بين اللي و ف ب ل يا الله شي اذا إذا
    the a an and or of to in on for is are was were be it this that with as at by from
    i you we they he she my our your not but so if just have has do does
    https t co rt amp
    """.split()
)

# Saudi / Gulf dialect markers vs. Modern Standard Arabic markers.
DIALECT_MARKERS = ["وش", "ليش", "كذا", "مره", "مرة", "زين", "يبي", "ابي", "أبي", "بس", "اللي", "عشان", "حيل", "هالـ", "ذي", "يعني", "واجد", "يمديك"]
MSA_MARKERS = ["الذي", "التي", "سوف", "لقد", "إنّ", "حيث", "كما", "لذلك", "إذ", "ينبغي"]

ENGAGEMENT_KEYS = {
    "likes": ("likes", "like_count", "favorite_count", "favorites", "likeCount"),
    "retweets": ("retweets", "retweet_count", "retweetCount", "reposts"),
    "replies": ("replies", "reply_count", "replyCount"),
    "views": ("views", "view_count", "impressions", "viewCount"),
}


def _num(v) -> int:
    if v is None:
        return 0
    if isinstance(v, (int, float)):
        return int(v)
    s = str(v).strip().replace(",", "").upper()
    mult = 1
    if s.endswith("K"):
        mult, s = 1_000, s[:-1]
    elif s.endswith("M"):
        mult, s = 1_000_000, s[:-1]
    try:
        return int(float(s) * mult)
    except ValueError:
        return 0


def _parse_time(v):
    if not v:
        return None
    s = str(v)
    for fmt in ("%a %b %d %H:%M:%S %z %Y",):  # X archive format
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def load_tweets(path: Path) -> list[dict]:
    """Return normalized tweets: {text, created, likes, retweets, replies, views, url, is_reply, is_rt}."""
    raw = path.read_text(encoding="utf-8")
    raw = re.sub(r"^\s*window\.YTD\.[\w.]+\s*=\s*", "", raw)  # X archive prefix
    data = json.loads(raw)
    if isinstance(data, dict):
        data = data.get("items") or data.get("data") or []
    out = []
    for row in data if isinstance(data, list) else []:
        if not isinstance(row, dict):
            continue
        r = row.get("tweet") if isinstance(row.get("tweet"), dict) else row  # archive nests in "tweet"
        src = r.get("raw") if isinstance(r.get("raw"), dict) else {}
        merged = {**src, **{k: v for k, v in r.items() if v not in (None, "")}}
        text = merged.get("text") or merged.get("full_text") or merged.get("content") or ""
        if not text:
            continue
        eng = {
            name: max((_num(merged.get(k)) for k in keys), default=0)
            for name, keys in ENGAGEMENT_KEYS.items()
        }
        out.append(
            {
                "text": str(text).strip(),
                "created": _parse_time(merged.get("published_at") or merged.get("created_at")),
                "url": merged.get("url") or "",
                "is_rt": str(text).startswith("RT @"),
                "is_reply": bool(merged.get("in_reply_to_status_id") or merged.get("in_reply_to_screen_name"))
                or str(text).startswith("@"),
                **eng,
            }
        )
    return out


def language_of(text: str) -> str:
    clean = URL_RE.sub("", MENTION_RE.sub("", text))
    ar, en = len(ARABIC_RE.findall(clean)), len(LATIN_RE.findall(clean))
    if ar == 0 and en == 0:
        return "other"
    if ar >= 2 * en:
        return "ar"
    if en >= 2 * ar:
        return "en"
    return "mixed"


def hook_type(text: str) -> str:
    first = URL_RE.sub("", text).strip().split("\n")[0]
    if re.match(r"^\s*[\d٠-٩]", first) or re.search(r"[\d٠-٩]+\s*(%|٪|مليار|مليون|billion|million)", first):
        return "رقم/إحصائية"
    if "?" in first or "؟" in first:
        return "سؤال"
    if re.search(r"(عاجل|breaking|🚨|⚡)", first, re.I):
        return "عاجل/خبر"
    if re.search(r"(🧵|thread|ثريد|\d+/\d+)", text, re.I):
        return "ثريد"
    if re.search(r"(رأيي|أعتقد|اعتقد|في رأيي|I think|my take)", first, re.I):
        return "رأي"
    return "تقرير مباشر"


def score(t: dict) -> int:
    return t["likes"] + 2 * t["retweets"] + 2 * t["replies"]


def build_profile(tweets: list[dict], handle: str) -> str:
    own = [t for t in tweets if not t["is_rt"]]
    if not own:
        return f"# Voice profile — @{handle}\n\nNo original tweets found in the input.\n"
    originals = [t for t in own if not t["is_reply"]] or own

    lengths = [len(t["text"]) for t in originals]
    langs = Counter(language_of(t["text"]) for t in originals)
    hooks = Counter(hook_type(t["text"]) for t in originals)
    hashtags = Counter(h.lower() for t in originals for h in HASHTAG_RE.findall(t["text"]))
    mentions = Counter(m.lower() for t in originals for m in MENTION_RE.findall(t["text"]))
    emojis = Counter(e for t in originals for e in EMOJI_RE.findall(t["text"]))
    words = Counter(
        w for t in originals for w in WORD_RE.findall(URL_RE.sub("", t["text"]).lower())
        if w not in STOPWORDS and len(w) > 2 and not w.isdigit()
    )
    all_text = " ".join(t["text"] for t in originals)
    dialect = sum(all_text.count(m) for m in DIALECT_MARKERS)
    msa = sum(all_text.count(m) for m in MSA_MARKERS)
    with_link = sum(1 for t in originals if URL_RE.search(t["text"]))
    with_emoji = sum(1 for t in originals if EMOJI_RE.search(t["text"]))
    multiline = sum(1 for t in originals if "\n" in t["text"].strip())

    hours = Counter(t["created"].astimezone(RIYADH).hour for t in originals if t["created"])
    hour_eng: dict[int, list[int]] = {}
    for t in originals:
        if t["created"]:
            hour_eng.setdefault(t["created"].astimezone(RIYADH).hour, []).append(score(t))
    has_eng = any(score(t) for t in originals)

    hook_eng = {}
    for t in originals:
        hook_eng.setdefault(hook_type(t["text"]), []).append(score(t))

    n = len(originals)
    pct = lambda k: f"{100 * k / n:.0f}%"  # noqa: E731
    L = []
    L.append(f"# Voice profile — @{handle}")
    L.append("")
    L.append(f"_Auto-generated from {n} original tweets ({len(own) - n} replies excluded). "
             f"Regenerate with `build_voice_profile.py`; edit the 'Manual notes' section freely._")
    L.append("")
    L.append("## Summary for the writer")
    lang_line = ", ".join(f"{k}: {pct(v)}" for k, v in langs.most_common())
    reg = "Saudi/Gulf dialect leaning" if dialect > msa * 1.5 else "Formal Standard Arabic leaning" if msa > dialect * 1.5 else "mix of dialect and Standard Arabic"
    L.append(f"- Languages: {lang_line}")
    L.append(f"- Register: {reg} (dialect markers {dialect}, Standard Arabic markers {msa})")
    L.append(f"- Length: median {int(statistics.median(lengths))} characters, 75th percentile "
             f"{int(sorted(lengths)[int(0.75 * (n - 1))])}; multi-line {pct(multiline)}")
    L.append(f"- Emoji in {pct(with_emoji)} of tweets; link in {pct(with_link)}")
    L.append(f"- Hashtags per tweet: {sum(hashtags.values()) / n:.2f}")
    L.append("")
    L.append("## Hooks (opening patterns)")
    L.append("| Pattern | Share | Avg engagement |")
    L.append("|---|---|---|")
    for h, c in hooks.most_common():
        avg = statistics.mean(hook_eng[h]) if has_eng else 0
        L.append(f"| {h} | {pct(c)} | {avg:.0f} |")
    L.append("")
    L.append("## Recurring vocabulary")
    L.append("- Words: " + "، ".join(w for w, _ in words.most_common(25)))
    if hashtags:
        L.append("- Hashtags: " + " ".join(f"#{h}" for h, _ in hashtags.most_common(12)))
    if mentions:
        L.append("- Frequently mentioned: " + " ".join(f"@{m}" for m, _ in mentions.most_common(10)))
    if emojis:
        L.append("- Emoji: " + " ".join(e for e, _ in emojis.most_common(10)))
    L.append("")
    L.append("## Posting times (Riyadh time)")
    if hours:
        L.append("- Most active hours: " + ", ".join(f"{h:02d}:00 ({c})" for h, c in hours.most_common(5)))
        if has_eng:
            best = sorted(hour_eng.items(), key=lambda kv: -statistics.mean(kv[1]))[:4]
            L.append("- Highest-engagement hours: " + ", ".join(f"{h:02d}:00" for h, _ in best))
    else:
        L.append("- No timestamps in the input.")
    L.append("")
    L.append("## Reference tweets (copy the voice, not the content)")
    top = sorted(originals, key=score, reverse=True)[:10] if has_eng else originals[:10]
    for i, t in enumerate(top, 1):
        meta = f" — ❤ {t['likes']} 🔁 {t['retweets']} 💬 {t['replies']}" if has_eng else ""
        body = t["text"].replace("\n", "\n> ")
        L.append(f"{i}.{meta}\n> {body}\n")
    L.append("## Manual notes")
    L.append("- (Add what the numbers miss: positions you hold, phrases to avoid, people not to quote.)")
    L.append("")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path)
    ap.add_argument("--handle", default="sammy93sa")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    tweets = load_tweets(a.input)
    md = build_profile(tweets, a.handle)
    if a.out:
        a.out.write_text(md, encoding="utf-8")
        print(f"wrote {a.out} from {len(tweets)} tweets")
    else:
        sys.stdout.write(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
