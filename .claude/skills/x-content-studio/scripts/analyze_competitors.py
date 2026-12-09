#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Find what works for other X accounts in the same niche.

Reads one tweets file per tracked account and writes a Markdown report:
which posts beat that account's own normal level (an "outlier" ratio, so a
small account's hit counts as much as a big account's), and which hooks,
lengths, formats and posting hours those winners share.

Input: one file per account, named `<handle>.json`, in any format that
`build_voice_profile.py` reads (agent-reach envelope, JSON list, X archive).
Pass files or folders:

  python3 analyze_competitors.py content/competitors/raw/2026-12-09/ \
      --out content/competitors/2026-12-09.md --top 15

The report is data to learn from. Drafts adapt the *pattern* in the account's
own voice and never copy a competitor's text (see references/guardrails.md).

Standard library only.
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import statistics
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("build_voice_profile", _HERE / "build_voice_profile.py")
bvp = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(bvp)

RIYADH = bvp.RIYADH
LENGTH_BUCKETS = ((0, 80, "قصيرة (<80)"), (80, 180, "متوسطة (80–180)"), (180, 10**9, "طويلة (>180)"))


def length_bucket(text: str) -> str:
    n = len(bvp.URL_RE.sub("", text).strip())
    for lo, hi, name in LENGTH_BUCKETS:
        if lo <= n < hi:
            return name
    return LENGTH_BUCKETS[-1][2]


def format_of(text: str) -> str:
    if re.search(r"(🧵|thread|ثريد|^\s*1\s*/)", text, re.I | re.M):
        return "ثريد"
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if sum(1 for ln in lines if re.match(r"^\s*([\d٠-٩]+[.)\-/]|[-•▪️✅🔹])", ln)) >= 3:
        return "قائمة"
    if bvp.URL_RE.search(text):
        return "مع رابط"
    return "نص فقط"


def collect_files(paths: list[str]) -> list[Path]:
    out: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            out.extend(sorted(f for f in p.iterdir() if f.suffix in (".json", ".js") and f.is_file()))
        elif p.is_file():
            out.append(p)
        else:
            print(f"warning: not found: {p}", file=sys.stderr)
    return out


def load_accounts(files: list[Path], include_replies: bool = False) -> dict[str, list[dict]]:
    """Return {handle: [tweet, ...]} with each tweet carrying score and outlier ratio."""
    accounts: dict[str, list[dict]] = {}
    for f in files:
        handle = f.stem.lstrip("@")
        try:
            tweets = bvp.load_tweets(f)
        except (ValueError, UnicodeDecodeError) as exc:
            print(f"warning: skipped {f.name}: {exc}", file=sys.stderr)
            continue
        own = [t for t in tweets if not t["is_rt"] and (include_replies or not t["is_reply"])]
        if not own:
            continue
        for t in own:
            t["handle"] = handle
            t["score"] = bvp.score(t)
        median = statistics.median(t["score"] for t in own)
        base = max(median, 1)
        for t in own:
            t["ratio"] = t["score"] / base
        accounts.setdefault(handle, []).extend(own)
    return accounts


def _share(counter: Counter, total: int) -> str:
    if not total:
        return "—"
    return "، ".join(f"{k} {round(100 * v / total)}%" for k, v in counter.most_common(4))


def _first_line(text: str, limit: int = 110) -> str:
    line = bvp.URL_RE.sub("", text).strip().split("\n")[0].strip().replace("|", "¦")
    return line if len(line) <= limit else line[: limit - 1] + "…"


