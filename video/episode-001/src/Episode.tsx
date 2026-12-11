// @ts-nocheck
import React from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {geoOrthographic, geoPath} from 'd3-geo';
import {feature} from 'topojson-client';
import world from 'world-atlas/countries-50m.json';
import {delayRender, continueRender} from 'remotion';
import {scenes} from './scenes';

const fontFamily = 'CairoLocal, sans-serif';
const FACES = ["@font-face{font-family:'CairoLocal';font-weight:500 600;src:url('/fonts/cairo-arabic-500.woff2') format('woff2');unicode-range:U+0600-06FF, U+0750-077F, U+0870-0891, U+0897-08E1, U+08E3-08FF, U+200C-200E, U+2010-2011, U+204F, U+2E41, U+FB50-FDFF, U+FE70-FE74, U+FE76-FEFC, U+102E0-102FB, U+10E60-10E7E, U+10EC2-10EC7, U+10EC9-10EEE, U+10EF0-10EFF, U+1EE00-1EE03, U+1EE05-1EE1F, U+1EE21-1EE22, U+1EE24, U+1EE27, U+1EE29-1EE32, U+1EE34-1EE37, U+1EE39, U+1EE3B, U+1EE42, U+1EE47, U+1EE49, U+1EE4B, U+1EE4D-1EE4F, U+1EE51-1EE52, U+1EE54, U+1EE57, U+1EE59, U+1EE5B, U+1EE5D, U+1EE5F, U+1EE61-1EE62, U+1EE64, U+1EE67-1EE6A, U+1EE6C-1EE72, U+1EE74-1EE77, U+1EE79-1EE7C, U+1EE7E, U+1EE80-1EE89, U+1EE8B-1EE9B, U+1EEA1-1EEA3, U+1EEA5-1EEA9, U+1EEAB-1EEBB, U+1EEF0-1EEF1;}", "@font-face{font-family:'CairoLocal';font-weight:500 600;src:url('/fonts/cairo-latin-500.woff2') format('woff2');unicode-range:U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;}"];
const useLocalFont = () => {
  const [handle] = React.useState(() => delayRender('cairo font'));
  React.useEffect(() => {
    const st = document.createElement('style');
    st.textContent = FACES.join('\n').split("url('/fonts/").join("url('" + staticFile('fonts/'));
    document.head.appendChild(st);
    Promise.all([document.fonts.load("500 40px CairoLocal", "ابج"), document.fonts.load("600 40px CairoLocal", "ابج"), document.fonts.load("500 40px CairoLocal", "abc")])
      .then(() => continueRender(handle))
      .catch(() => continueRender(handle));
  }, []);
};

const countries = feature(world, world.objects.countries).features;
const GOLD = '#E3C16F';
const CREAM = '#F4F1E6';
const R = 400;
const CX = 540;
const CY = 480;

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const ease = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3);
const easeIO = (x) => {
  const c = clamp(x, 0, 1);
  return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2;
};
const clean = (w) => w.split('.').join('').split('،').join('').split(':').join('');
const startOf = (s) => s.chunks[0][0];
const endOf = (s) => s.chunks[s.chunks.length - 1][1];

const camera = (t) => {
  let i = 0;
  scenes.forEach((s, k) => {
    if (startOf(s) - 0.7 <= t) i = k;
  });
  const to = scenes[i];
  const from = scenes[Math.max(0, i - 1)];
  const p = i === 0 ? 1 : easeIO((t - (startOf(to) - 0.7)) / 1.5);
  const lon = from.focus[0] + (to.focus[0] - from.focus[0]) * p;
  const lat = from.focus[1] + (to.focus[1] - from.focus[1]) * p;
  const z = from.zoom + (to.zoom - from.zoom) * p;
  const hop = 1 - 0.28 * Math.sin(Math.PI * p) * (i === 0 ? 0 : 1);
  return {lon: lon + 2.2 * Math.sin(t * 0.5), lat, zoom: z * hop, i};
};

