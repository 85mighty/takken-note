# ローカル確認用: 本編のビルド。TTS の代わりに無音の音声と、文字数に比例した印の時刻
import sys, json, os, re, subprocess
YT = __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
sys.path.insert(0, YT)
import build_spec
def fake_tts(ssml, mp3, rate=1.0):
    body = re.sub(r"</?speak>", "", ssml); tp = {}; n = 0
    for m in re.finditer(r'<mark name="([^"]+)"/>|<break[^>]*/>|([^<]+)', body):
        if m.group(1): tp[m.group(1)] = 0.2 + n * 0.165
        elif m.group(2): n += len(m.group(2))
        else: n += 2
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{0.2 + n * 0.165:.2f}", "-c:a", "libmp3lame", mp3], check=True)
    return tp
spec = json.load(open(f"{YT}/specs/{sys.argv[1]}.json", encoding="utf-8"))
G = build_spec.setup(spec); G.cached_tts = fake_tts
G.build(int(sys.argv[2]) if len(sys.argv) > 2 else None, name=spec["name"])
