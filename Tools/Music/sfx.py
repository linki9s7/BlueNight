"""BlueNight の効果音を作る。

使い方: python3 Tools/Music/sfx.py
      python3 Tools/Music/sfx.py --candidates   # 試聴用の候補だけを Tools/Music/out/se_candidates/ に WAV で（Assets には書かない）
      python3 Tools/Music/sfx.py --promote      # 「良い」が出た候補（PROMOTED）の WAV をそのまま OGG にして Assets と一覧へ

方針
- 現実の物の音（足音・ランタン・スイッチ）は、録音（sources/、パブリックドメイン・CC0・CC BY）を材料に組み立てる。
  例：足音 =「かかと」（木を叩く録音を小さく硬くしたもの）＋「つま先」＋「靴底のこすれ」（雨粒の録音）。
- 同じ音の連続が機械的に聞こえないよう、足音などは 1 種類につき 6 パターン作り、ゲーム側で順番を変えて鳴らす。
- 影の音は、水の録音を逆再生したり低くしたりして「この世のものではない」感じを出す。
- 電灯のうなりのような電気の音だけは合成する（もともと単純な音なので不自然になりにくい）。
- UI の音は uisfx の dreamy セット（CC0）を使い、余韻の後ろの無音を詰めて音量をそろえる。

出力：Assets/006_Audio/SE/<種類>/*.ogg と se_manifest.json、試聴用 Tools/Music/out/preview/se_*.mp3
"""

import json
import math
import os
import subprocess
import sys
import tempfile

import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    from scipy.signal import butter, sosfilt
except ImportError:  # scipy が無い所（いまのローカル環境）では、同じ計算の numpy 版を使う
    from numpy_filters import butter, sosfilt  # noqa: E402
try:
    from blue_song import ROOT, encode, write_wav  # noqa: E402
except ImportError:  # 曲の道具が入っていない所でも、候補（--candidates）だけは作れるように
    ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
    encode = write_wav = None

RATE = 48000
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")  # ffmpeg が PATH に無いときは、置き場所を環境変数 FFMPEG で渡す
SRC = os.path.join(HERE, "sources")
OUT = os.path.join(ROOT, "Assets", "006_Audio", "SE")
PREVIEW = os.path.join(ROOT, "Tools", "Music", "out", "preview")
CANDIDATES = os.path.join(ROOT, "Tools", "Music", "out", "se_candidates")
VARIATIONS = 6


# ---------------------------------------------------------------- 道具

def load(name):
    raw = subprocess.run([FFMPEG, "-loglevel", "error", "-i", os.path.join(SRC, name), "-f", "f32le", "-ac", "1",
                          "-ar", str(RATE), "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def seconds(s):
    return int(round(s * RATE))


def lowpass(x, hz, order=2):
    return sosfilt(butter(order, hz, "low", fs=RATE, output="sos"), x)


def highpass(x, hz, order=2):
    return sosfilt(butter(order, hz, "high", fs=RATE, output="sos"), x)


def bandpass(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=RATE, output="sos"), x)


def speed(x, ratio):
    """速さ（＝音の高さ）を変える。ratio > 1 で高く短く。"""
    n = int(len(x) / ratio)
    return np.interp(np.arange(n) * ratio, np.arange(len(x)), x)


def decay(n, tau):
    return np.exp(-np.arange(n) / (tau * RATE))


def fade(x, fade_in=0.002, fade_out=0.02):
    x = x.copy()
    a, b = min(len(x), seconds(fade_in)), min(len(x), seconds(fade_out))
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b) ** 2
    return x


def onsets(x, min_gap=0.06, threshold=0.3):
    """録音の中の「打撃」の始まりの位置（ノックの 1 回 1 回など）。"""
    block = seconds(0.001)
    env = np.array([np.abs(x[i:i + block]).max() for i in range(0, len(x) - block, block)])
    peak = env.max()
    found, last = [], -10 ** 9
    for i in range(1, len(env)):
        if env[i] > peak * threshold and env[i] >= env[i - 1] and (i + 1 >= len(env) or env[i] >= env[i + 1]):
            j = i
            while j > 0 and env[j - 1] > env[i] * 0.1 and i - j < 20:
                j -= 1
            if (j - last) * block > seconds(min_gap):
                found.append(j * block)
                last = j
    return found


def slices(x, length, **kw):
    return [x[s:s + seconds(length)] for s in onsets(x, **kw) if s + seconds(length) <= len(x)]


def mix(length, *parts):
    """(音, 開始秒, 音量) を重ねる。"""
    out = np.zeros(seconds(length))
    for sound, at, gain in parts:
        sound = fade(sound, fade_in=0.001, fade_out=0.004)  # 部品の頭と終わりの「プチッ」を防ぐ
        start = seconds(at)
        n = min(len(sound), len(out) - start)
        if n > 0:
            out[start:start + n] += sound[:n] * gain
    return out


def random_slice(x, length, rng):
    n = seconds(length)
    start = int(rng.integers(0, len(x) - n))
    return x[start:start + n]


