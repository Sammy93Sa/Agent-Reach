#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render a branded infographic card (HTML + PNG) for an X post.

The text is laid out by the browser, not drawn by an image model, so Arabic
letters, numbers and sources come out exactly as written.

Spec (JSON file):
  {
    "layout": "stats" | "list" | "compare",
    "lang": "ar" | "en",                 # ar = right-to-left
    "size": "landscape" | "square" | "portrait",   # 1600x900, 1080x1080, 1080x1350
    "kicker": "اقتصاد",                   # small label above the title (optional)
    "title": "الاقتصاد السعودي في الربع الثالث",
    "subtitle": "...",                    # optional
    "stats":   [{"value": "3.2%", "label": "نمو الناتج المحلي"}],          # layout=stats (1-4)
    "points":  ["...", "..."],                                            # layout=list (2-6)
    "compare": {"left": "السعودية", "right": "الإمارات",                  # layout=compare
                "rows": [{"label": "النمو", "left": "3.2%", "right": "4.0%"}]},
    "source": "الهيئة العامة للإحصاء، نوفمبر 2026",   # required: every number needs a source
    "date": "2026-12-09"                  # optional
  }

Brand (colours, fonts, handle) comes from references/brand.json.

Usage:
  python3 render_infographic.py spec.json --out content/images/2026-12-09-gdp
  -> writes gdp.html and gdp.png (PNG needs Chrome, Chromium or Edge; set CHROME_PATH if not found)

Standard library only.
"""

from __future__ import annotations

import argparse
import glob
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_HERE = Path(__file__).resolve().parent
DEFAULT_BRAND = _HERE.parent / "references" / "brand.json"
SIZES = {"landscape": (1600, 900), "square": (1080, 1080), "portrait": (1080, 1350)}
LAYOUTS = ("stats", "list", "compare")


class SpecError(ValueError):
    pass


def validate(spec: dict) -> dict:
    s = dict(spec)
    s.setdefault("layout", "stats")
    s.setdefault("lang", "ar")
    s.setdefault("size", "landscape")
    if s["layout"] not in LAYOUTS:
        raise SpecError(f"layout must be one of {LAYOUTS}")
    if s["size"] not in SIZES:
        raise SpecError(f"size must be one of {tuple(SIZES)}")
    if s["lang"] not in ("ar", "en"):
        raise SpecError("lang must be 'ar' or 'en'")
    if not str(s.get("title", "")).strip():
        raise SpecError("title is required")
    if not str(s.get("source", "")).strip():
        raise SpecError("source is required (guardrails: every number and claim needs a source)")
    if s["layout"] == "stats":
        stats = s.get("stats") or []
        if not 1 <= len(stats) <= 4 or not all(isinstance(x, dict) and x.get("value") for x in stats):
            raise SpecError("stats layout needs 1-4 items of {value, label}")
    elif s["layout"] == "list":
        pts = s.get("points") or []
        if not 2 <= len(pts) <= 6:
            raise SpecError("list layout needs 2-6 points")
    else:
        c = s.get("compare") or {}
        if not (c.get("left") and c.get("right") and c.get("rows")):
            raise SpecError("compare layout needs compare.left, compare.right and compare.rows")
    return s


def _font_stack(names: list[str]) -> str:
    return ", ".join(f'"{n}"' for n in names) + ", sans-serif"


def _e(v) -> str:
    return html.escape(str(v if v is not None else ""))


def _body(s: dict) -> str:
    if s["layout"] == "stats":
        cards = "".join(
            f'<div class="stat"><div class="value" dir="ltr">{_e(x["value"])}</div>'
            f'<div class="label">{_e(x.get("label", ""))}</div></div>'
            for x in s["stats"]
        )
        return f'<div class="stats n{len(s["stats"])}">{cards}</div>'
    if s["layout"] == "list":
        items = "".join(
            f'<li><span class="num">{i}</span><span class="txt">{_e(p)}</span></li>'
            for i, p in enumerate(s["points"], 1)
        )
        return f'<ol class="points">{items}</ol>'
    c = s["compare"]
    rows = "".join(
        f'<tr><td class="side" dir="ltr">{_e(r.get("left"))}</td><th>{_e(r.get("label"))}</th>'
        f'<td class="side" dir="ltr">{_e(r.get("right"))}</td></tr>'
        for r in c["rows"]
    )
    return (f'<table class="compare"><thead><tr><td class="head a">{_e(c["left"])}</td><th></th>'
            f'<td class="head b">{_e(c["right"])}</td></tr></thead><tbody>{rows}</tbody></table>')


def build_html(spec: dict, brand: dict) -> str:
    s = validate(spec)
    w, h = SIZES[s["size"]]
    c = {**{"background": "#0B1F1A", "surface": "#12302A", "text": "#F4F1E8", "muted": "#A9B8B1",
            "accent": "#C9A227", "accent_2": "#3FB68B"}, **(brand.get("colors") or {})}
    fonts = brand.get("fonts") or {}
    rtl = s["lang"] == "ar"
    primary = _font_stack((fonts.get("arabic") if rtl else fonts.get("latin")) or ["Arial"])
    scale = min(w, h) / 900  # type scales with the shorter side
    handle = str(brand.get("handle", "")).lstrip("@")
    src_label = "المصدر" if rtl else "Source"
    logo = brand.get("logo")
    logo_html = f'<img class="logo" src="{_e(logo)}" alt="">' if logo else ""
    meta = " · ".join(_e(x) for x in (s.get("date"), brand.get("footer_note")) if x)

    css = f"""
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{w}px;height:{h}px;overflow:hidden}}
body{{background:{c['background']};color:{c['text']};font-family:{primary};
  -webkit-font-smoothing:antialiased}}
