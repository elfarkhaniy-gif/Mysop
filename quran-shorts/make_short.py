"""Make a vertical Quran Short (1080x1920) from verified text + a reciter's per-ayah audio.

Text:  api.alquran.cloud (Tanzil Uthmani edition) - never typed by hand.
Audio: everyayah.com per-ayah MP3s, so each verse is shown exactly while it is recited.

usage: python3 make_short.py SURAH FROM TO [--reciter alafasy] [--handle @channel] [--out file.mp4]
       python3 make_short.py --demo        (layout test with placeholder text, no network)
"""
import argparse, json, os, re, subprocess, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONTS = HERE / "fonts"
W, H, FPS = 1080, 1920, 30
BG = ""
S = 1  # output scale: 2 = 4K (2160x3840)

RECITERS = {  # key: (everyayah folder, Arabic name)
    "alafasy": ("Alafasy_128kbps", "مشاري راشد العفاسي"),
    "ghamdi": ("Ghamadi_40kbps", "سعد الغامدي"),
    "abdulbasit": ("Abdul_Basit_Murattal_192kbps", "عبد الباسط عبد الصمد"),
    "husary": ("Husary_128kbps", "محمود خليل الحصري"),
    "minshawy": ("Minshawy_Murattal_128kbps", "محمد صديق المنشاوي"),
    "dossary": ("Yasser_Ad-Dussary_128kbps", "ياسر الدوسري"),
    "maher": ("MaherAlMuaiqly128kbps", "ماهر المعيقلي"),
    "sudais": ("Abdurrahmaan_As-Sudais_192kbps", "عبد الرحمن السديس"),
    "shuraym": ("Saood_ash-Shuraym_128kbps", "سعود الشريم"),
}
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
BASMALA_PREFIX = "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ"


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "quran-shorts/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_ayah(surah, ayah):
    d = get_json(f"https://api.alquran.cloud/v1/ayah/{surah}:{ayah}/quran-uthmani")["data"]
    text = d["text"].strip().lstrip("\ufeff")
    # This edition prefixes verse 1 of each surah (except 1 and 9) with the basmala.
    if ayah == 1 and surah not in (1, 9):
        words = text.split()
        skel = lambda w: re.sub(r"[\u064B-\u065F\u0670\u06D6-\u06ED]", "", w)
        if [skel(w) for w in words[:4]] == ["بسم", "ٱلله", "ٱلرحمن", "ٱلرحيم"]:
            text = " ".join(words[4:])
    return text, d["surah"]["name"]


def download(url, dest):
    if not dest.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "quran-shorts/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
            f.write(r.read())
    return dest


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "default=nw=1:nk=1", str(path)])
    return float(out)


