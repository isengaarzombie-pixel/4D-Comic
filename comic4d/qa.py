"""Abnahme des fertigen Videos."""
import json, os, re, subprocess
from .mix import measure


def run(P):
    v, bad = P.path("out", P.d["slug"] + ".mp4"), []
    S = P.load("schedule.json")
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", v],
                                   capture_output=True, text=True, check=True).stdout)
    kinds = [s["codec_type"] for s in pr["streams"]]
    vs = next(s for s in pr["streams"] if s["codec_type"] == "video")

    def test(name, ok, info=""):
        print("ok    " if ok else "FEHLER", name, info)
        if not ok:
            bad.append(name)
    test("1920x1080, 30 Bilder/s", (vs["width"], vs["height"], vs["r_frame_rate"]) == (1920, 1080, "30/1"))
    test("Ton vorhanden", "audio" in kinds)
    test("keine Untertitelspur", "subtitle" not in kinds)
    side = [f for f in os.listdir(P.path("out")) if f.endswith((".srt", ".vtt", ".ass"))]
    test("keine Untertiteldatei", not side, str(side or ""))
    dur = float(pr["format"]["duration"])
    test("Laenge passt zum Zeitplan", abs(dur - S["T"]) < .3, f"{dur:.1f} s")
    I, pk = measure(v)
    test("Lautheit um -14 LUFS", abs(I + 14) <= 1, f"{I:.1f}")
    test("Spitze unter -1 dBTP", pk <= -1, f"{pk:.1f}")
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", v, "-an", "-vf", "scale=480:-1,blackdetect=d=0.4:pix_th=0.05",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    end = S["pan"][-1]["end"]
    blk = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)]
    blk = [b for b in blk if b[0] > 1 and not end - .5 < b[0] < end + 2.5 and b[1] < dur - .2]
    test("keine schwarzen Stellen", not blk, str(blk or ""))
    test("alle Bilder vorhanden", all(P.image(s["id"]) for s in P.scenes))
    print("Jetzt noch ansehen: work/sheets und ein paar Einzelbilder. Den Ton hoert am Ende ein Mensch ab.")
    if bad:
        raise SystemExit(1)
