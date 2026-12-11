# Episode 001 video (Remotion)

Rotating-globe news short, 1080x1920, 30 fps. Scene text and timings live in `src/scenes.ts`
(timings come from the voiceover transcript). Put the voiceover at `public/voice.mp3` and render with audio:

    npm install
    npx remotion render src/index.ts Episode001 out.mp4 --props='{"audio":true}'

The config points at the container's headless Chromium; change `remotion.config.ts` elsewhere.
Fonts: Cairo (SIL OFL), bundled in `public/fonts`. Map data: `world-atlas` (Natural Earth, public domain).
Remotion needs a company license for larger for-profit teams: check remotion.pro/license.
