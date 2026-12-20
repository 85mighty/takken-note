# -*- coding: utf-8 -*-
"""spec に "auto": ["illust", "build"] と書いてある動画を、VPS でデプロイ直後に自動で作る（チャットで台本を書いたときに使う）。
  deploy.sh から  nohup python3 coaching/yt/autobuild.py &  で呼ばれる。
  ほかの作業が動いていれば終わるまで待ち、スタジオの作業欄（current.json）に進み具合を出す。
"""
import json, os, shlex, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
SPECS = os.path.join(HERE, "specs")
OUT = os.environ.get("YT_OUT", os.path.join(HERE, "out"))
JOBDIR = os.path.join(OUT, "_jobs"); CUR = os.path.join(JOBDIR, "current.json")
PY = sys.executable

def _alive(pid):
    try: os.kill(pid, 0); return True
    except OSError: return False

def busy():
    try: j = json.load(open(CUR))
    except Exception: return False
    return not os.path.exists(j["log"] + ".rc") and _alive(int(j["pid"]))

def env():
    e = dict(os.environ)
    kp = os.path.join(ROOT, ".google_api_key")
    if not e.get("GOOGLE_TTS_API_KEY") and os.path.exists(kp): e["GOOGLE_TTS_API_KEY"] = open(kp).read().strip()
    return e

def run(name, steps):
    p = os.path.join(SPECS, name + ".json")
    cmds = {"illust": [PY, "-u", "build_spec.py", p, "--illust", "0"], "draft": [PY, "-u", "build_spec.py", p, "--draft"], "build": [PY, "-u", "build_spec.py", p],
            "short": [PY, "-u", "shorts.py", p, "1"], "short_auto": [PY, "-u", "short_pick.py", p],
            "blog": [PY, "-u", "blogify.py", p, "--publish"]}
    for st in steps:                                                          # "short:6" = 6枚目をショートに
        if st.startswith("short:") and st[6:].isdigit(): cmds[st] = [PY, "-u", "shorts.py", p, st[6:]]
    steps = [s for s in steps if s != "thumb"]                                # サムネイルは自動で作らない（スタジオで手動）
    chain = " && ".join(shlex.join(cmds[s]) for s in steps if s in cmds)
    os.makedirs(JOBDIR, exist_ok=True)
    log = os.path.join(JOBDIR, "auto.log"); q = shlex.quote
    if os.path.exists(log + ".rc"): os.remove(log + ".rc")
    cmd = f"( {chain}; echo $? > {q(log + '.rc')} ) > {q(log)} 2>&1 < /dev/null & echo $!"
    r = subprocess.run(["sh", "-c", cmd], capture_output=True, text=True, env=env(), cwd=HERE, start_new_session=True)
    pid = int(r.stdout.strip())
    json.dump({"pid": pid, "name": name, "kind": "auto", "label": "자동 제작 (" + "→".join(steps) + ")", "log": log, "started": time.time()}, open(CUR, "w"))
    while _alive(pid) and not os.path.exists(log + ".rc"): time.sleep(10)      # 自分が始めた作業だけ待つ

QUEUE = os.path.join(HERE, "jobs")                                           # 予約ファイル: jobs/<いつ>_<名前>.json = {"name":..., "steps":[...]}

def due(at):
    """ "2026-11-18 07:00" (일본 시간) 이 지났으면 True. 읽을 수 없으면 True (바로 실행)"""
    import datetime as dt
    jst = dt.timezone(dt.timedelta(hours=9))
    try: t = dt.datetime.strptime(str(at).strip()[:16].replace("T", " "), "%Y-%m-%d %H:%M").replace(tzinfo=jst)
    except Exception: return True
    return dt.datetime.now(jst) >= t

