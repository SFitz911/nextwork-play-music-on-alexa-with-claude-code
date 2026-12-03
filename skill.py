"""My voice-skill handler, in the Alexa request/response JSON format: play by title or artist, shuffle, and queue
another random track when the current one is nearly finished. Audio URLs are short-lived signed links, never public."""
import json, random, sys
from library_server import sign
BASE = "http://127.0.0.1:5190"
CAT = json.load(open("library/catalog.json"))
def search(q):
    q = (q or "").lower().strip()
    return [t for t in CAT if q and (q in t["title"].lower() or q in t["artist"].lower())]
def play(track, behavior="REPLACE_ALL", prev=None, speech=None):
    stream = {"token": track["id"], "url": BASE + sign(track["file"], ttl=300), "offsetInMilliseconds": 0}
    if prev: stream["expectedPreviousToken"] = prev
    r = {"directives": [{"type": "AudioPlayer.Play", "playBehavior": behavior, "audioItem": {"stream": stream,
         "metadata": {"title": track["title"], "subtitle": track["artist"]}}}], "shouldEndSession": True}
    if speech: r["outputSpeech"] = {"type": "PlainText", "text": speech}
    return {"version": "1.0", "response": r}
def say(text, end=False): return {"version": "1.0", "response": {"outputSpeech": {"type": "PlainText", "text": text}, "shouldEndSession": end}}
def handle(event, rng=random):
    req = event["request"]; t = req["type"]
    if t == "LaunchRequest": return say("Ask for a song by title or artist, or say shuffle.")
    if t == "IntentRequest":
        name = req["intent"]["name"]; slots = {k: v.get("value") for k, v in req["intent"].get("slots", {}).items()}
        if name == "PlayTrackIntent":
            hits = search(slots.get("query"))
            if not hits: return say(f"I couldn't find {slots.get('query')} in your library.")
            return play(hits[0], speech=f"Playing {hits[0]['title']} by {hits[0]['artist']}.")
        if name == "ShuffleIntent":
            tr = rng.choice(CAT); return play(tr, speech=f"Shuffling. Here's {tr['title']}.")
        if name in ("AMAZON.PauseIntent", "AMAZON.StopIntent", "AMAZON.CancelIntent"):
            return {"version": "1.0", "response": {"directives": [{"type": "AudioPlayer.Stop"}], "shouldEndSession": True}}
    if t == "AudioPlayer.PlaybackNearlyFinished":
        cur = req.get("token"); nxt = rng.choice([x for x in CAT if x["id"] != cur])
        return play(nxt, behavior="ENQUEUE", prev=cur)
    return {"version": "1.0", "response": {}}
if __name__ == "__main__":
    print(json.dumps(handle(json.load(open(sys.argv[1]))), indent=1))
