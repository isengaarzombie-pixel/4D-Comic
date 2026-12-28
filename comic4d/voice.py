"""Sprechtexte fuer ElevenLabs ausgeben, Ergebnisse laden und auf Szenen schneiden."""
import glob, json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np, soundfile as sf
from .core import SR, decode, norm, silences, strip_tags


def items(P):
    """work/items.json: alles, was ueber den ElevenLabs-MCP erzeugt werden muss."""
    G = {}
    for it in P.voice_items():
        G.setdefault(it["who"], []).append(it)
    out = {"voice": [], "sfx": [], "music": []}
    for who, L in G.items():
        v = P.d["voices"][who]
        for i in range(0, len(L), 18):   # hoechstens 18 je Liste, sonst fehlen Ergebnisse in der Statusabfrage
            out["voice"].append(dict(who=who, name=v.get("name", who), voice_id=v.get("voice_id"),
                                     items=[{"text": x["text"]} for x in L[i:i + 18]]))
    da = 0
    for kind in ("sfx", "beds"):
        for k, v in P.d.get(kind, {}).items():
            if os.path.exists(P.path(kind, k + ".mp3")):     # aus der Bibliothek oder schon geladen
                da += 1
                continue
            out["sfx"].append(dict(name=k, kind=kind, prompt=v["prompt"], seconds=v.get("seconds", 22 if kind == "beds" else 4)))
    for i, m in enumerate(P.d.get("music", [])):
        if os.path.exists(P.path("music", f"act{i + 1}.mp3")):
            da += 1
            continue
        out["music"].append(dict(name=f"act{i + 1}", prompt=m["prompt"], seconds=m.get("seconds", 150)))
    P.save("items.json", out)
    chars = sum(len(x["text"]) for v in out["voice"] for x in v["items"])
    print(f"{sum(len(v['items']) for v in out['voice'])} Sprachaufnahmen ({chars} Zeichen), "
          f"{len(out['sfx'])} Geraeusche und Atmos, {len(out['music'])} Musikstuecke -> work/items.json"
          + (f" ({da} Klaenge schon vorhanden, werden nicht neu erzeugt)" if da else ""))


def fetch(P, files):
    """Gespeicherte Statusantworten des MCP lesen und alle Audiodateien am Prompt erkennen."""
    want = {}
    for it in P.voice_items():
        want[norm(it["text"])[:110]] = P.out("audio", "raw", it["file"] + ".mp3")
    for kind in ("sfx", "beds"):
        for k, v in P.d.get(kind, {}).items():
            want[norm(v["prompt"])[:110]] = P.out(kind, k + ".mp3")
    for i, m in enumerate(P.d.get("music", [])):
        want[norm(m["prompt"])[:110]] = P.out("music", f"act{i + 1}.mp3")
    wp = P.path("work", "words.json")
    words = P.load("words.json") if os.path.exists(wp) else {}
    jobs = {}
    for f in files:
        with open(f, encoding="utf-8") as h:
            d = json.load(h)
        links = {x["generation_id"]: x["download_url"] for x in d.get("generation_links", [])}
        gens = [(g.get("id") or g.get("generation_id"), g.get("prompt"), g.get("full_res_url")) for g in d.get("generations", [])]
        for m in d.get("media", []):
            gens.append((m["generation_id"], m.get("prompt"), m.get("master_url") or m.get("url")))
            t = want.get(norm(m.get("prompt"))[:110])
            if t and m.get("words"):
                words[os.path.basename(t)[:-4]] = m["words"]
        for gid, prompt, url in gens:
            t = want.get(norm(prompt)[:110])
            if t and (links.get(gid) or url):
                jobs[t] = links.get(gid) or url
    P.save("words.json", words)

    def get(a):
        return a[0], subprocess.run(["curl", "-sfL", "-m", "120", "-o", a[0], a[1]]).returncode
    with ThreadPoolExecutor(6) as ex:
        bad = [p for p, r in ex.map(get, jobs.items()) if r]
    miss = [os.path.relpath(t, P.root) for t in want.values() if not os.path.exists(t)]
    print(f"{len(jobs) - len(bad)} Dateien geladen, fehlgeschlagen: {bad or 'keine'}")
    print("noch offen:", miss or "nichts")


def spoken(words):
    """Regieanweisungen in eckigen Klammern aus der Wortliste entfernen."""
    out, tag = [], False
    for w in words:
        if w.get("type", "word") != "word":
            continue
        t = w["text"]
        if "[" in t:
            tag = True
        if not tag and re.search(r"\w", t):
            out.append(w)
        if "]" in t:
            tag = False
    return out


def cap_pauses(y, mx):
    """Lange Sprechpausen auf mx Sekunden kuerzen: macht die Erzaehlung fluessig."""
    R, a, b = silences(y)
    parts, cuts, p = [], [], 0
    for r in R:
        if r[0] <= a or r[1] >= b or r[1] - r[0] <= mx:
            continue
        k, m = r[1] - r[0] - mx, (r[0] + r[1]) / 2
        i0, i1 = int((m - k / 2) * SR), int((m + k / 2) * SR)
        cuts.append((i0 / SR, (i1 - i0) / SR))
        parts.append(y[p:i0].copy())
        p = i1
    parts.append(y[p:].copy())
    n = int(.02 * SR)
    for j, s in enumerate(parts):
        if j:
            s[:n] *= np.linspace(0, 1, len(s[:n]))
        if j < len(parts) - 1:
            s[-n:] *= np.linspace(1, 0, len(s[-n:]))
    return np.concatenate(parts), cuts