.card{{position:relative;width:100%;height:100%;padding:{64*scale:.0f}px {72*scale:.0f}px;
  display:flex;flex-direction:column;gap:{28*scale:.0f}px;
  background:radial-gradient(circle at {'85%' if rtl else '15%'} 0%, {c['surface']} 0%, {c['background']} 60%)}}
.bar{{position:absolute;top:0;{'right' if rtl else 'left'}:0;width:{14*scale:.0f}px;height:100%;background:{c['accent']}}}
.kicker{{color:{c['accent']};font-size:{26*scale:.0f}px;font-weight:700;letter-spacing:.02em}}
h1{{font-size:{62*scale:.0f}px;line-height:1.25;font-weight:800}}
.subtitle{{color:{c['muted']};font-size:{30*scale:.0f}px;line-height:1.5}}
main{{flex:1;display:flex;align-items:center}}
.stats{{display:grid;gap:{24*scale:.0f}px;width:100%}}
.stats.n1{{grid-template-columns:1fr}} .stats.n2{{grid-template-columns:1fr 1fr}}
.stats.n3{{grid-template-columns:repeat(3,1fr)}} .stats.n4{{grid-template-columns:1fr 1fr}}
.stat{{background:{c['surface']};border-radius:{20*scale:.0f}px;padding:{28*scale:.0f}px;
  border-top:{6*scale:.0f}px solid {c['accent_2']}}}
.value{{font-size:{84*scale:.0f}px;font-weight:800;color:{c['accent']};line-height:1.1;
  text-align:{'right' if rtl else 'left'}}}
.stats.n1 .value{{font-size:{140*scale:.0f}px}}
.label{{margin-top:{10*scale:.0f}px;font-size:{28*scale:.0f}px;color:{c['text']};line-height:1.4}}
.points{{list-style:none;display:flex;flex-direction:column;gap:{18*scale:.0f}px;width:100%}}
.points li{{display:flex;gap:{20*scale:.0f}px;align-items:flex-start;font-size:{32*scale:.0f}px;line-height:1.45}}
.num{{flex:none;width:{52*scale:.0f}px;height:{52*scale:.0f}px;border-radius:50%;background:{c['accent']};
  color:{c['background']};font-weight:800;display:flex;align-items:center;justify-content:center;
  font-size:{28*scale:.0f}px}}