def peak_to(x, db):
    return x * (10 ** (db / 20.0) / (np.max(np.abs(x)) + 1e-12))


def stereo(x, pan=0.0):
    angle = (pan + 1) * math.pi / 4
    return np.stack([x * math.cos(angle), x * math.sin(angle)], axis=1)


def trim_tail(x, floor_db=-60.0):
    """後ろの無音を詰める。"""
    level = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    loud = np.where(level > np.max(level) * 10 ** (floor_db / 20.0))[0]
    return x[: loud[-1] + seconds(0.01)] if len(loud) else x


# ---------------------------------------------------------------- 材料

class Materials:
    def __init__(self):
        self.knocks = slices(load("knock_wood_stephan.ogg"), 0.16)        # 木を叩く 1 回ずつ
        self.ticks = slices(load("clock_ticking_natalie.ogg"), 0.07)      # 時計の「カチ」1 回ずつ
        self.clangs = slices(load("metal_clang.ogg"), 0.8, threshold=0.2)  # 金属を打つ 1 回ずつ
        plop = load("plop_pacomav.ogg")
        self.plop = plop[max(0, onsets(plop)[0] - seconds(0.002)):]  # 頭の無音を詰める
        self.rain = load("rain_mike_koenig.ogg")
        self.river = load("river_adam_newns.ogg")
        self.waterfall = load("waterfall_leonard_graf.ogg")

    def pick(self, items, rng):
        return items[int(rng.integers(len(items)))]


# ---------------------------------------------------------------- 足音

def step_stone(m, rng):
    """石畳・アスファルト：硬く短いかかと＋小さなつま先＋靴底のこすれ。ルリは軽く歩く。"""
    heel = lowpass(speed(m.pick(m.knocks, rng), rng.uniform(1.2, 1.4)), 3200)
    heel = heel[: seconds(0.1)] * decay(len(heel[: seconds(0.1)]), 0.015)  # 硬い地面なので響きは短く
    toe = lowpass(speed(m.pick(m.knocks, rng), rng.uniform(1.6, 1.9)), 4200)[: seconds(0.05)]
    toe *= decay(len(toe), 0.012)
    grit = bandpass(random_slice(m.rain, 0.09, rng), 2500, 9000) * decay(seconds(0.09), 0.02)
    step = mix(0.24, (heel, 0.0, 1.0), (toe, rng.uniform(0.045, 0.07), 0.35), (grit, rng.uniform(0.0, 0.012), 0.3))
    return fade(highpass(step, 90))


def step_wet(m, rng):
    """濡れた路面・水たまり：やわらかいかかと＋小さな水はね。"""
    heel = lowpass(speed(m.pick(m.knocks, rng), rng.uniform(1.15, 1.3)), 2500)[: seconds(0.1)]
    heel *= decay(len(heel), 0.02)
    splash = speed(m.plop, rng.uniform(1.4, 2.0))
    water = bandpass(random_slice(m.river, 0.16, rng), 1200, 7000) * decay(seconds(0.16), 0.045)
    step = mix(0.28, (heel, 0.0, 0.8), (splash, rng.uniform(0.0, 0.01), 0.35), (water, 0.005, 0.5))
    return fade(highpass(step, 90))


def step_wood(m, rng):
    """木の床（夜の学校）：少し響くかかと＋つま先。"""
    heel = lowpass(speed(m.pick(m.knocks, rng), rng.uniform(0.95, 1.1)), 5000)[: seconds(0.14)]
    heel *= decay(len(heel), 0.04)
    toe = lowpass(speed(m.pick(m.knocks, rng), rng.uniform(1.3, 1.5)), 5000)[: seconds(0.06)]
    toe *= decay(len(toe), 0.015)
    step = mix(0.26, (heel, 0.0, 1.0), (toe, rng.uniform(0.05, 0.075), 0.3))
    return fade(highpass(step, 70))


# ---------------------------------------------------------------- ランタン

def clink(m, rng, ratio, length=0.4, tau=0.08):
    sound = lowpass(speed(m.pick(m.clangs, rng), ratio), 8000)[: seconds(length)]
    return sound * decay(len(sound), tau)


def lantern_hang(m, rng):
    """フックに掛ける：留め金の「カチ」→ 小さな金具の音 → 揺れて止まる軽い音。"""
    latch = speed(m.pick(m.ticks, rng), rng.uniform(0.85, 0.95))
    sound = mix(0.7, (latch, 0.0, 0.7), (clink(m, rng, rng.uniform(1.4, 1.6)), 0.05, 0.45),
                (clink(m, rng, rng.uniform(1.8, 2.1), tau=0.05), rng.uniform(0.17, 0.22), 0.18))
    return fade(highpass(sound, 150))


def lantern_take(m, rng):
    """フックから外す：金具の音 → 持ち手がこすれる音 → 「カチ」。"""
    scrape = bandpass(random_slice(m.rain, 0.12, rng), 1500, 6000) * np.hanning(seconds(0.12))
    sound = mix(0.55, (clink(m, rng, rng.uniform(1.5, 1.7)), 0.0, 0.4), (scrape, 0.04, 0.25),
                (speed(m.pick(m.ticks, rng), 1.0), 0.13, 0.55))
    return fade(highpass(sound, 150))


