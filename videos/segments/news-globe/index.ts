import { defineSegment } from "videowright";
import { geoEquirectangular, geoPath } from "d3-geo";
import { feature, mesh } from "topojson-client";
import * as THREE from "three";
import earthUrl from "./assets/earth.jpg?url";
import countriesUrl from "./assets/countries.json?url";
import cairo600 from "./assets/fonts/cairo-arabic-600.woff2?url";
import cairo600Latin from "./assets/fonts/cairo-latin-600.woff2?url";
import { scenes } from "./scenes";

// Real satellite imagery (NASA Blue Marble) on a 3D globe, with real country borders
// (Natural Earth) drawn on top. One continuous camera flies between the news locations.
// Beats: waitForNext() at the start of every scene, so a new voiceover only needs new timing.

const W = 1080;
const H = 1920;
const GOLD = "#ffc83d";
const OVERLAY_W = 8192;
const OVERLAY_H = 4096;
const FLY = 1.7; // seconds to fly between scenes

type LL = [number, number];

const rad = (d: number) => (d * Math.PI) / 180;
const ease = (t: number) => (t < 0 ? 0 : t > 1 ? 1 : t * t * (3 - 2 * t));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

function lonLatToVec(lon: number, lat: number, r = 1) {
	const la = rad(lat);
	const lo = rad(lon);
	return new THREE.Vector3(r * Math.cos(la) * Math.cos(lo), r * Math.sin(la), -r * Math.cos(la) * Math.sin(lo));
}

// startSec of scene i = first chunk start
const sceneStart = (i: number) => scenes[i].chunks[0][0];
const END = scenes[scenes.length - 1].chunks.slice(-1)[0][1] + 0.03;

let host: HTMLElement | null = null;
let renderer: THREE.WebGLRenderer | null = null;
let three: {
	scene: THREE.Scene;
	camera: THREE.PerspectiveCamera;
	earth: THREE.Mesh;
	overlays: [THREE.Mesh, THREE.Mesh];
	textures: [THREE.CanvasTexture, THREE.CanvasTexture];
	canvases: [HTMLCanvasElement, HTMLCanvasElement];
} | null = null;
let world: { countries: any; borders: any } | null = null;

function drawOverlay(canvas: HTMLCanvasElement, goldIds: string[], dimIds: string[]) {
	const ctx = canvas.getContext("2d")!;
	ctx.clearRect(0, 0, canvas.width, canvas.height);
	const proj = geoEquirectangular().scale(canvas.width / (2 * Math.PI)).translate([canvas.width / 2, canvas.height / 2]);
	const path = geoPath(proj, ctx);
	const feats = world!.countries.features as any[];
	// dim countries
	ctx.fillStyle = "rgba(4,10,24,0.55)";
	for (const f of feats) {
		if (dimIds.includes(String(f.id))) {
			ctx.beginPath();
			path(f);
			ctx.fill();
		}
	}
	// gold fill
	ctx.fillStyle = "rgba(255,200,61,0.30)";
	for (const f of feats) {
		if (goldIds.includes(String(f.id))) {
			ctx.beginPath();
			path(f);
			ctx.fill();
		}
	}
	// all borders
	ctx.lineJoin = "round";
	ctx.strokeStyle = "rgba(255,255,255,0.55)";
	ctx.lineWidth = 3.6;
	ctx.beginPath();
	path(world!.borders);
	ctx.stroke();
	// gold outlines
	ctx.strokeStyle = GOLD;
	ctx.lineWidth = 5.5;
	ctx.shadowColor = GOLD;
	ctx.shadowBlur = 12;
	for (const f of feats) {
		if (goldIds.includes(String(f.id))) {
			ctx.beginPath();
			path(f);
			ctx.stroke();
		}
	}
	ctx.shadowBlur = 0;
}

async function loadImage(url: string) {
	const img = new Image();
	img.src = url;
	await img.decode();
	return img;
}

