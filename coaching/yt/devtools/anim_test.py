# ローカル確認用: TTS の代わりに無音の音声と、文字数に比例した印の時刻を返す
import sys, json, os, re, subprocess
YT = __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
sys.path.insert(0, YT)
import shorts, build_spec
def fake_tts(ssml, mp3, rate=1.0):
    body = re.sub(r"</?speak>", "", ssml); tp = {}; n = 0
    for m in re.finditer(r'<mark name="([^"]+)"/>|<break[^>]*/>|([^<]+)', body):
        if m.group(1): tp[m.group(1)] = 0.2 + n * 0.165
        elif m.group(2): n += len(m.group(2))
        else: n += 2
    total = 0.2 + n * 0.165
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{total:.2f}", "-c:a", "libmp3lame", mp3], check=True)
    return tp
name = sys.argv[1]; p = f"{YT}/specs/{name}.json"
orig = build_spec.setup
def setup(spec):
    G = orig(spec); G.cached_tts = fake_tts; return G
build_spec.setup = setup
r = shorts.make(p, 1, log=lambda m: print(m, flush=True)); print(r)