# ---------------------------------------------------------------- 街灯

def mains_hum(length, rng, flicker=False):
    """古い街灯のうなり（100 Hz とその倍音）と、ときどきの「ジジッ」。"""
    t = np.arange(seconds(length)) / RATE
    hum = sum((1.0 / k ** 1.3) * np.sin(2 * math.pi * 100 * k * t + rng.uniform(0, 6.28)) for k in range(1, 14))
    buzz_gate = (np.sin(2 * math.pi * 100 * t) > 0.92).astype(float)
    buzz = bandpass(rng.standard_normal(len(t)), 2000, 5000) * lowpass(buzz_gate, 3000)
    sound = lowpass(hum, 2500) * 0.6 + buzz * 0.25
    if flicker:
        gate = np.ones(len(t))
        for a, b in [(0.05, 0.11), (0.16, 0.2)]:
            gate[seconds(a):seconds(b)] = 0.15
        sound *= lowpass(gate, 200)
    return sound


def light_on(m, rng):
    click = speed(m.pick(m.ticks, rng), 0.75)
    hum = mains_hum(0.9, rng, flicker=True) * np.minimum(1, np.arange(seconds(0.9)) / seconds(0.2))
    hum[-seconds(0.45):] *= np.linspace(1, 0, seconds(0.45)) ** 2
    return fade(mix(1.0, (click, 0.0, 0.9), (hum, 0.03, 0.07)))


def light_off(m, rng):
    click = speed(m.pick(m.ticks, rng), 0.7)
    hum = mains_hum(0.25, rng) * np.linspace(1, 0, seconds(0.25)) ** 2
    return fade(mix(0.4, (hum, 0.0, 0.12), (click, 0.0, 0.9)))


# ---------------------------------------------------------------- 影

def shadow_presence(m, rng, length=4.0):
    """影が近くにいる気配（くり返し再生用）。逆さに流した水の音を細くして、息のようにゆらす。"""
    xfade = seconds(0.5)
    n = seconds(length)
    material = bandpass(random_slice(m.river, length + 0.5, rng)[::-1], 300, 1800)
    t = np.arange(len(material)) / RATE
    breath = 0.6 + 0.4 * np.sin(2 * math.pi * t / length * 3) ** 2  # ループの長さで 3 回、息をする
    material *= breath
    loop = material[xfade:xfade + n].copy()
    w = np.linspace(0, 1, xfade)
    loop[-xfade:] = loop[-xfade:] * np.cos(w * math.pi / 2) + material[:xfade] * np.sin(w * math.pi / 2)
    return loop


def shadow_escape(m, rng):
    """影がすっと逃げる：滝の音を細くして、高い音から低い音へ流しながら左右に横切る。"""
    n = seconds(0.75)
    raw = random_slice(m.waterfall, 0.75, rng)
    t = np.linspace(0, 1, n)
    hi, mid, lo = bandpass(raw, 2500, 7000), bandpass(raw, 900, 2500), bandpass(raw, 250, 900)
    body = hi * np.clip(1 - t * 2, 0, 1) + mid * np.sin(math.pi * t) + lo * np.clip(t * 2 - 0.5, 0, 1)
    env = np.minimum(1, t / 0.08) * (1 - t) ** 1.5
    body = fade(body * env)
    direction = rng.choice([-1.0, 1.0])
    pos = direction * (t * 1.4 - 0.7)
    return np.stack([body * np.cos((pos + 1) * math.pi / 4), body * np.sin((pos + 1) * math.pi / 4)], axis=1)


def shadow_capture(m, rng):
    """影を捕まえた：逆再生の金属の響きが吸い込まれるように近づき、やわらかい「どん」で止まる。"""
    tail = lowpass(speed(m.pick(m.clangs, rng), 0.55), 3000)[: seconds(0.7)]
    swell = tail[::-1] * np.linspace(0, 1, len(tail)) ** 2
    thud = lowpass(speed(m.pick(m.knocks, rng), 0.5), 700)[: seconds(0.3)] * decay(seconds(0.3), 0.08)
    ring = lowpass(speed(m.pick(m.clangs, rng), 0.55), 3000)[: seconds(0.9)] * decay(seconds(0.9), 0.3)
    air = bandpass(random_slice(m.waterfall, 0.9, rng), 2000, 6000) * decay(seconds(0.9), 0.25)
    mono = mix(1.7, (swell, 0.0, 0.6), (thud, 0.68, 1.0), (ring, 0.7, 0.18), (air, 0.7, 0.12))
    return fade(highpass(mono, 50), fade_out=0.15)


# ---------------------------------------------------------------- 第 2 章：傘の雨・ランタン立て・追いかけっこの手ごたえ
# まだ候補（ユーザーが聞いて「良い」を出したものだけ、下の CATALOG に移して Assets へ書き出す）。
# 書き出しは build_candidates()（--candidates）で、Tools/Music/out/se_candidates/ に WAV だけ。

