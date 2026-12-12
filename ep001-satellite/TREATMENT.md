# TREATMENT — آخر 24 ساعة · الحلقة 001 (Satellite Briefing)

Format: 1080×1920 vertical, 24 fps, 80.67 s. Language: Arabic (Gulf dialect), the user's own cloned-voice recording, used as is. Subtitles burned in, right-aligned (RTL), plus `subtitles_ar.srt`.
Script: `episode-001-script-v5.md` (the user's text; timings from the word-level transcript of the recording).

## 1. Three candidate structures

**A. The list.** Nine places in script order, one camera jump per item, a label each. Honest, but it is a slideshow on a globe; nothing turns.

**B. The dive and the climb.** Open in orbit over Africa, dive to the Gulf, hold there while the voice goes item by item, and climb back to orbit at the end. One zoom, one scale readout, the whole film is "the region seen from above".

**C. The pressure line.** The camera tracks one line through the region (Tehran → Baghdad → Hormuz → Sanaa → Levant) as if measuring it, ending with the grade returning to colour on the opinion.

**Chosen: B, carrying C's tracking.** The brief is "the last 24 hours, seen from Saudi Arabia and the Gulf": the home frame is the Gulf, every item is a push or track away from it, and the opinion segment is the one place where the grey grade gives way to true colour (the story turns from report to position). The ending climbs out to orbit with Saudi Arabia outlined, echoing the opening reticle.

## 2. Logline and arc

*From orbit, an analyst's camera falls into the Gulf and reads the region's last 24 hours off the ground, one finding per screen, until colour returns for the one thing that is an opinion.*

Setup (0–5.6 s): orbit over the Atlantic side, the globe turns east, a reticle locks on Saudi Arabia.
Turn (63.8–76.4 s): after six reported items in grey, the opinion arrives and the imagery returns to true colour.
Ending (76.4–80.7 s): the climb back to orbit, Saudi outlined, "نلتقي بكرة".

## 3. Benchmark

- **Learn:** open-source investigation films that annotate satellite pictures: one claim per screen, thin lines on real ground, measuring as plot. Powers-of-Ten style continuous scale change with a readout.
- **Don't take:** their layouts, typefaces, icons, music, or any specific shot.

## 4. Shot list

| # | Time | Framing / camera | Why |
|---|---|---|---|
| 1 | 0–5.6 | Orbit, whole globe at 12° tilt-free nadir, turns east, then falls to the Gulf (log-space zoom); reticle locks on Saudi Arabia | hook in 3 s; says "this is the home frame" |
| 2 | 5.6–17.4 | Push onto Iran, outline drawn on, label | the first item names the actor |
| 3 | 17.4–29.2 | Track west to Iraq (Iran outline fades to a dashed history line) | the mediation proposal moves between the two |
| 4 | 29.2–36.8 | Track south-east to the strait; a ticked line crosses it; no number | the claim is about passage, not a measurement |
| 5 | 36.8–43 | Track south-west to Yemen; outline, reading «150» rolls up and lands | the one number in the film |
| 6 | 43–49.2 | Whip north to the Levant; a lone reticle, no outline (disputed ground, DIRECTOR §13) | "meanwhile" |
| 7 | 49.2–63.8 | Push in on Beirut, reticle, no outline | the densest item, held longest |
| 8 | 63.8–76.4 | Pull back to the Gulf; **colour returns**; Gulf states outlined in white | the opinion |
| 9 | 76.4–80.7 | Climb to orbit, Saudi outlined, reticle opens into the end card | echo of the opening |

## 5. Beat sheet (seconds)

0 orbit · 1.1 title text enters (آخر 24 ساعة) · 2.6 reticle snaps on Saudi · 5.6 fly to Iran (1.7 s) · 7.2 label «إيران» draws on · 17.4 fly to Iraq · 29.2 fly to Hormuz, ticked line grows · 36.8 fly to Yemen · 38.6–42.3 reading counts to 150 and lands (hit at ≈ 40.4 s, on «مئة وخمسين») · 43 whip to Levant · 49.2 push to Beirut · 59.4 hold (one claim, no new mark) · 63.8 colour returns · 76.4 climb · 79.9 reticle opens, end card · 80.67 end.

## 6. Cue map

No pitched score (a news briefing with a voice that carries the whole film; the library's rule "no generic piano and strings" is respected by having none). Sound is the style's **telemetry** palette: pings, ticks, noise scans and servo whines, over a low orbit hum, all on the same timeline as the picture (`timeline.js`).

| Time | Event |
|---|---|
| 2.6, 5.6, 17.4, 29.2, 36.8, 43, 49.2, 76.4 | lock-on ping (FM) at every scene start; pitch steps up with the item number |
| 3.6, 5.6… | servo whine + soft noise scan under each camera flight |
| 38.6–42.3 | dry ticks that divide (accelerating) under the counter; pitched low hit when «150» lands at ≈ 42.3 |
| 63.8 | grade swell: bowed-glass-like sine cluster (the one wet timbre) rising 2 s into the opinion |
| 79.9 | short ping + tail, then 0.6 s of hiss only |

## 7. Sound design table

| Section | Bed | Foley | Music state |
|---|---|---|---|
| Orbit / opening | orbit hum, faint hiss | scan noise falling as the globe turns | none |
| Items 2–7 | hum + radio hiss | pings, whines on flights, ratchet on the Hormuz line | none |
| Yemen reading | hum | ticks → low hit | none |
| Opinion | hum thins | glass swell | none |
| End | hiss only | one ping | none |

Voice: the user's recording, left untouched (no TTS in this film). Mix: voice ≈ 10 dB over the bed, designed hits the loudest non-voice moments, mastered to about −14 LUFS with a true-peak limiter.

## 8. Subtitle and title design

- **Transcript strip**, bottom right (the style's bottom-left, mirrored for Arabic): a 2 px white rule on the right, a dark plate fading left, right-aligned, one line per cue, Cairo 600 at 52 px, measured with the real font so it never wraps.
- **Reading** (the single finding in amber `#FFBE55`) in Barlow Condensed Light, 150 px, left third; labels in Cairo with a leader line to the ground; instruments (altitude, scale bar, UTC clock, imagery credit) in IBM Plex Mono 24 px in the corners.
- Nothing below 20 px.

## 9. Real material and rules

- Ground: NASA Blue Marble (public domain), 4096×2048; subject outlines from Natural Earth 1:50m (public domain). **No border network** is drawn (DIRECTOR §13): only the outline of the country the voice is naming. Israel, Palestine, Lebanon and Syria get no outline: a reticle on a point instead. China is never in frame (the opening orbit turns from the Atlantic side and stops at the Gulf).
- No fact beyond the script is added: the Hormuz line carries no width, because the sources disagree (33, 39 and 54 km). `FACTS.md` lists every claim and what is unverified.