def build_report(accounts: dict[str, list[dict]], top: int = 15, min_ratio: float = 2.0,
                 date: str | None = None) -> str:
    date = date or datetime.now(RIYADH).strftime("%Y-%m-%d")
    L: list[str] = [f"# رصد المنافسين — {date}", ""]
    if not accounts:
        L += ["لا توجد تغريدات أصلية في الملفات المعطاة.", ""]
        return "\n".join(L)

    all_tweets = [t for ts in accounts.values() for t in ts]
    ranked = sorted(all_tweets, key=lambda t: (t["ratio"], t["score"]), reverse=True)
    winners = [t for t in ranked if t["ratio"] >= min_ratio][:top] or ranked[: max(1, min(top, len(ranked) // 5))]

    L += [
        f"{len(accounts)} حسابات، {len(all_tweets)} تغريدة أصلية. "
        f"\"المضاعف\" = تفاعل التغريدة ÷ وسيط تفاعل حسابها (التفاعل = إعجاب + 2×إعادة نشر + 2×رد).",
        f"التغريدات الرابحة: مضاعف ≥ {min_ratio:g} (أو أعلى 20% إن لم يتجاوزه أحد).",
        "",
        "## الحسابات",
        "",
        "| الحساب | تغريدات | وسيط التفاعل | أعلى تفاعل | لغة غالبة | خطاف غالب |",
        "|---|---|---|---|---|---|",
    ]
    for handle, ts in sorted(accounts.items(), key=lambda kv: -statistics.median(t["score"] for t in kv[1])):
        langs = Counter(bvp.language_of(t["text"]) for t in ts).most_common(1)[0][0]
        hook = Counter(bvp.hook_type(t["text"]) for t in ts).most_common(1)[0][0]
        L.append(f"| @{handle} | {len(ts)} | {statistics.median(t['score'] for t in ts):g} | "
                 f"{max(t['score'] for t in ts)} | {langs} | {hook} |")

    L += ["", f"## أعلى {len(winners)} تغريدة (حسب المضاعف)", "",
          "| # | الحساب | المضاعف | التفاعل | الخطاف | الصيغة | السطر الأول | الرابط |",
          "|---|---|---|---|---|---|---|---|"]
    for i, t in enumerate(winners, 1):
        L.append(f"| {i} | @{t['handle']} | ×{t['ratio']:.1f} | {t['score']} | {bvp.hook_type(t['text'])} | "
                 f"{format_of(t['text'])} | {_first_line(t['text'])} | {t['url'] or '—'} |")

    def dist(fn, items):
        return Counter(fn(t) for t in items)

    n_w, n_a = len(winners), len(all_tweets)
    L += ["", "## ما الذي يميّز الرابحة؟", "",
          "| البعد | الرابحة | كل التغريدات |", "|---|---|---|"]
    for name, fn in (
        ("الخطاف", lambda t: bvp.hook_type(t["text"])),
        ("الصيغة", lambda t: format_of(t["text"])),
        ("الطول", lambda t: length_bucket(t["text"])),
        ("اللغة", lambda t: bvp.language_of(t["text"])),
    ):
        L.append(f"| {name} | {_share(dist(fn, winners), n_w)} | {_share(dist(fn, all_tweets), n_a)} |")

    hours_w = Counter(t["created"].astimezone(RIYADH).hour for t in winners if t["created"])
    if hours_w:
        L.append("| ساعة النشر (الرياض) | " + "، ".join(f"{h:02d}:00 ×{c}" for h, c in hours_w.most_common(4))
                 + " | — |")
    tags = Counter(h.lower() for t in winners for h in bvp.HASHTAG_RE.findall(t["text"]))
    if tags:
        L.append("| هاشتاقات | " + "، ".join(f"#{h}" for h, _ in tags.most_common(5)) + " | — |")

    L += ["", "## أفكار للتكييف (يملؤها الوكيل)", "",
          "لكل نمط رابح: الفكرة بصوت @sammy93sa + مصدر أولي يدعمها. لا نسخ لنص أي حساب.", "",
          "| # | النمط المأخوذ من | الفكرة بصوتنا | المحور | الصيغة | المصدر الأولي | الحالة |",
          "|---|---|---|---|---|---|---|", "| 1 | | | | | | draft |", ""]
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="<handle>.json files or folders of them")
    ap.add_argument("--out", help="write the Markdown report here (default: stdout)")
    ap.add_argument("--top", type=int, default=15, help="how many winning tweets to list (default 15)")
    ap.add_argument("--min-ratio", type=float, default=2.0, help="outlier threshold vs account median (default 2)")
    ap.add_argument("--include-replies", action="store_true", help="count replies as well as original posts")
    a = ap.parse_args(argv)

    files = collect_files(a.inputs)
    if not files:
        print("error: no input files", file=sys.stderr)
        return 1
    md = build_report(load_accounts(files, a.include_replies), top=a.top, min_ratio=a.min_ratio)
    if a.out:
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")
        print(f"wrote {out}")
    else:
        sys.stdout.write(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