UMBRELLA_LOOP = 10.0  # 傘の雨のループの長さ（秒）。大粒のしずくの並びが短い周期でくり返して聞こえないように長め


def load_stereo(name):
    raw = subprocess.run([FFMPEG, "-loglevel", "error", "-i", os.path.join(SRC, name), "-f", "f32le", "-ac", "2",
                          "-ar", str(RATE), "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def place_around(out, sound, at):
    """輪（ループ）の上に音を置く。終わりからはみ出した分は頭へ回り込むので、継ぎ目ができない。"""
    idx = (np.arange(len(sound)) + at) % len(out)
    np.add.at(out, idx, sound)


def circular_band(x, lo=None, hi=None, order=2):
    """ループを壊さないフィルター（周波数領域で、バターワースと同じ形をかける。ambience.py と同じ考え方）。"""
    f = np.maximum(np.fft.rfftfreq(len(x), 1.0 / RATE), 1.0)
    shape = np.ones_like(f)
    if lo:
        shape /= np.sqrt(1 + (lo / f) ** (2 * order))
    if hi:
        shape /= np.sqrt(1 + (f / hi) ** (2 * order))
    shape[0] = 0.0
    cols = x if x.ndim == 2 else x[:, None]
    out = np.stack([np.fft.irfft(np.fft.rfft(cols[:, c]) * shape, len(x)) for c in range(cols.shape[1])], axis=1)
    return out if x.ndim == 2 else out[:, 0]


def rain_highs(rain, n, rng, grain_seconds=0.6, lo=3000):
    """確定の雨の録音（ambient_rain の元と同じ録音）から、高い所（粒がはじける「サー」）だけを残した輪。
    録音のランダムな位置から断片を切り出して半分ずつ重ねる（ambience.py の texture と同じやり方）。"""
    grain = seconds(grain_seconds)
    window = np.sin(np.pi * (np.arange(grain) + 0.5) / grain)
    out = np.zeros((n, 2))
    for start in range(0, n, grain // 2):
        for c in range(2):
            ratio = 1.0 + rng.uniform(-0.03, 0.03)
            need = int(grain * ratio) + 2
            offset = int(rng.integers(0, len(rain) - need))
            seg = rain[offset:offset + need, int(rng.integers(0, 2))]
            seg = np.interp(np.arange(grain) * ratio, np.arange(need), seg) * window
            column = np.zeros((n, 1))
            place_around(column, seg[:, None], start)
            out[:, c] += column[:, 0]
    return circular_band(out, lo=lo)


def vinyl_drop(m, rng, size=1.0):
    """ビニールの膜に当たる雨粒 1 粒：粒がはじける「チッ」（雨の録音のごく短い切れはし）＋
    張った膜が鳴る「ぱ」（木を叩く録音をうんと高く・短くした、プラスチックっぽい音）。size が大きいほど低く長く大きい。"""
    click = highpass(random_slice(m.rain, 0.006, rng), 3000) * decay(seconds(0.006), 0.0009)
    body = speed(m.pick(m.knocks, rng), rng.uniform(3.5, 5.5) / size ** 0.6)
    body = bandpass(body[: seconds(0.05 * size)], 700, 8000)
    body *= decay(len(body), rng.uniform(0.003, 0.006) * size)
    click = click / (np.max(np.abs(click)) + 1e-12)
    body = body / (np.max(np.abs(body)) + 1e-12)
    out = np.zeros(max(len(click), len(body)))
    out[: len(click)] += click * 0.7
    out[: len(body)] += body * (0.5 + 0.25 * min(size, 2.0))
    return fade(out, fade_in=0.0003, fade_out=0.002)


def umbrella_rain(m, rng, heavy=False):
    """傘（透明なビニール傘）に当たる雨。ループ（ルリが傘をさして、屋根の外にいる間）。
    ① 確定の雨の録音の高い所（3 kHz より上）を薄く敷く。
    ② 膜に当たる粒の「ぱたぱた」を、輪の上にでたらめな時刻で並べる（左右にも少し散らす）。
    ③ heavy：粒を少なく大きくし、骨の先から落ちる大粒のしずく（「ぽたっ」）と、膜全体の低い鳴り（「ぼぼぼ」）を足す。"""
    n = seconds(UMBRELLA_LOOP)
    rate, size_mu, bed_gain = (38.0, 1.25, 0.32) if heavy else (70.0, 0.85, 0.5)
    patter = np.zeros((n, 2))
    count = rng.poisson(rate * UMBRELLA_LOOP)
    for _ in range(count):
        size = float(np.clip(rng.lognormal(np.log(size_mu), 0.25), 0.5, 2.0))
        drop = vinyl_drop(m, rng, size) * min(rng.lognormal(0.0, 0.35), 2.0) * size
        patter_pan = rng.uniform(-0.55, 0.55)
        place_around(patter, stereo(drop, patter_pan), int(rng.integers(0, n)))
    if heavy:
        for _ in range(rng.poisson(0.8 * UMBRELLA_LOOP)):
            drip = vinyl_drop(m, rng, rng.uniform(1.8, 2.4))
            plop = lowpass(speed(m.plop, rng.uniform(1.6, 2.0)), 5000)
            both = np.zeros(max(len(drip), len(plop)))
            both[: len(drip)] += drip
            both[: len(plop)] += plop / (np.max(np.abs(plop)) + 1e-12) * 0.35
            place_around(patter, stereo(both * 2.2, rng.choice([-0.6, 0.6])), int(rng.integers(0, n)))
    patter /= np.sqrt(np.mean(patter ** 2)) + 1e-12
    bed = rain_highs(m.rain_stereo, n, rng)
    bed /= np.sqrt(np.mean(bed ** 2)) + 1e-12
    loop = patter + bed * bed_gain
    if heavy:
        drum = circular_band(patter, lo=150, hi=450)  # 膜全体が太鼓のように鳴る低い所（粒の音そのものから取る）
        loop += drum / (np.sqrt(np.mean(drum ** 2)) + 1e-12) * 0.25
    return loop


def lantern_place(m, rng):
    """ランタン立て（たたむ金属の三脚）を石畳に置く：3 本の脚の先が少しずつずれて当たる「カカッ」
    （時計の「カチ」を高くした金属の先＋木を叩く録音を硬くした石の芯）→ 濡れた石の小さなはね →
    フックのランタンが揺れて金具が鳴る（lantern_hang と同じ金属の録音）。"""
    parts, at = [], 0.0
    for k in range(3):
        tip = highpass(speed(m.pick(m.ticks, rng), rng.uniform(1.1, 1.4)), 1200)[: seconds(0.04)]
        tip *= decay(len(tip), 0.006)
        stone = lowpass(speed(m.pick(m.knocks, rng), rng.uniform(1.5, 1.8)), 2500)[: seconds(0.06)]
        stone *= decay(len(stone), 0.01)
        parts += [(tip, at, 0.7 - 0.15 * k), (stone, at, 0.5 - 0.1 * k)]
        at += rng.uniform(0.012, 0.03)
    grit = bandpass(random_slice(m.rain, 0.08, rng), 2500, 9000) * decay(seconds(0.08), 0.02)
    wet = bandpass(speed(m.plop, rng.uniform(2.2, 2.8)), 1500, 8000)
    sound = mix(0.75, *parts, (grit, 0.0, 0.25), (wet, 0.005, 0.12),
                (clink(m, rng, rng.uniform(1.4, 1.6), tau=0.07), 0.07, 0.35),
                (clink(m, rng, rng.uniform(1.8, 2.1), tau=0.05), rng.uniform(0.22, 0.28), 0.14))
    return fade(highpass(sound, 120))


def shadow_notice(m, rng):
    """影がルリに気づいて、こちらを向く（気づく距離の 2 マス手前）。影の気配（shadow_presence）と同じ「逆さの川の音」を、
    息を吸うようにふくらませて、ふっと止める。下に滝の録音の低い所を逆さにして薄く足す。"""
    n = seconds(0.7)
    t = np.linspace(0, 1, n)
    env = np.where(t < 0.8, (t / 0.8) ** 2.5, np.clip(1 - (t - 0.8) / 0.2, 0, 1) ** 2)
    breath = bandpass(random_slice(m.river, 0.7, rng)[::-1], 400, 2200)
    low = bandpass(random_slice(m.waterfall, 0.7, rng)[::-1], 150, 500)
    breath /= np.max(np.abs(breath)) + 1e-12
    low /= np.max(np.abs(low)) + 1e-12
    return fade((breath + low * 0.35) * env, fade_out=0.03)


def shadow_cornered(m, rng):
    """追いつめた（「もう逃げ場はないだろ〜♪」）：影がびくっと震える（滝の録音を細くして 1 秒に 15 回ふるわせる）＋
    影の上で小さく光る（同じ金属の響きを高くして 2 つ。2 つ目は 5 度上＝速さ 1.5 倍）。"""
    n = seconds(0.4)
    t = np.arange(n) / RATE
    shiver = bandpass(random_slice(m.waterfall, 0.4, rng), 700, 3000)
    shiver *= (0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * math.pi * 15 * t))) * np.minimum(1, t / 0.01) * np.exp(-t / 0.12)
    shiver /= np.max(np.abs(shiver)) + 1e-12
    metal = m.pick(m.clangs, rng)

    def ping(ratio, tau):
        s = highpass(lowpass(speed(metal, ratio), 9000), 1500)[: seconds(0.6)]
        return s * decay(len(s), tau) / (np.max(np.abs(s)) + 1e-12)

    sound = mix(0.9, (shiver, 0.0, 0.7), (ping(2.2, 0.18), 0.05, 0.8), (ping(3.3, 0.15), 0.13, 0.6))
    return fade(highpass(sound, 100), fade_out=0.1)


def exit_blocked(m, rng):
    """抜け道がふさがった（水色のゆらめきが灰色に落ち着く）：やわらかく閉まる「とん」（木を叩く録音を低く、こもらせる）＋
    光が落ち着く小さな響き（金属の録音を少し高く、短く、こもらせて）。"""
    thud = lowpass(speed(m.pick(m.knocks, rng), 0.9), 2000)[: seconds(0.2)]
    thud *= decay(len(thud), 0.035)
    glow = lowpass(speed(m.pick(m.clangs, rng), 1.3), 4000)[: seconds(0.5)]
    glow *= decay(len(glow), 0.12)
    thud /= np.max(np.abs(thud)) + 1e-12
    glow /= np.max(np.abs(glow)) + 1e-12
    sound = mix(0.6, (thud, 0.0, 1.0), (glow, 0.01, 0.5))
    return fade(highpass(sound, 150), fade_out=0.08)  # 低すぎる所を切って、小さなスピーカーでも「とん」が聞こえるように


def chase_retry(m, rng):
    """やり直し（ふっと暗くなって、全部最初に戻る）：低くした金属の余韻を逆さにして吸いこみ（巻き戻す感じ。shadow_capture の
    前半と同じ作り方を、弱く短く）→ 小さな「とん」で戻る → 雨の高い所がすっと戻ってくる。"""
    tail = lowpass(speed(m.pick(m.clangs, rng), 0.7), 2500)[: seconds(0.6)]
    swell = tail[::-1] * np.linspace(0, 1, len(tail)) ** 2
    swell /= np.max(np.abs(swell)) + 1e-12
    reset = lowpass(speed(m.pick(m.knocks, rng), 0.7), 900)[: seconds(0.2)]
    reset *= decay(len(reset), 0.04)
    reset /= np.max(np.abs(reset)) + 1e-12
    air = bandpass(random_slice(m.rain, 0.6, rng), 2500, 9000) * np.sin(np.linspace(0, math.pi, seconds(0.6))) ** 2
    air /= np.max(np.abs(air)) + 1e-12
    sound = mix(1.3, (swell, 0.0, 0.7), (reset, 0.58, 0.6), (air, 0.62, 0.25))
    return fade(highpass(sound, 60), fade_out=0.1)


def place_denied(m, rng):
    """置けない所で F：こもった小さな「コッ、コ」（2 回目を低く弱く）。たたんだ三脚の金具が小さく鳴る音（時計の「カチ」）を
    少し混ぜて、足音（木を叩く録音）と聞き分けられるようにする。"""
    def tap(ratio, cutoff):
        knock = lowpass(speed(m.pick(m.knocks, rng), ratio), cutoff)[: seconds(0.09)]
        knock *= decay(len(knock), 0.02)
        tick = lowpass(speed(m.pick(m.ticks, rng), ratio * 0.9), 3000)[: seconds(0.05)]
        tick *= decay(len(tick), 0.01)
        knock /= np.max(np.abs(knock)) + 1e-12
        tick /= np.max(np.abs(tick)) + 1e-12
        return mix(0.09, (knock, 0.0, 1.0), (tick, 0.0, 0.35))

    sound = mix(0.26, (tap(0.9, 1300), 0.0, 1.0), (tap(0.75, 1100), 0.1, 0.6))
    return fade(highpass(sound, 150))


# (ファイル名, 作り方, ピーク dBFS（ループは None＝RMS でそろえる）, 鳴らす所)
# 注意：ユーザーが聞いて「良い」を出した WAV（out/se_candidates/）が正本。CATALOG に移して作り直してはいけない
# （乱数の種はファイル名から、大きさのそろえ方も音ごとに違うので、作り直すと別の音になる）。
# ゲームに入れるときは、下の PROMOTED に 1 行足して `--promote`（WAV をそのまま OGG にして、一覧に足す）。手順は se_plan.md。
CANDIDATE_LIST = [
    ("umbrella_rain_a", lambda m, rng: umbrella_rain(m, rng, heavy=False), None, "傘に当たる雨（ループ）：細かい粒が多い"),
    ("umbrella_rain_b", lambda m, rng: umbrella_rain(m, rng, heavy=True), None, "傘に当たる雨（ループ）：粒が大きく、しずくと膜の低い鳴りつき"),
    ("lantern_place", lantern_place, -12, "ランタン立てを石畳に置く"),
    ("shadow_notice", shadow_notice, -18, "影がルリに気づいて、こちらを向く"),
    ("shadow_cornered", shadow_cornered, -11, "影を追いつめた"),
    ("exit_blocked", exit_blocked, -14, "抜け道がふさがった"),
    ("chase_retry", chase_retry, -13, "やり直し（全部最初に戻る）"),
    ("place_denied", place_denied, -15, "置けない所で F"),
]
UMBRELLA_RMS_DB = -36.0  # 傘の雨のループの平均の大きさ（環境音の雨 ambient_rain より少し小さく、上に重ねる）


def write_wav16(path, x):
    """16 bit の WAV（モノラルかステレオ）。blue_song が無くても書けるように、標準の wave で。"""
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1 if x.ndim == 1 else x.shape[1])
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())


