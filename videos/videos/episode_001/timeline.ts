import "../../styles/motion-engineering/tokens.css";
import type { Timeline } from "videowright";
import defaultAudioTrack from "./audio/tracks/v1/track.js";

const timeline: Timeline = {
	meta: {
		title: "آخر 24 ساعة - الحلقة 001",
		aspectRatio: "9:16",
		resolution: [1080, 1920],
		fps: 30,
	},
	segments: [{ id: "news-globe" }],
	default_audio_track: defaultAudioTrack,
};

export default timeline;