export const Episode = ({audio}) => {
  useLocalFont();
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const cam = camera(t);
  const projection = geoOrthographic()
    .translate([CX, CY])
    .scale(R * cam.zoom)
    .rotate([-cam.lon, -cam.lat])
    .clipAngle(90);
  const path = geoPath(projection);

  const active = scenes[cam.i];
  const pulse = 0.65 + 0.35 * Math.sin(t * 4);

  let glowOp = 0;
  const nodes = scenes.map((sc, i) => {
    const S = startOf(sc);
    const E = endOf(sc);
    const inT = (t - (S - 0.25)) / 0.3;
    const outT = i === scenes.length - 1 ? 1 : (E + 0.25 - t) / 0.3;
    const alpha = ease(Math.min(inT, outT));
    if (sc.op) glowOp = Math.max(glowOp, alpha);
    if (alpha <= 0) return null;
    const slide = (1 - ease(inT)) * 46;
    const words = [];
    sc.chunks.forEach((c) => {
      const ws = c[2].split(' ');
      const tot = ws.reduce((s, w) => s + w.length + 1, 0);
      let acc = 0;
      ws.forEach((w) => {
        const a = c[0] + ((c[1] - c[0]) * acc) / tot;
        acc += w.length + 1;
        const b = c[0] + ((c[1] - c[0]) * acc) / tot;
        words.push({w, a, b});
      });
    });
    const fs = words.length > 22 ? 62 : words.length > 14 ? 72 : 90;
    const headSize = sc.head.length > 10 ? 104 : 124;
    return (
      <div key={i} style={{position: 'absolute', left: 0, top: 0, width, height, opacity: alpha}}>
        <div style={{position: 'absolute', top: 925, left: 0, width, textAlign: 'center', transform: `translateY(${slide}px)`}}>
          <div style={{fontSize: headSize, fontWeight: 600, lineHeight: 1.15, color: sc.op ? CREAM : GOLD}}>{sc.head}</div>
          <div style={{fontSize: 46, fontWeight: 500, marginTop: 6, color: 'rgba(244,241,230,0.62)'}}>{sc.sub}</div>
        </div>
        {sc.big ? (
          <div style={{position: 'absolute', top: 560, left: 0, width, textAlign: 'center', transform: `translateY(${slide}px)`, textShadow: '0 6px 40px rgba(2,12,9,0.95)'}}>
            <div style={{fontSize: 230, fontWeight: 600, lineHeight: 1, color: GOLD}}>{sc.big}</div>
            <div style={{fontSize: 64, fontWeight: 500, color: CREAM}}>{sc.bigSub}</div>
          </div>
        ) : null}
        <div style={{position: 'absolute', top: 1175, left: 90, width: width - 180, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: 22, rowGap: 8, fontSize: fs, lineHeight: 1.4, fontWeight: 500}}>
          {words.map((x, k) => {
            const p = ease((t - x.a + 0.02) / 0.22);
            const cur = t >= x.a && t < x.b + 0.12;
            const isKey = sc.keys.indexOf(clean(x.w)) >= 0 && t >= x.a;
            return (
              <span key={k} style={{display: 'inline-block', opacity: p, transform: `translateY(${(1 - p) * 26}px)`, color: cur || isKey ? GOLD : CREAM}}>
                {x.w}
              </span>
            );
          })}
        </div>
      </div>
    );
  });

  const bgX = 50 + 22 * Math.sin(t * 0.22);
  const bgY = 30 + 12 * Math.cos(t * 0.17);
  const glow = 0.2 + 0.12 * glowOp;
  const goldIds = active.gold;
  const dimIds = active.dim;
  const marker = active.marker ? projection(active.marker) : null;

  return (
    <AbsoluteFill
      style={{
        direction: 'rtl',
        fontFamily,
        background: `radial-gradient(circle at ${bgX}% ${bgY}%, rgba(217,180,91,${glow}), rgba(217,180,91,0) 55%), linear-gradient(170deg, #04140f 0%, #0a3326 55%, #07231b 100%)`,
      }}
    >
      {audio ? <Audio src={staticFile('voice.mp3')} /> : null}
      <svg width={width} height={height} style={{position: 'absolute', left: 0, top: 0}}>
        <defs>
          <radialGradient id="ocean" cx="50%" cy="42%" r="62%">
            <stop offset="0%" stopColor="#0f4a37" />
            <stop offset="100%" stopColor="#03130e" />
          </radialGradient>
          <radialGradient id="halo" cx="50%" cy="50%" r="50%">
            <stop offset="88%" stopColor="rgba(227,193,111,0)" />
            <stop offset="96%" stopColor="rgba(227,193,111,0.22)" />
            <stop offset="100%" stopColor="rgba(227,193,111,0)" />
          </radialGradient>
          <clipPath id="disc">
            <circle cx={CX} cy={CY} r={R} />
          </clipPath>
        </defs>
        <circle cx={CX} cy={CY} r={R + 46} fill="url(#halo)" />
        <circle cx={CX} cy={CY} r={R} fill="url(#ocean)" />
        <g clipPath="url(#disc)">
          {countries.map((f, k) => {
            const id = String(f.id);
            const d = path(f);
            if (!d) return null;
            const isGold = goldIds.indexOf(id) >= 0;
            const isDim = dimIds.indexOf(id) >= 0;
            return (
              <path
                key={k}
                d={d}
                fill={isGold ? `rgba(227,193,111,${0.55 + 0.35 * pulse})` : isDim ? 'rgba(227,193,111,0.32)' : '#1d5842'}
                stroke={isGold ? GOLD : '#0a3326'}
                strokeWidth={isGold ? 2.2 : 0.8}
              />
            );
          })}
          {marker ? (
            <g>
              <circle cx={marker[0]} cy={marker[1]} r={10 + 26 * (1 - pulse)} fill="none" stroke={GOLD} strokeWidth={3} opacity={0.8} />
              <circle cx={marker[0]} cy={marker[1]} r={9} fill={GOLD} />
            </g>
          ) : null}
        </g>
        <circle cx={CX} cy={CY} r={R} fill="none" stroke="rgba(227,193,111,0.35)" strokeWidth={3} />
      </svg>
      {nodes}
    </AbsoluteFill>
  );
};