def build_candidates():
    """試聴用の候補を Tools/Music/out/se_candidates/ に WAV で書く。Assets と se_manifest.json には触らない。"""
    os.makedirs(CANDIDATES, exist_ok=True)
    m = Materials()
    m.rain_stereo = load_stereo("rain_mike_koenig.ogg")
    promoted = {entry[0] for entry in PROMOTED}
    for name, make, peak_db, title in CANDIDATE_LIST:
        if name in promoted and os.path.exists(os.path.join(CANDIDATES, f"{name}.wav")):
            print(f"{name:18s} ゲームに入れた正本なので、書き直さない")
            continue
        rng = np.random.default_rng(sum(map(ord, name)) * 7919)
        sound = make(m, rng)
        if peak_db is None:
            sound = sound * (10 ** (UMBRELLA_RMS_DB / 20.0) / (np.sqrt(np.mean(sound ** 2)) + 1e-12))
        else:
            sound = peak_to(sound, peak_db)
        write_wav16(os.path.join(CANDIDATES, f"{name}.wav"), sound)
        print(f"{name:18s} {len(sound) / RATE:5.2f} 秒  {title}")


# ユーザーの「良い」が出て、ゲームに入れた候補。WAV（正本）をそのまま OGG にする（作り直さない・大きさも変えない）。
# (候補の WAV の名前, ゲームでのグループ名, Assets/006_Audio/SE/ の中のフォルダ, くり返し再生か, 説明)
# 例：("umbrella_rain_a", "umbrella_rain", "umbrella", True, "傘に当たる雨（傘をさして屋根の外にいる間くり返す）")
PROMOTED = []