def boundaries(paras, R, s0, s1, ws):
    """Grenzen zwischen den Absaetzen eines Takes auf echte Sprechpausen legen."""
    n = len(paras) - 1
    if n == 0:
        return [], True
    counts = [len([t for t in p.split() if re.search(r"\w", t)]) for p in paras]
    exact = bool(ws) and len(ws) == sum(counts)
    if exact:
        c, exp = 0, []
        for k in counts[:-1]:
            c += k
            exp.append((ws[c - 1]["end"] + ws[c]["start"]) / 2)
    else:
        size = [len(p) + 12 * len(re.findall("[.!?:…]", p)) for p in paras]
        exp = list(s0 + (s1 - s0) * np.cumsum(size)[:-1] / sum(size))
    if len(R) < n:
        raise SystemExit("Zu wenige Sprechpausen im Take: Aufnahme neu erzeugen oder Take teilen")
    bonus = .3 if exact else 1.6
    cost = [[abs((r[0] + r[1]) / 2 - exp[j]) - bonus * (r[1] - r[0]) for r in R] for j in range(n)]
    D, back = [cost[0]], []
    for j in range(1, n):
        row, bk = [], []
        for r in range(len(R)):
            if r == 0:
                row.append(1e9)
                bk.append(0)
                continue
            b = min(range(r), key=lambda q: D[-1][q])
            row.append(D[-1][b] + cost[j][r])
            bk.append(b)
        D.append(row)
        back.append(bk)
    r = min(range(len(R)), key=lambda q: D[-1][q])
    cut = [r]
    for bk in reversed(back):
        r = bk[r]
        cut.insert(0, r)
    return cut, exact


def cut(P):
    words = P.load("words.json") if os.path.exists(P.path("work", "words.json")) else {}
    mx = P.d.get("pace", {}).get("max_pause", .68)
    seg, wt = {}, {}
    for it in P.voice_items():
        src = P.path("audio", "raw", it["file"] + ".mp3")
        if not os.path.exists(src):
            src = src[:-4] + ".wav"
        if it["file"] == "short_end" and not os.path.exists(src):
            print("Hinweis: der Schlusssatz der Shorts (short_end) ist noch nicht vertont")
            continue
        a = decode(src)
        R, s0, s1 = silences(a)
        ws = spoken(words.get(it["file"], []))
        if it["who"] != P.narrator or it["file"] == "short_end":
            y = a[int(max(0, s0 - .05) * SR):int((s1 + .12) * SR)]
            k = it["keys"][0]
            sf.write(P.out("audio", "seg", k + ".wav"), y, SR)
            seg[k] = len(y) / SR
            wt[k] = [(w["text"], round(max(w["start"], w["end"] - .45) - max(0, s0 - .05), 2)) for w in ws]
            continue
        paras = strip_tags(it["text"]).split("\n\n")
        R = [r for r in R if r[0] > s0 and r[1] < s1]
        fixed = P.d.get("take_cuts", {}).get(it["file"])        # Handkorrektur: Sekunden im Take
        if fixed:
            if len(fixed) != len(paras) - 1:
                raise SystemExit(f"take_cuts {it['file']}: {len(paras) - 1} Werte erwartet")
            cutp, exact = [min(range(len(R)), key=lambda q: abs(sum(R[q]) / 2 - t)) for t in fixed], True
        else:
            cutp, exact = boundaries(paras, R, s0, s1, ws)
        st = [s0] + [R[c][1] for c in cutp]
        en = [R[c][0] for c in cutp] + [s1]
        info = []
        for j, k in enumerate(it["keys"]):
            sid = int(k.split("_")[0])
            t0 = max(0, st[j] - .06)
            y, cuts = cap_pauses(a[int(t0 * SR):int((en[j] + .14) * SR)], P.by_id[sid].get("max_pause", mx))
            sf.write(P.out("audio", "seg", k + ".wav"), y, SR)
            seg[k] = len(y) / SR
            wt[k] = []
            for w in ws:
                if st[j] - .1 <= w["end"] - .05 <= en[j] + .1:
                    r = max(w["start"], w["end"] - .45) - t0
                    wt[k].append((w["text"], round(r - sum(c for q, c in cuts if q < r), 2)))
            info.append(f"{k}:{len(paras[j]) / max(.1, en[j] - st[j]):.0f}")
        print(it["file"], "wortgenau" if exact else "GESCHAETZT, bitte pruefen", "Zeichen/s", " ".join(info))
    P.save("seg.json", seg)
    P.save("word_times.json", wt)
    print(f"{len(seg)} Sprechzeilen, {sum(seg.values()):.0f} s Sprache")