def pending():
    """(name, steps, 印の消し方) を順に。予約ファイル → spec の auto"""
    out = []
    for f in sorted(os.listdir(QUEUE)) if os.path.isdir(QUEUE) else []:
        if not f.endswith(".json"): continue
        q = os.path.join(QUEUE, f)
        try: j = json.load(open(q, encoding="utf-8"))
        except Exception as e: print(f"{f}: 읽기 실패 → 건너뜀 ({e})", flush=True); continue
        if j.get("at") and not due(j["at"]): continue                              # 예약 시각(JST)이 아직 안 됨 → 그대로 둔다
        if j.get("name") and j.get("steps") and os.path.exists(os.path.join(SPECS, j["name"] + ".json")):
            out.append((j["name"], list(j["steps"]), lambda q=q: os.remove(q)))
        else: os.remove(q)
    for f in sorted(os.listdir(SPECS)) if os.path.isdir(SPECS) else []:
        if not f.endswith(".json"): continue
        p = os.path.join(SPECS, f)
        try: sp = json.load(open(p, encoding="utf-8"))
        except Exception as e: print(f"{f}: 읽기 실패 → 건너뜀 ({e})", flush=True); continue
        if not sp.get("auto"): continue
        def clear(p=p):
            sp = json.load(open(p, encoding="utf-8")); sp.pop("auto", None); sp["auto_done"] = time.strftime("%Y-%m-%d %H:%M")
            json.dump(sp, open(p + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(p + ".tmp", p)
        out.append((sp["name"], list(sp["auto"]), clear))
    return out

def _mark(name, err):
    """失敗したら spec に auto_error（いつ・どの段階・ログの最後）を残す。成功したら消す。
    spec は deploy.sh がコミットするので、VPS に入らなくても失敗の理由が分かる。鍵らしい文字列は伏せる"""
    import re
    p = os.path.join(SPECS, name + ".json")
    try:
        sp = json.load(open(p, encoding="utf-8"))
        if err:
            err["tail"] = re.sub(r"(Basic|Bearer)\s+\S+|[A-Za-z0-9+/=_-]{28,}", "***", err.get("tail") or "")
            sp["auto_error"] = err
        elif "auto_error" in sp: sp.pop("auto_error")
        else: return
        tmp = p + ".tmp"; json.dump(sp, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, p)
    except Exception as e: print(f"auto_error 기록 실패: {name}: {e}", flush=True)

def main():
    os.makedirs(JOBDIR, exist_ok=True)
    import fcntl                                                                  # 自動制作どうしは同時に走らせない。先にロックを取ってから予約を読む（同じ予約を2本が拾わないように）
    lockf = open(os.path.join(JOBDIR, "autobuild.lock"), "w")
    for _ in range(720):
        try: fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB); break
        except OSError: time.sleep(10)
    for name, steps, clear in pending():
        clear()                                                                   # 二度始めないよう先に印を消す
        sp = {"name": name}
        for _ in range(360):                                                      # 最大1時間、ほかの作業が終わるのを待つ
            if not busy(): break
            time.sleep(10)
        print(time.strftime("%F %T"), f"자동 제작 대기 끝 (busy={busy()})", flush=True)
        print(f"자동 제작 시작: {sp['name']} {steps}", flush=True)
        try:
            import notify
            label = name
            try: label = json.load(open(os.path.join(SPECS, name + ".json"), encoding="utf-8")).get("label") or name
            except Exception: pass
            st = [x for x in steps if x != "thumb"]
            if any(x in ("build", "draft") or x.startswith("short") for x in st):
                notify.send(f"🎬 자동 제작 시작: {label}\n단계: {' → '.join(st)}", silent=True)
            t0 = time.time()
            run(sp["name"], steps)
            log = os.path.join(JOBDIR, "auto.log")
            rc = open(log + ".rc").read().strip() if os.path.exists(log + ".rc") else "?"
            mins = (time.time() - t0) / 60
            tail = "".join(open(log, encoding="utf-8", errors="replace").readlines()[-8:]) if os.path.exists(log) else ""
            _mark(name, None if rc == "0" else {"at": time.strftime("%F %T"), "steps": steps, "rc": rc, "tail": tail[-900:]})
            if rc == "0":
                notify.send(f"✅ 완성: {label}\n({' → '.join(st)}, {mins:.0f}분)\n스튜디오: {notify.studio_link(name)}")
            else:
                notify.send(f"❌ 실패 (코드 {rc}): {label}\n{tail[-1200:]}\n스튜디오: {notify.studio_link(name)}")
        except Exception as e:
            print(f"자동 제작 오류: {name}: {e}", flush=True)
    try: fcntl.flock(lockf, fcntl.LOCK_UN); lockf.close()
    except Exception: pass

if __name__ == "__main__":
    if "--due" in sys.argv:                                                      # cron: 지금 시작할 예약이 있고, 돌고 있는 자동 제작이 없으면 0
        import fcntl
        try:
            os.makedirs(JOBDIR, exist_ok=True); lf = open(os.path.join(JOBDIR, "autobuild.lock"), "a")
            fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB); fcntl.flock(lf, fcntl.LOCK_UN)
        except OSError: sys.exit(1)                                                # 이미 도는 중 → 끝나면 그쪽이 이어서 처리하거나 다음 5분에
        sys.exit(0 if pending() else 1)
    main()
