# Mix: the user's recording (untouched) + procedural telemetry sound from events.json -> mix.wav
import sys, json, subprocess, os
import numpy as np
LIB = os.environ.get('LIB', '/root/lemo-opuscar'); sys.path.insert(0, LIB)
from core.audio import sfx
from core.audio.sfx import SR
P = os.path.dirname(os.path.abspath(__file__))
ev = json.load(open(f'{P}/events.json'))['ev']; DUR = 80.67
N = int(DUR * SR) + SR
subprocess.run(['ffmpeg','-y','-v','error','-i',f'{P}/assets/voice.mp3','-ar',str(SR),'-ac','1','-f','f32le',f'{P}/out/voice.f32'], check=True)
v = np.fromfile(f'{P}/out/voice.f32', dtype=np.float32).astype(np.float64)
voice = np.zeros((N, 2)); voice[:min(len(v), N), 0] = v[:N]; voice[:min(len(v), N), 1] = v[:N]
bed = np.zeros((N, 2)); hits = np.zeros((N, 2))
t = np.arange(N) / SR
# orbit hum + radio hiss (thins at the opinion, back for the close)
hum = (np.sin(2*np.pi*55*t) * .5 + np.sin(2*np.pi*82.4*t) * .25 + np.sin(2*np.pi*110.3*t) * .12) * (0.5 + 0.1*np.sin(2*np.pi*.11*t))
hiss = sfx.hp(sfx.noise(N / SR), 3500, 2) * .12
gain = 1 - .55 * np.clip((t - 62) / 1.8, 0, 1) * (1 - np.clip((t - 76.4) / 1.5, 0, 1))
fade = np.clip(t / .8, 0, 1) * np.clip((DUR - t) / 1.5, 0, 1)
b = (hum * .05 + hiss[:N] * .5) * gain * fade
bed[:, 0] += b; bed[:, 1] += b
def ping(f, d=.5, v=1.0):
    tt = sfx.t_(d); m = np.sin(2*np.pi*f*tt + 2.2*np.sin(2*np.pi*f*2*tt) * np.exp(-tt/.06))
    return m * np.exp(-tt/.12) * v
def whine(d, v=1.0):
    tt = sfx.t_(d); fr = 380 + 900 * np.sin(np.pi * tt / d) ** 1.5
    ph = 2*np.pi*np.cumsum(fr) / SR
    return np.sin(ph) * (np.sin(np.pi * tt / d) ** 2) * v
def scan(d, v=1.0):
    tt = sfx.t_(d); return sfx.bp(sfx.noise(d), 2500, 6500) * (np.sin(np.pi * tt / d) ** 2) * v
def tick(): tt = sfx.t_(.03); return sfx.bp(sfx.noise(.03), 1800, 5200) * np.exp(-tt/.006)
def swell(d):
    tt = sfx.t_(d); s = 0
    for k, f in enumerate([392, 493.9, 587.3, 740, 784, 987]):
        s = s + np.sin(2*np.pi*f*tt + k) * (1 / (1 + .3*k))
    return s * (np.sin(np.pi * np.clip(tt / d, 0, 1) * .5) ** 3) * np.exp(-np.clip(tt - d + .5, 0, 9) * 3)
def hit(): tt = sfx.t_(1.2); return (np.sin(2*np.pi*(52 + 40*np.exp(-tt/.05))*tt)) * np.exp(-tt/.28) + sfx.lp(sfx.noise(1.2), 700) * np.exp(-tt/.03) * .5
base = [523.3, 587.3, 659.3, 698.5, 784, 880, 987.8, 1046.5, 1174.7, 1318.5]
for e in ev:
    ty, at = e['type'], e['t']
    if ty == 'ping': sfx.add(hits, ping(base[min(e.get('n', 0), 9)], .6), at, .22, pan=((e.get('n', 0) % 3) - 1) * .3)
    elif ty == 'whine': sfx.add(hits, whine(e['dur']), at, .05)
    elif ty == 'scan': sfx.add(hits, scan(e['dur']), at, .09)
    elif ty == 'tick': sfx.add(hits, tick(), at, .5)
    elif ty == 'hit': sfx.add(hits, hit(), at, .4)
    elif ty == 'swell': sfx.add(hits, swell(e['dur'] + 1.0), at, .09)
# duck non-voice under speech a little
vm = np.convolve(np.abs(voice[:, 0]), np.ones(2400) / 2400, 'same'); duck = 1 - .35 * np.clip(vm / .04, 0, 1)
nv = (bed + hits) * duck[:, None]
mix = voice * 1.0 + nv
np.save(f'{P}/out/mix_pre.npy', mix.astype(np.float32))
import wave
def wr(path, a):
    a = np.clip(a, -1, 1); w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('<i2').tobytes()); w.close()
wr(f'{P}/out/mix_raw.wav', mix * .8)
print('ok', mix.shape, np.abs(mix).max())
