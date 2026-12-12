import type { Voiceover } from "videowright";

const voiceover: Voiceover = {
	audio_file: "./audio.mp3",
	provider: "elevenlabs",
	model: "eleven_v4",
	voice: "Sammy (cloned)",
	timing: {
		perSegment: {
			"news-globe": [5.6, 17.4, 29.2, 36.8, 43, 49.2, 63.8, 76.4, 80.67],
		},
	},
	notes: "Timings derived from a word-level transcript (Cardboard); not re-run through Scribe.",
};

export default voiceover;