def promote_entry(candidate, name, group, loop, title, out_dir=OUT):
    """候補の WAV を、音を一切変えずに out_dir/<group>/<name>.ogg にし、se_manifest.json の 1 項目を返す。"""
    wav = os.path.join(CANDIDATES, f"{candidate}.wav")
    with wave.open(wav, "rb") as w:
        frames = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    peak_db = round(20 * math.log10(max(1, int(np.max(np.abs(frames)))) / 32767), 1)
    path = os.path.join(out_dir, group, f"{name}.ogg")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # blue_song.encode と同じ設定（ほかの効果音と同じ Vorbis q6）
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "6", path], check=True)
    return {"name": name, "title": title, "files": [f"{group}/{name}.ogg"], "loop": loop,
            "randomOrder": False, "peakDb": peak_db}


def promote(out_dir=OUT):
    """PROMOTED の候補を OGG にして、se_manifest.json の同じ名前の項目を入れかえる（無ければ足す）。ほかの項目はそのまま。"""
    manifest_path = os.path.join(out_dir, "se_manifest.json")
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
    for entry in PROMOTED:
        group = promote_entry(*entry, out_dir=out_dir)
        manifest["groups"] = [g for g in manifest["groups"] if g["name"] != group["name"]] + [group]
        print(f"{group['name']:16s} ← out/se_candidates/{entry[0]}.wav  ピーク {group['peakDb']} dB")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")


