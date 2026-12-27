"""Tonmischung: Stimme, Geraeusche, Atmo, Musik. Danach Mastering auf YouTube-Lautheit."""
import os, subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt
from .core import SR, decode

db = lambda x: 10 ** (x / 20)
rms = lambda x: np.sqrt((x.astype(np.float64) ** 2).mean() + 1e-18)
lev = lambda x: round(20 * np.log10(rms(x)), 1) if len(x) else -99.
rs = np.random.RandomState(5)


def movavg(x, n):
    c = np.cumsum(np.pad(x.astype(np.float64), (n // 2 + 1, n - n // 2 - 1)))
    return np.maximum(c[n:] - c[:-n], 0) / n


def flt(x, kind, f, o=2):
    return sosfilt(butter(o, f, kind, fs=SR, output="sos"), x, axis=0).astype(np.float32)


def impulse(sec, lp):
    n = int(sec * SR)
    x = rs.randn(n, 2) * np.exp(-6.9 * np.arange(n) / n)[:, None]
    x = flt(flt(x, "low", lp), "high", 180)
    return x / np.sqrt((x ** 2).sum(0))


def stereo(x):
    return np.stack([x, x], 1) if x.ndim == 1 else x


def reverb(x, I, wet):
    x = stereo(x)
    y = np.stack([fftconvolve(x[:, c], I[:, c]) for c in (0, 1)], 1) * wet
    y[:len(x)] += x
    return y.astype(np.float32)


def fade(x, a, b):
    n = min(int(a * SR), len(x) // 3)
    x[:n] *= np.linspace(0, 1, n)[:, None]
    n = min(int(b * SR), len(x) // 3)
    if n:
        x[-n:] *= np.linspace(1, 0, n)[:, None]
    return x


def loop(x, need, xf=4 * SR, skip=0):
    """Nahtlos verlaengern."""
    xf = min(xf, len(x) // 4)
    w = np.linspace(0, 1, xf)[:, None]
    while len(x) < need:
        y = x[skip if skip < len(x) // 2 else 0:]
        x = np.concatenate([x[:-xf], x[-xf:] * np.sqrt(1 - w) + y[:xf] * np.sqrt(w), y[xf:]]).astype(np.float32)
    return x


def mix(P):
    S, D = P.load("schedule.json"), P.d
    T, pan = S["T"], S["pan"]
    N = int(T * SR)
    line = {f"{s['id']}_{j}": l for s in P.scenes for j, l in enumerate(s["lines"])}
    HALL, ROOM = impulse(2.6, 3200), impulse(.9, 2600)

    def add(bus, x, t, g=1.):
        i = int(t * SR)
        x = x[max(0, -i):]
        i = max(0, i)
        n = min(len(x), len(bus) - i)
        if n > 0:
            bus[i:i + n] += x[:n] * g

    def curve(spans, attack, release):       # weiche 0..1-Huellkurve, 100 Werte je Sekunde
        n = int(T * 100) + 2
        c, o, v = np.zeros(n), np.empty(n, np.float32), 0.
        for a, b in spans:
            c[max(0, int(a * 100)):max(0, int(b * 100))] = 1
        for i in range(n):
            v += (c[i] - v) * (1 - np.exp(-.01 / (attack if c[i] > v else release)))
            o[i] = v
        return o
    up = lambda c: np.interp(np.arange(N) / SR, np.arange(len(c)) / 100, c).astype(np.float32)[:, None]

    # ---- Stimmen
    voice, spans = np.zeros((N, 2), np.float32), []
    for p in pan:
        for key, t, _ in p["lines"]:
            x, _ = sf.read(P.path("audio", "seg", key + ".wav"), dtype="float32")
            spans.append((t, t + len(x) / SR))
            e = np.sqrt(movavg(x ** 2, 2400))
            x = flt(x * db(-20) / rms(e[e > e.max() * .12]), "high", 75)
            x, g, fx = np.tanh(x / .55) * .55, 1., line[key].get("effect")
            if fx == "phone":                # Telefon, Tonband, Radio
                x = flt(flt(x, "high", 330, 3), "low", 3300, 3)
                x = np.tanh(x * 3.2) / 3.2 * 1.5 + rs.randn(len(x)).astype(np.float32) * .0011
                g = .95
            elif fx == "creature":
                s = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af",
                                    "asetrate=34600,aresample=48000,atempo=1.3873", "-f", "f32le", "-"],
                                   input=x.astype(np.float32).tobytes(), capture_output=True).stdout
                s = np.frombuffer(s, np.float32)
                n = min(len(s), len(x))
                x[:n] = x[:n] * .82 + s[:n] * .55
                x = reverb(x, HALL, .16)
            elif fx == "wall":               # hinter Wand oder Tuer
                x, g = reverb(flt(x, "low", 1900), ROOM, .30), 1.15
            elif fx == "room":
                x = reverb(x, ROOM, .07)
            elif fx == "scream":
                x, g = reverb(x, HALL, .14), 1.4
            add(voice, stereo(x), t, g * db(line[key].get("gain", 0)))
    talk = [(a - .12, b + .1) for a, b in spans]
    quiet = [(0, S.get("intro", 5.))] + [(p["lines"][-1][2] + .1, p["end"]) for p in pan if p["lines"] and p["end"] - p["lines"][-1][2] > 1.6]
    duck, sil = curve(talk, .10, .55), curve(quiet, .5, .4)
    mute = curve([m for p in pan for m in p["mute"]], .12, .9)

    # ---- Geraeusche
    fxb, cache, log = np.zeros((N, 2), np.float32), {}, []
    find = lambda kind, k: next((P.path(kind, k + e) for e in (".mp3", ".wav") if os.path.exists(P.path(kind, k + e))), None)
    for p in pan:
        for clip, t, a, b, gain in p["sfx"]:
            opt = D["sfx"][clip]
            if clip not in cache:
                x = flt(decode(find("sfx", clip), 2), "high", 28 if opt.get("deep") else 55)
                pk = np.sqrt(movavg((x ** 2).mean(1), 3840)).max() + 1e-9
                cache[clip] = x * min(db(-16) / pk, db(27))
            x = fade(cache[clip][int(a * SR):int(b * SR)].copy(), .006, .25)
            if opt.get("reverb"):
                x = reverb(x, HALL, .16)
            free = any(u - .4 <= t + .45 <= v for u, v in quiet)
            g = db(gain + opt.get("boost", 0) + (2.5 if free else 0))
            x = np.tanh(x / .8) * .8 * g
            add(fxb, x, t)
            log.append((clip, t, x))

    # ---- Atmo
    bed, BB = np.zeros((N, 2), np.float32), []
    for p in pan:
        if not BB or BB[-1][0] != p["bed"]:
            BB.append((p["bed"], p["t"] if BB else 0.))
    BB.append((None, T))
    for (k, t), (_, e) in zip(BB, BB[1:]):
        f = k and find("beds", k)
        if not f:
            continue
        if ("bed", k) not in cache:
            x = flt(decode(f, 2), "high", 45)
            cache["bed", k] = np.clip(x * db(D["beds"][k].get("level", -36)) / rms(x), -.25, .25)
        L = int((e - t + .8) * SR)
        add(bed, fade(loop(cache["bed", k], L, int(.8 * SR))[:L].copy(), .6, .8), t - .3)
    bed *= up(db(-3. * duck + 3.5 * sil))

    # ---- Musik: ein Stueck je Akt
    mus, A = np.zeros((N, 2), np.float32), [0] + [p["t"] for p in pan if p["act"]] + [T]
    have = [f for f in (find("music", f"act{i + 1}") for i in range(len(D.get("music", [])))) if f]
    for k in range(len(A) - 1):
        if not have:
            break
        x, need = decode(have[min(k, len(have) - 1)], 2), int((A[k + 1] - A[k] + 2.) * SR)
        x = loop(x[:-3 * SR] if len(x) < need and len(x) > 20 * SR else x, need, skip=8 * SR)[:need].copy()
        n = len(x) // SR                      # langsame Lautheitskorrektur gegen Loecher und Spitzen
        if n > 14:
            l = 20 * np.log10(np.maximum([rms(x[i * SR:(i + 1) * SR]) for i in range(n)], db(-46)))
            l = np.convolve(np.pad(l, 6, "edge"), np.ones(13) / 13, "valid")
            g = np.clip((-20 - l) * .72, -14, 15)
            x *= db(np.interp(np.arange(len(x)) / SR, np.arange(n) + .5, g)).astype(np.float32)[:, None]
        add(mus, fade(x, .8 if k == 0 else 2.5, 3.), A[k] - (0 if k == 0 else 1.))
    mus -= flt(flt(mus, "high", 1200, 1), "low", 4200, 1) * (up(duck) * .32)          # Platz fuer die Stimme
    e = np.sqrt((fxb[:N // 480 * 480].reshape(-1, 480, 2) ** 2).mean((1, 2)))
    hits = curve([(i / 100 - .15, i / 100 + .15) for i in np.where(e > db(-27))[0][::6]], .06, .45)
    mus *= up(db(-9. - 7. * duck + 1.5 * sil - 24. * mute - 6.5 * hits + D.get("music_gain", 0)))

    M = (voice + .95 * fxb + bed + mus) * .7
    fade(M, *S.get("fade", (.4, 1.6)))
    sf.write(P.out("work", "mix.wav"), M, SR, subtype="FLOAT")
    d = up(duck)[:, 0] > .8
    print("unter Sprache: Stimme", lev(voice[d]), "Musik", lev(mus[d]), "Geraeusche", lev(fxb[d]), "Atmo", lev(bed[d]), "dB")
    weak = []
    for clip, t, x in log:                    # Geraeusche, die im Rest untergehen
        e = movavg((x ** 2).mean(1), 9600)
        i = int(t * SR) + int(e.argmax())
        lo, hi = max(0, i - 4800), i + 4800
        if lo >= len(M) - 480:
            continue
        own = np.zeros((hi - lo, 2), np.float32)
        s0 = lo - int(t * SR)
        seg = x[max(0, s0):s0 + hi - lo]
        own[max(0, -s0):max(0, -s0) + len(seg)] = seg
        r = M[lo:hi] / .7 - own[:len(M[lo:hi])] * .95
        v = 20 * np.log10(np.sqrt(e.max()) / rms(r))
        if v < -9:
            weak.append(f"{clip} bei {t:.1f}s ({v:.0f} dB)")
    print("kaum hoerbar:", ", ".join(weak) or "nichts")
    master(P)


def measure(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr.split("Summary:")[-1]
    num = lambda k: float(r.split(k)[1].split()[0])
    return num("I:"), num("Peak:")


def master(P):
    """-14 LUFS. Der Limiter wird nachgezogen, bis auch die AAC-Datei unter -1 dBTP bleibt."""
    src, pre, out = P.path("work", "mix.wav"), P.out("work", "pre.wav"), P.out("work", "master.m4a")
    ff = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
    ff("-i", src, "-af", "highpass=f=28,acompressor=threshold=-17dB:ratio=1.7:attack=15:release=220:makeup=1",
       "-ar", str(SR), "-c:a", "pcm_f32le", pre)
    gain, limit = -14. - measure(pre)[0] + .5, .76
    for _ in range(6):
        ff("-i", pre, "-af", f"volume={gain:.2f}dB,aresample=192000,alimiter=limit={limit}:attack=3:release=80:level=false,"
           f"aresample={SR}", "-c:a", "aac", "-b:a", "320k", out)
        I, pk = measure(out)
        if pk <= -1. and abs(I + 14) < .6:
            break
        if pk > -1.:
            limit = round(limit - .06, 2)
        gain += -14 - I
    print(f"Master: {I:.1f} LUFS, Spitze {pk:.1f} dBTP")
