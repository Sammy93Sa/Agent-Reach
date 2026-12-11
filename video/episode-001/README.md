# Episode 001 video (Remotion)

Rotating-globe news short, 1080x1920, 30 fps. Scene text and timings live in `src/scenes.ts`
(timings come from the voiceover transcript). Put the voiceover at `public/voice.mp3` and render with audio:

    npm install
    npx remotion render src/index.ts Episode001 out.mp4 --props='{"audio":true}'

The config points at the container's headless Chromium; change `remotion.config.ts` elsewhere.
Fonts: Cairo (SIL OFL), bundled in `public/fonts`. Map data: `world-atlas` (Natural Earth, public domain).
Remotion needs a company license for larger for-profit teams: check remotion.pro/license.

> ⚠️ The Episode 001 scenes are a draft, not a verified final. Before publishing, confirm each item
> and its time against the original source (see `episode-001-script-v5.md`): the Lebanon line
> "the army detains dozens" has no source yet, the Yemen fuel grant (150 million dollars) was read from
> a headline only, and the Lebanon events are dated 9-10 Dec. Remove or fix those lines in `src/scenes.ts`,
> then regenerate the voiceover and re-render so captions match the audio.