# ---------------------------------------------------------------- UI（uisfx dreamy、CC0）

UI_CUES = {
    "decide": ("select.ogg", "決定"),
    "cancel": ("cancel.ogg", "キャンセル"),
    "text_blip": ("typing.ogg", "会話の文字送り"),
    "menu_open": ("open.ogg", "メニューを開く"),
    "menu_close": ("close.ogg", "メニューを閉じる"),
    "cursor": ("focus.ogg", "カーソル移動"),
    "journal_add": ("notification.ogg", "ことば帳に言葉が増えた"),
}


def ui(name):
    return trim_tail(load(os.path.join("uisfx_dreamy", name)))


# ---------------------------------------------------------------- 一覧と書き出し

# (種類, 名前, 作り方, パターン数, ピーク dBFS, くり返し再生か, 説明)
CATALOG = [
    ("footsteps", "step_stone", step_stone, VARIATIONS, -18, False, "足音：石畳・アスファルト"),
    ("footsteps", "step_wet", step_wet, VARIATIONS, -18, False, "足音：濡れた路面・水たまり"),
    ("footsteps", "step_wood", step_wood, VARIATIONS, -18, False, "足音：木の床"),
    ("lantern", "lantern_hang", lantern_hang, 3, -12, False, "ランタンをフックに掛ける"),
    ("lantern", "lantern_take", lantern_take, 3, -12, False, "ランタンをフックから外す"),
    ("light", "light_on", light_on, 2, -12, False, "街灯をつける（カチッ＋ジジッ）"),
    ("light", "light_off", light_off, 2, -12, False, "街灯を消す"),
    ("shadow", "shadow_presence", shadow_presence, 1, -24, True, "影の気配（近くにいる間くり返す）"),
    ("shadow", "shadow_escape", shadow_escape, 3, -10, False, "影がすっと逃げる"),
    ("shadow", "shadow_capture", shadow_capture, 1, -8, False, "影を捕まえた"),
]
UI_LEVELS = {"text_blip": -20, "cursor": -16}


