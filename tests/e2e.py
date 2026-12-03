"""End-to-end: private library refuses unsigned/tampered/expired links, the skill answers each request type, and the
signed URL in each Play directive actually streams. A fresh random signing key is made for the run and never saved."""
import json, os, secrets, subprocess, sys, time, urllib.request, urllib.error, random
os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/.."); os.environ["LIB_KEY"] = secrets.token_hex(32)
sys.path.insert(0, ".")
import library_server, skill
srv = subprocess.Popen([sys.executable, "library_server.py", "5190"], env=os.environ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2); B = "http://127.0.0.1:5190"; fails = 0
def code(path):
    try: return urllib.request.urlopen(B + path, timeout=10).status
    except urllib.error.HTTPError as e: return e.code
def check(ok, msg):
    global fails; print(("PASS " if ok else "FAIL ") + msg); fails += 0 if ok else 1
try:
    check(code("/t/t1.wav") == 403, "unsigned request is refused (403)")
    good = library_server.sign("t1.wav", ttl=60)
    check(code(good) == 200, "fresh signed link plays (200)")
    check(code(good.replace("t1.wav", "t2.wav", 1)) == 403, "signature for one track can't open another (403)")
    check(code(library_server.sign("t1.wav", ttl=-1)) == 403, "expired link is refused (403)")
    check([t["title"] for t in skill.search("pocket")] == ["Harbor Lights", "Paper Kites"], "catalog search by artist finds both tracks")
    ev = lambda n: json.load(open(f"requests/{n}.json"))
    r = skill.handle(ev("launch")); check("shuffle" in r["response"]["outputSpeech"]["text"], "launch prompt")
    for name, want in [("play_title", "t2"), ("play_artist", "t1")]:
        r = skill.handle(ev(name)); s = r["response"]["directives"][0]["audioItem"]["stream"]
        check(s["token"] == want and code(s["url"].replace(B, "")) == 200, f"{name} -> {want}, its signed URL streams (200)")
        print("   ", r["response"]["outputSpeech"]["text"])
    r = skill.handle(ev("play_missing")); check("couldn't find" in r["response"]["outputSpeech"]["text"], "unknown song gets a spoken miss, no playback")
    r = skill.handle(ev("shuffle"), rng=random.Random(3)); check(r["response"]["directives"][0]["type"] == "AudioPlayer.Play", "shuffle plays a track")
    r = skill.handle(ev("nearly_finished"), rng=random.Random(5)); d = r["response"]["directives"][0]; s = d["audioItem"]["stream"]
    check(d["playBehavior"] == "ENQUEUE" and s["expectedPreviousToken"] == "t2" and s["token"] != "t2" and code(s["url"].replace(B, "")) == 200,
          f"nearly finished on t2 queues {s['token']} (ENQUEUE, signed, streams)")
    r = skill.handle(ev("stop")); check(r["response"]["directives"][0]["type"] == "AudioPlayer.Stop", "stop intent stops playback")
    json.dump({n: skill.handle(ev(n), rng=random.Random(1)) for n in ["launch", "play_title", "play_artist", "play_missing", "shuffle", "nearly_finished", "stop"]},
              open("docs/sample-responses.json", "w"), indent=1)
finally:
    srv.terminate()
print("ALEXA MOCK OK" if fails == 0 else f"{fails} FAILED"); sys.exit(1 if fails else 0)