export default defineSegment({
	id: "news-globe",
	// start of scenes 2..9, then the end of the voiceover
	advances: [...scenes.slice(1).map((_, i) => sceneStart(i + 1)), END],
	voiceover: scenes.map((s) => s.chunks.map((c) => c[2]).join(" ")).join(" "),

	async mount(el) {
		host = el;
		el.style.cssText = "position:relative;width:100%;height:100%;overflow:hidden;background:#050b18;";
		// fonts (Cairo, local files)
		const style = document.createElement("style");
		style.textContent = `
@font-face{font-family:'CairoLocal';font-weight:400 900;src:url(${cairo600}) format('woff2');unicode-range:U+0600-06FF,U+200C-200E,U+2010-2011,U+204F,U+2E41,U+FB50-FDFF,U+FE80-FEFC;}
@font-face{font-family:'CairoLocal';font-weight:400 900;src:url(${cairo600Latin}) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD;}
`;
		el.appendChild(style);
		await Promise.all([document.fonts.load("600 80px CairoLocal", "عربي 24 Ab"), document.fonts.load("600 80px CairoLocal", "ابتث")]);

		// data
		const topo = await (await fetch(countriesUrl)).json();
		world = {
			countries: feature(topo, topo.objects.countries),
			borders: mesh(topo, topo.objects.countries, (a: any, b: any) => a !== b),
		};
		// also coastlines (outer edges)
		const coast = mesh(topo, topo.objects.countries, (a: any, b: any) => a === b);
		world.borders = { type: "GeometryCollection", geometries: [world.borders, coast] };

		const earthImg = await loadImage(earthUrl);

		// three
		const canvas = document.createElement("canvas");
		canvas.width = W;
		canvas.height = H;
		canvas.style.cssText = "position:absolute;inset:0;width:100%;height:100%;";
		el.appendChild(canvas);
		renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true });
		renderer.setPixelRatio(1);
		renderer.setSize(W, H, false);
		renderer.setClearColor(0x050b18, 1);
		const scene = new THREE.Scene();
		const camera = new THREE.PerspectiveCamera(60, W / H, 0.01, 20);
		camera.setViewOffset(W, H, 0, Math.round(H * 0.1), W, H);

		const baseTex = new THREE.Texture(earthImg);
		baseTex.colorSpace = THREE.SRGBColorSpace;
		baseTex.anisotropy = 8;
		baseTex.needsUpdate = true;
		const earth = new THREE.Mesh(
			new THREE.SphereGeometry(1, 160, 96),
			new THREE.MeshBasicMaterial({ map: baseTex, color: 0xd9dde6 }),
		);
		scene.add(earth);

		const canvases: [HTMLCanvasElement, HTMLCanvasElement] = [document.createElement("canvas"), document.createElement("canvas")];
		const textures = canvases.map((c) => {
			c.width = OVERLAY_W;
			c.height = OVERLAY_H;
			const t = new THREE.CanvasTexture(c);
			t.colorSpace = THREE.SRGBColorSpace;
			t.anisotropy = 8;
			return t;
		}) as unknown as [THREE.CanvasTexture, THREE.CanvasTexture];
		const overlays = textures.map((t, i) => {
			const m = new THREE.Mesh(
				new THREE.SphereGeometry(1.002 + i * 0.001, 160, 96),
				new THREE.MeshBasicMaterial({ map: t, transparent: true, opacity: 0, depthWrite: false }),
			);
			scene.add(m);
			return m;
		}) as unknown as [THREE.Mesh, THREE.Mesh];

		// atmosphere glow
		const glow = new THREE.Mesh(
			new THREE.SphereGeometry(1.12, 96, 64),
			new THREE.ShaderMaterial({
				transparent: true,
				side: THREE.BackSide,
				blending: THREE.AdditiveBlending,
				depthWrite: false,
				vertexShader: "varying vec3 vN; void main(){ vN = normalize(normalMatrix * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",
				fragmentShader: "varying vec3 vN; void main(){ float i = pow(0.62 - dot(vN, vec3(0.0,0.0,1.0)), 3.0); gl_FragColor = vec4(0.25,0.55,1.0,1.0) * i * 1.4; }",
			}),
		);
		scene.add(glow);

		three = { scene, camera, earth, overlays, textures, canvases };

		// HTML layers
		const ui = document.createElement("div");
		ui.style.cssText = "position:absolute;inset:0;font-family:CairoLocal,Cairo,sans-serif;direction:rtl;color:#fff;pointer-events:none;";
		ui.innerHTML = `
<div data-ref="topfade" style="position:absolute;left:0;right:0;top:0;height:420px;background:linear-gradient(#050b18e6,#050b1800);"></div>
<div data-ref="botfade" style="position:absolute;left:0;right:0;bottom:0;height:1000px;background:linear-gradient(#050b1800,#050b18f2 55%);"></div>
<div data-ref="tag" style="position:absolute;top:70px;right:60px;display:flex;align-items:center;gap:18px;font-weight:600;font-size:54px;letter-spacing:0;">
  <span data-ref="dot" style="width:26px;height:26px;border-radius:50%;background:#ff3b3b;box-shadow:0 0 24px #ff3b3b;"></span>
  <span>آخر 24 ساعة</span>
</div>
<div data-ref="marker" style="position:absolute;left:0;top:0;width:0;height:0;opacity:0;">
  <div data-ref="ring1" style="position:absolute;left:-60px;top:-60px;width:120px;height:120px;border-radius:50%;border:6px solid ${GOLD};"></div>
  <div style="position:absolute;left:-14px;top:-14px;width:28px;height:28px;border-radius:50%;background:${GOLD};box-shadow:0 0 30px ${GOLD};"></div>
</div>
<div data-ref="big" style="position:absolute;left:0;right:0;top:190px;text-align:center;opacity:0;">
  <div style="font-size:270px;font-weight:600;line-height:1;color:${GOLD};text-shadow:0 8px 60px #000c;"></div>
  <div style="font-size:84px;font-weight:600;margin-top:4px;text-shadow:0 4px 30px #000c;"></div>
</div>
<div data-ref="panel" style="position:absolute;left:60px;right:60px;bottom:120px;text-align:center;">
  <div data-ref="badge" style="display:inline-block;padding:6px 34px;border-radius:14px;font-size:50px;font-weight:600;background:${GOLD};color:#101826;opacity:0;"></div>
  <div data-ref="head" style="font-size:150px;font-weight:600;line-height:1.15;margin-top:18px;text-shadow:0 6px 40px #000d;opacity:0;"></div>
  <div data-ref="sub" style="font-size:62px;font-weight:600;color:#cdd7ea;margin-top:2px;opacity:0;"></div>
  <div data-ref="cap" style="margin-top:46px;min-height:240px;font-size:84px;font-weight:600;line-height:1.5;text-shadow:0 4px 30px #000e;"></div>
</div>
<div data-ref="progress" style="position:absolute;left:60px;right:60px;bottom:56px;height:10px;border-radius:5px;background:#ffffff26;direction:ltr;">
  <div data-ref="bar" style="height:100%;width:0%;border-radius:5px;background:${GOLD};"></div>
</div>`;
		el.appendChild(ui);
	},

	async play(ctx) {
		const t3 = three!;
		const ui = host!;
		const q = (r: string) => ui.querySelector(`[data-ref="${r}"]`) as HTMLElement;
		const head = q("head");
		const sub = q("sub");
		const cap = q("cap");
		const badge = q("badge");
		const big = q("big");
		const marker = q("marker");
		const ring1 = q("ring1");
		const bar = q("bar");
		const dot = q("dot");

		// camera state
		type Cam = { lon: number; lat: number; zoom: number };
		let from: Cam = { lon: 150, lat: 18, zoom: 0.92 };
		let to: Cam = { lon: scenes[0].focus[0], lat: scenes[0].focus[1], zoom: scenes[0].zoom };
		let flyStart = 0;
		let flyDur = 3.6; // first move: the spinning-earth intro
		let sceneIdx = 0;
		let sceneT0 = 0;
		let activeOverlay = 0;
		let overlayChangeAt = -10;
		let markerLL: LL | null = null;

		const beginScene = (i: number) => {
			const s = scenes[i];
			const now = ctx.clock() / 1000;
			sceneIdx = i;
			sceneT0 = now;
			// camera target
			from = baseAt(now);
			to = { lon: s.focus[0], lat: s.focus[1], zoom: s.zoom };
			flyStart = now;
			flyDur = i === 0 ? 3.6 : FLY;
			// overlay swap
			const next = 1 - activeOverlay;
			drawOverlay(t3.canvases[next], s.gold, s.dim);
			t3.textures[next].needsUpdate = true;
			activeOverlay = next;
			overlayChangeAt = now;
			markerLL = s.marker ?? null;
			// text
			head.textContent = s.head;
			sub.textContent = s.sub;
			badge.textContent = s.op ? "رأي" : "خبر";
			badge.style.background = s.op ? "#ff5a4f" : GOLD;
			badge.style.color = s.op ? "#fff" : "#101826";
			for (const el of [head, sub, badge]) {
				el.animate([{ opacity: 0, transform: "translateY(26px)" }, { opacity: 1, transform: "translateY(0)" }], {
					duration: 500,
					fill: "forwards",
					easing: "ease-out",
				});
			}
			if (s.big) {
				(big.children[0] as HTMLElement).textContent = s.big;
				(big.children[1] as HTMLElement).textContent = s.bigSub ?? "";
				big.animate([{ opacity: 0, transform: "scale(0.8)" }, { opacity: 1, transform: "scale(1)" }], {
					duration: 600,
					delay: 500,
					fill: "forwards",
					easing: "cubic-bezier(.2,1.4,.4,1)",
				});
			} else {
				big.getAnimations().forEach((a) => a.cancel());
				big.style.opacity = "0";
			}
		};

		// Base pose (flight only) and sway are separate: a flight always starts from the base pose,
		// so the sway (a pure function of time) stays continuous across scene cuts.
		const baseAt = (now: number): Cam => {
			const k = ease((now - flyStart) / flyDur);
			const hop = Math.sin(Math.PI * k) * 0.16; // zoom out a little mid-flight
			return {
				lon: lerp(from.lon, to.lon, k),
				lat: lerp(from.lat, to.lat, k),
				zoom: lerp(from.zoom, to.zoom, k) * (1 - hop),
			};
		};
		const camAt = (now: number): Cam => {
			const b = baseAt(now);
			return { lon: b.lon + Math.sin(now * 0.45) * 0.45, lat: b.lat + Math.cos(now * 0.37) * 0.25, zoom: b.zoom };
		};

		const captionWords = (s: (typeof scenes)[number], rel: number) => {
			// current chunk by time
			const abs = s.chunks[0][0] + rel;
			let chunk = s.chunks[0];
			for (const c of s.chunks) if (abs >= c[0]) chunk = c;
			const words = chunk[2].split(/\s+/);
			const dur = Math.max(0.3, chunk[1] - chunk[0]);
			const p = (abs - chunk[0]) / dur;
			const shown = Math.max(1, Math.min(words.length, Math.ceil(p * words.length * 1.08)));
			const keyHit = (w: string) => s.keys.some((k) => w.replace(/[،,.:؟?!"]/g, "").includes(k));
			return words.slice(0, shown).map((w) => ({ w, key: keyHit(w) }));
		};
		// Build caption nodes with textContent (no HTML parsing of text).
		const setCaption = (el: HTMLElement, items: { w: string; key: boolean }[]) => {
			const nodes: Node[] = [];
			items.forEach((it, i) => {
				if (i > 0) nodes.push(document.createTextNode(" "));
				const span = document.createElement("span");
				span.style.color = it.key ? GOLD : "#fff";
				span.textContent = it.w;
				nodes.push(span);
			});
			el.replaceChildren(...nodes);
		};

		const frame = () => {
			const now = ctx.clock() / 1000;
			const c = camAt(now);
			const d = 1 + 2.5 / c.zoom;
			const dir = lonLatToVec(c.lon, c.lat, 1);
			t3.camera.position.copy(dir.clone().multiplyScalar(d));
			t3.camera.up.set(0, 1, 0);
			t3.camera.lookAt(0, 0, 0);
			// overlay cross-fade
			const k = ease((now - overlayChangeAt) / 0.9);
			(t3.overlays[activeOverlay].material as THREE.MeshBasicMaterial).opacity = k;
			(t3.overlays[1 - activeOverlay].material as THREE.MeshBasicMaterial).opacity = 1 - k;
			renderer!.render(t3.scene, t3.camera);

			// marker (project to screen)
			if (markerLL) {
				const v = lonLatToVec(markerLL[0], markerLL[1], 1.003);
				const facing = v.clone().normalize().dot(t3.camera.position.clone().normalize()) > 0.2;
				const p = v.clone().project(t3.camera);
				marker.style.left = `${(p.x * 0.5 + 0.5) * W}px`;
				marker.style.top = `${(-p.y * 0.5 + 0.5) * H}px`;
				marker.style.opacity = facing ? String(Math.min(1, (now - overlayChangeAt) / 0.8)) : "0";
				const ph = (now * 1.1) % 1;
				ring1.style.transform = `scale(${0.4 + ph * 1.2})`;
				ring1.style.opacity = String(1 - ph);
			} else {
				marker.style.opacity = "0";
			}
			// captions
			setCaption(cap, captionWords(scenes[sceneIdx], now - sceneT0));
			bar.style.width = `${Math.min(100, (now / END) * 100)}%`;
			dot.style.opacity = String(0.55 + 0.45 * Math.abs(Math.sin(now * 3)));
		};

		let alive = true;
		ctx.signal.addEventListener("abort", () => {
			alive = false;
		});
		const loop = () => {
			if (!alive) return;
			frame();
			requestAnimationFrame(loop);
		};

		beginScene(0);
		requestAnimationFrame(loop);

		for (let i = 1; i < scenes.length; i++) {
			await ctx.waitForNext();
			beginScene(i);
		}
		await ctx.waitForNext();
		alive = false;
	},

	unmount() {
		// Release GPU resources owned by the segment before dropping the renderer.
		three?.scene.traverse((o) => {
			const m = o as THREE.Mesh;
			m.geometry?.dispose();
			const mats = Array.isArray(m.material) ? m.material : m.material ? [m.material] : [];
			for (const mat of mats) {
				(mat as THREE.MeshBasicMaterial).map?.dispose();
				mat.dispose();
			}
		});
		three?.textures.forEach((t) => t.dispose());
		renderer?.dispose();
		renderer = null;
		three = null;
		host = null;
	},
});