def main():
    os.makedirs(PREVIEW, exist_ok=True)
    m = Materials()
    manifest = {"groups": []}
    preview = []

    with tempfile.TemporaryDirectory() as tmp:
        def export(group, name, sound):
            path = os.path.join(OUT, group, f"{name}.ogg")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            wav = os.path.join(tmp, "x.wav")
            write_wav(wav, sound)
            encode(wav, path)
            return f"{group}/{name}.ogg"

        for group, name, make, count, peak_db, loop, title in CATALOG:
            rng = np.random.default_rng(sum(map(ord, name)) * 7919)
            files, sounds = [], []
            for i in range(count):
                sound = peak_to(make(m, rng), peak_db)
                sounds.append(sound)
                files.append(export(group, f"{name}_{i}" if count > 1 else name, sound))
            manifest["groups"].append({"name": name, "title": title, "files": files, "loop": loop,
                                       "randomOrder": count > 1, "peakDb": peak_db})
            print(f"{name:16s} {count} パターン  {title}")
            preview.append((name, sounds, group == "footsteps"))

        ui_sounds = []
        for name, (file, title) in UI_CUES.items():
            sound = peak_to(ui(file), UI_LEVELS.get(name, -12))
            manifest["groups"].append({"name": name, "title": title, "files": [export("ui", name, sound)], "loop": False,
                                       "randomOrder": False, "peakDb": UI_LEVELS.get(name, -12)})
            ui_sounds.append(sound)
            print(f"{name:16s} 1 パターン  {title}")

        for entry in PROMOTED:  # ゲームに入れた候補は、作り直さずに WAV（正本）から
            manifest["groups"].append(promote_entry(*entry))
            print(f"{entry[1]:16s} 1 パターン  {entry[4]}（out/se_candidates/{entry[0]}.wav から）")

        with open(os.path.join(OUT, "se_manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
            f.write("\n")

        write_previews(tmp, m, preview, ui_sounds)


def write_previews(tmp, m, preview, ui_sounds):
    """試聴用：① 全部を順番に（足音は 8 歩ずつ歩く速さで） ② 雨の夜の場面の中で鳴らした例。"""
    def as_stereo(x):
        return x if x.ndim == 2 else stereo(x)

    gap = np.zeros((seconds(0.7), 2))
    pieces = []
    for name, sounds, is_step in preview:
        if is_step:
            walk = np.zeros((seconds(0.48 * 8 + 0.3), 2))
            for k in range(8):
                s = as_stereo(sounds[k % len(sounds)])
                at = seconds(0.48 * k)
                walk[at:at + len(s)] += s[: len(walk) - at]
            pieces += [walk, gap]
        else:
            for s in sounds[:2]:
                s = as_stereo(s if name != "shadow_presence" else np.tile(s, 2))
                pieces += [s, gap]
    for s in ui_sounds:
        pieces += [as_stereo(s), gap]
    write_wav(os.path.join(tmp, "all.wav"), np.concatenate(pieces))
    encode(os.path.join(tmp, "all.wav"), os.path.join(PREVIEW, "se_all.mp3"), mp3_kbps=160)

    # 雨の夜：濡れた路面を歩き、ランタンを掛け、影が逃げ、捕まえる
    raw = subprocess.run([FFMPEG, "-loglevel", "error", "-i", os.path.join(ROOT, "Assets", "006_Audio", "Ambient", "ambient_rain.ogg"),
                          "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"], check=True, capture_output=True).stdout
    rain = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)[: seconds(14)]
    scene = rain.copy()
    steps = dict((n, s) for n, s, _ in preview)

    def put(sound, at, pan=0.0):
        s = as_stereo(sound) if sound.ndim == 2 else stereo(sound, pan)
        a = seconds(at)
        scene[a:a + len(s)] += s[: len(scene) - a]

    for k in range(10):
        put(steps["step_wet"][k % VARIATIONS], 0.5 + 0.5 * k, pan=0.05 * (-1) ** k)
    put(steps["lantern_hang"][0], 5.6)
    put(np.tile(steps["shadow_presence"][0], 1), 6.3, pan=0.4)
    put(steps["shadow_escape"][0], 7.6)
    for k in range(6):
        put(steps["step_stone"][k], 8.2 + 0.32 * k)
    put(steps["shadow_capture"][0], 10.3)
    put(ui_sounds[6], 12.2)
    scene[-seconds(1.0):] *= np.linspace(1, 0, seconds(1.0))[:, None] ** 2
    write_wav(os.path.join(tmp, "scene.wav"), scene)
    encode(os.path.join(tmp, "scene.wav"), os.path.join(PREVIEW, "se_demo_rain_night.mp3"), mp3_kbps=160)


if __name__ == "__main__":
    if "--candidates" in sys.argv:
        build_candidates()
    elif "--promote" in sys.argv:
        promote()
    else:
        main()
