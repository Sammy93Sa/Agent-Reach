import type { AudioTrack } from "videowright";

// VO-only track: the user's ElevenLabs take (cloned voice), placed at 0s.
// Scene start times come from the word-level transcript of this recording.
const track: AudioTrack = {
	audio_file: "./audio/tracks/v1/track.mp3",
	length_s: 80.67,
	timing: {
		perSegment: {
			"news-globe": [5.6, 17.4, 29.2, 36.8, 43, 49.2, 63.8, 76.4, 80.67],
		},
	},
	notes: "Manual voiceover (user-provided MP3). Beats = start of each scene; last value = end of the voiceover.",
};

export default track;