.compare{{width:100%;border-collapse:separate;border-spacing:0 {12*scale:.0f}px;font-size:{32*scale:.0f}px}}
.compare th{{color:{c['muted']};font-weight:600;padding:0 {20*scale:.0f}px;width:40%}}
.compare td.side{{background:{c['surface']};text-align:center;padding:{16*scale:.0f}px;font-weight:800;
  color:{c['accent']};border-radius:{14*scale:.0f}px}}
.compare td.head{{text-align:center;font-weight:800;font-size:{36*scale:.0f}px;padding-bottom:{6*scale:.0f}px}}
.compare td.head.a{{color:{c['accent']}}} .compare td.head.b{{color:{c['accent_2']}}}
footer{{display:flex;justify-content:space-between;align-items:flex-end;gap:{24*scale:.0f}px;
  color:{c['muted']};font-size:{22*scale:.0f}px;line-height:1.4;
  border-top:1px solid {c['surface']};padding-top:{18*scale:.0f}px}}
.handle{{color:{c['text']};font-weight:700;font-size:{26*scale:.0f}px;white-space:nowrap}}
.logo{{height:{48*scale:.0f}px}}
"""
    kicker = f'<div class="kicker">{_e(s["kicker"])}</div>' if s.get("kicker") else ""
    subtitle = f'<p class="subtitle">{_e(s["subtitle"])}</p>' if s.get("subtitle") else ""
    return f"""<!DOCTYPE html>
<html lang="{s['lang']}" dir="{'rtl' if rtl else 'ltr'}">
<head><meta charset="utf-8"><title>{_e(s['title'])}</title><style>{css}</style></head>
<body><div class="card"><div class="bar"></div>
<header>{kicker}<h1>{_e(s['title'])}</h1>{subtitle}</header>
<main>{_body(s)}</main>
<footer><div><div>{src_label}: {_e(s['source'])}</div>{f'<div>{meta}</div>' if meta else ''}</div>
<div class="handle">{logo_html}{f'<bdi dir="ltr">@{_e(handle)}</bdi>' if handle else ''}</div></footer>
</div></body></html>
"""


def find_browser() -> str | None:
    env = os.environ.get("CHROME_PATH")
    if env and Path(env).exists():
        return env
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"):
        p = shutil.which(name)
        if p:
            return p
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        *sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"), reverse=True),
    ]
    return next((p for p in candidates if Path(p).exists()), None)


def screenshot(html_path: Path, png_path: Path, size: tuple[int, int], browser: str, scale: int = 1) -> None:
    w, h = size
    with tempfile.TemporaryDirectory() as profile:
        cmd = [browser, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
               "--no-first-run", "--no-default-browser-check", f"--user-data-dir={profile}",
               f"--force-device-scale-factor={scale}", f"--window-size={w},{h}",
               "--virtual-time-budget=3000", f"--screenshot={png_path.resolve()}", html_path.resolve().as_uri()]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if r.returncode != 0 or not png_path.exists():
        raise RuntimeError(f"browser screenshot failed ({r.returncode}): {r.stderr.strip()[-400:]}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", help="infographic spec JSON file")
    ap.add_argument("--out", required=True, help="output path without extension; writes .html and .png")
    ap.add_argument("--brand", default=str(DEFAULT_BRAND), help="brand JSON (default: references/brand.json)")
    ap.add_argument("--scale", type=int, default=1, choices=(1, 2), help="PNG pixel density (2 = sharper, 4x file)")
    ap.add_argument("--html-only", action="store_true", help="skip the PNG")
    a = ap.parse_args(argv)

    try:
        spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
        brand = json.loads(Path(a.brand).read_text(encoding="utf-8")) if Path(a.brand).exists() else {}
        doc = build_html(spec, brand)
    except (SpecError, json.JSONDecodeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    html_path, png_path = out.with_suffix(".html"), out.with_suffix(".png")
    html_path.write_text(doc, encoding="utf-8")
    print(f"wrote {html_path}")
    if a.html_only:
        return 0
    browser = find_browser()
    if not browser:
        print("no Chrome/Chromium/Edge found: open the HTML and screenshot it, or set CHROME_PATH", file=sys.stderr)
        return 2
    try:
        screenshot(html_path, png_path, SIZES[validate(spec)["size"]], browser, a.scale)
    except (RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {png_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