HTML = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
@font-face{{font-family:AQ;src:url('file://{fonts}/AmiriQuran.ttf')}}
@font-face{{font-family:Am;src:url('file://{fonts}/Amiri-Regular.ttf')}}
@font-face{{font-family:Am;font-weight:700;src:url('file://{fonts}/Amiri-Bold.ttf')}}
*{{margin:0;padding:0;box-sizing:border-box}}
html{{overflow:hidden}}
body{{width:{w}px;height:{h}px;overflow:hidden;color:#f4ecd8;font-family:Am;
  background:radial-gradient(ellipse at 50% 38%,#16352f 0%,#0b1d1a 45%,#050c0b 100%);}}
.bgw{{position:absolute;inset:0;overflow:hidden}}
.bg{{position:absolute;inset:0;background:url('{bg}') center top/cover no-repeat;
  transform:scale(1.12);transform-origin:50% 0;display:{bgshow}}}
.shade{{position:absolute;inset:0;display:{bgshow};
  background:linear-gradient(180deg,rgba(0,0,0,.45) 0%,rgba(0,0,0,0) 14%,rgba(0,0,0,.45) 26%,rgba(0,0,0,.55) 38%,rgba(0,0,0,.45) 50%,rgba(0,0,0,0) 62%,rgba(0,0,0,0) 80%,rgba(0,0,0,.5) 100%)}}
.frame{{position:absolute;inset:48px;border:2px solid rgba(212,175,55,.45);border-radius:28px}}
.frame:after{{content:'';position:absolute;inset:14px;border:1px solid rgba(212,175,55,.22);border-radius:20px}}
.top{{position:absolute;top:150px;width:100%;text-align:center}}
.surah{{text-shadow:0 2px 6px rgba(0,0,0,.95),0 0 22px rgba(0,0,0,.85);font-weight:700;font-size:64px;color:#d4af37;letter-spacing:1px}}
.orn{{width:420px;height:2px;margin:26px auto 0;background:linear-gradient(90deg,transparent,#d4af37,transparent)}}
.ayah{{position:absolute;top:0;bottom:{ab};left:110px;right:110px;display:flex;align-items:center;
  justify-content:center;text-align:center;font-family:AQ;font-size:{fs}px;line-height:1.95;
  text-shadow:0 2px 6px rgba(0,0,0,.9),0 6px 28px rgba(0,0,0,.8)}}
.num{{color:#e8c252;font-family:AQ;white-space:nowrap}}
.bottom{{position:absolute;bottom:170px;width:100%;text-align:center}}
.reciter{{text-shadow:0 2px 6px rgba(0,0,0,.95),0 0 22px rgba(0,0,0,.85);font-size:46px;color:#e9dcc0}}
.handle{{text-shadow:0 2px 6px rgba(0,0,0,.95),0 0 22px rgba(0,0,0,.85);margin-top:18px;font-family:Am;font-size:40px;color:rgba(244,236,216,.65);unicode-bidi:plaintext}}
</style></head><body><div class="bgw"><div class="bg"></div><div class="shade"></div></div><div class="frame"></div>
<div class="top"><div class="surah">{surah}</div><div class="orn"></div></div>
<div class="ayah"><div>{text} <span class="num">﴿{num}﴾</span></div></div>
<div class="bottom"><div class="reciter">بصوت القارئ {reciter}</div><div class="handle">{handle}</div></div>
</body></html>"""


def font_size(text):
    n = len(text)
    return 92 if n < 60 else 80 if n < 110 else 68 if n < 180 else 58 if n < 260 else 50


def render_cards(items, workdir):
    args, paths = [], []
    for i, it in enumerate(items):
        html = workdir / f"card{i}.html"
        html.write_text(HTML.format(fonts=FONTS, w=W, h=H, fs=font_size(it["text"]),
                                     bg=BG and f"file://{BG}", bgshow="block" if BG else "none", ab="24%" if BG else "0", **it), "utf-8")
        png = workdir / f"card{i}.png"
        args += [str(html), str(png)]
        paths.append(png)
    env = dict(os.environ, NODE_PATH=subprocess.check_output(["npm", "root", "-g"], text=True).strip())
    subprocess.run(["node", str(HERE / "render.cjs"), str(W), str(H), str(S), *args], check=True, env=env)
    return paths


def build_video(cards, audios, durs, out, workdir):
    segs = []
    for i, (png, aud, d) in enumerate(zip(cards, audios, durs)):
        seg = workdir / f"seg{i}.mp4"
        frames = max(1, round(d * FPS))
        fade = min(0.4, d / 4)
        # slow push-in + fade in/out per verse
        pre = f"scale={W*2}:{H*2}," if S == 1 else ""
        motion = "" if BG else (f"{pre}zoompan=z='min(1+0.0004*on,1.06)':x='iw/2-(iw/zoom/2)':"
              f"y='ih/2-(ih/zoom/2)':d={frames}:s={W*S}x{H*S}:fps={FPS},")
        vf = (motion + f"fps={FPS},"
              + ("" if (BG and i > 0) else f"fade=t=in:st=0:d={fade},")
              + ("" if (BG and i < len(cards) - 1) else f"fade=t=out:st={d-fade:.3f}:d={fade},")
              + "format=yuv420p")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(png), "-i", str(aud),
                        "-vf", vf, "-t", f"{d:.3f}", "-c:v", "libx264", "-preset", "medium" if S == 1 else "fast", "-crf", "16" if BG else "20", "-tune", "stillimage" if BG else "film",
                        "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-shortest", str(seg)],
                       check=True)
        segs.append(seg)
    lst = workdir / "list.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", "-movflags", "+faststart", str(out)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("surah", type=int, nargs="?")
    ap.add_argument("start", type=int, nargs="?")
    ap.add_argument("end", type=int, nargs="?")
    ap.add_argument("--reciter", default="alafasy", choices=RECITERS)
    ap.add_argument("--handle", default="")
    ap.add_argument("--out")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--bg", help="background image")
    ap.add_argument("--4k", dest="uhd", action="store_true")
    a = ap.parse_args()

    global BG, S
    S = 2 if a.uhd else 1
    BG = str(Path(a.bg).resolve()) if a.bg else ""
    folder, reciter_ar = RECITERS[a.reciter]
    if a.demo:
        tag = "demo"
        workdir = HERE / "work" / tag
        workdir.mkdir(parents=True, exist_ok=True)
        items, audios = [], []
        for i, t in enumerate(["نص تجريبي قصير لاختبار التصميم",
                               "نص تجريبي أطول قليلًا لاختبار التفاف الأسطر وحجم الخط في الإطار"], 1):
            items.append(dict(text=t, num=str(i).translate(AR_DIGITS), surah="سورة تجريبية",
                              reciter=reciter_ar, handle=a.handle))
            aud = workdir / f"a{i}.mp3"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                            "-t", "3", str(aud)], check=True)
            audios.append(aud)
    else:
        if not (a.surah and a.start):
            ap.error("give SURAH FROM [TO]")
        end = a.end or a.start
        tag = f"{a.surah:03d}_{a.start}-{end}_{a.reciter}"
        workdir = HERE / "work" / tag
        workdir.mkdir(parents=True, exist_ok=True)
        items, audios = [], []
        for ay in range(a.start, end + 1):
            text, sname = fetch_ayah(a.surah, ay)
            items.append(dict(text=text, num=str(ay).translate(AR_DIGITS), surah=sname,
                              reciter=reciter_ar, handle=a.handle))
            audios.append(download(f"https://everyayah.com/data/{folder}/{a.surah:03d}{ay:03d}.mp3",
                                   workdir / f"{ay:03d}.mp3"))
        (workdir / "text.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), "utf-8")

    durs = [duration(x) for x in audios]
    total = sum(durs)
    cards = render_cards(items, workdir)
    out = Path(a.out) if a.out else HERE / "out" / f"{tag}{'_bg' if BG else ''}{'_4k' if S == 2 else ''}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    build_video(cards, audios, durs, out, workdir)
    print(f"{out}  ({total:.1f}s{'  WARNING: over 60s, too long for Shorts' if total > 60 else ''})")


if __name__ == "__main__":
    main()
