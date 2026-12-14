"""scipy が入っていない所（いまのローカル環境）で sfx.py を動かすための、scipy.signal の butter・sosfilt の代わり。

scipy と同じ作り方（アナログのバターワース → 双一次変換）で係数を出し、同じ形（直接形 II 転置）でかける。
結果は scipy と小数のまるめの差しか違わない。scipy があるときは sfx.py は scipy を使う。
"""

import math

import numpy as np


def butter(order, wn, btype="low", fs=2.0, output="sos"):
    """scipy.signal.butter(order, wn, btype, fs=fs, output="sos") と同じ係数（2 次の区間の並び）を返す。"""
    assert output == "sos"
    wn = np.atleast_1d(np.asarray(wn, dtype=float)) / (fs / 2.0)
    warped = 4.0 * np.tan(math.pi * wn / 2.0)  # 双一次変換の前のゆがめ（fs = 2 にそろえた所で）
    poles = -np.exp(1j * math.pi * np.arange(-order + 1, order, 2) / (2 * order))
    zeros = np.array([], dtype=complex)
    gain = 1.0
    if btype in ("low", "lowpass"):
        wo = warped[0]
        poles, gain = poles * wo, gain * wo ** order
    elif btype in ("high", "highpass"):
        wo = warped[0]
        gain = gain * np.real(1.0 / np.prod(-poles))
        poles = wo / poles
        zeros = np.zeros(order, dtype=complex)
    elif btype in ("band", "bandpass"):
        bw = warped[1] - warped[0]
        wo = math.sqrt(warped[0] * warped[1])
        p = poles * bw / 2.0
        root = np.sqrt(p * p - wo * wo)
        poles = np.concatenate([p + root, p - root])
        zeros = np.zeros(order, dtype=complex)
        gain = gain * bw ** order
    else:
        raise ValueError(btype)

    # 双一次変換
    degree = len(poles) - len(zeros)
    gain = gain * np.real(np.prod(4.0 - zeros) / np.prod(4.0 - poles))
    zeros_z = np.concatenate([(4.0 + zeros) / (4.0 - zeros), -np.ones(degree)])
    poles_z = (4.0 + poles) / (4.0 - poles)
    return _to_sos(zeros_z, poles_z, gain)


def _to_sos(zeros, poles, gain):
    """極を共役の組にして 2 次の区間に分ける。零点は +1 と −1 だけ（バターワースなので）を組に配る。"""
    upper = sorted([p for p in poles if p.imag > 1e-12], key=lambda p: abs(p))
    reals = sorted([p.real for p in poles if abs(p.imag) <= 1e-12])
    pairs = [(p, np.conj(p)) for p in upper]
    while reals:
        a = reals.pop(0)
        b = reals.pop(0) if reals else 0.0
        pairs.append((complex(a), complex(b)))
    plus = [z for z in zeros if z.real > 0]
    minus = [z for z in zeros if z.real <= 0]
    sos = []
    for p1, p2 in pairs:
        zs = []
        for _ in range(2):
            if minus and (len(minus) >= len(plus) or not plus):
                zs.append(minus.pop())
            elif plus:
                zs.append(plus.pop())
        b = np.real(np.poly(zs)) if zs else np.array([1.0])
        b = np.concatenate([b, np.zeros(3 - len(b))])
        a = np.real(np.poly([p1, p2])) if p2 != 0 else np.concatenate([np.real(np.poly([p1])), [0.0]])
        sos.append(np.concatenate([b, a]))
    sos = np.array(sos)
    sos[0, :3] *= gain
    return sos


def sosfilt(sos, x):
    """scipy.signal.sosfilt と同じ（初期状態 0、直接形 II 転置）。1 次元の音だけ。"""
    y = np.asarray(x, dtype=float)
    for b0, b1, b2, _, a1, a2 in np.asarray(sos, dtype=float):
        out = np.empty_like(y)
        z1 = z2 = 0.0
        for i, v in enumerate(y.tolist()):
            o = b0 * v + z1
            z1 = b1 * v - a1 * o + z2
            z2 = b2 * v - a2 * o
            out[i] = o
        y = out
    return y
