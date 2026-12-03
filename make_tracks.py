"""Make three short tracks I own outright: generated tones (a few seconds each), plus a catalog with title and artist."""
import json, math, struct, wave
TRACKS = [("t1", "Harbor Lights", "The Pocket Tones", [262, 330, 392]), ("t2", "Night Bus", "Lantern Club", [220, 277, 330]),
          ("t3", "Paper Kites", "The Pocket Tones", [294, 370, 440])]
cat = []
for tid, title, artist, notes in TRACKS:
    with wave.open(f"library/{tid}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
        for f in notes * 2:
            w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * f * i / 8000))) for i in range(4000)))
    cat.append({"id": tid, "title": title, "artist": artist, "file": f"{tid}.wav"})
json.dump(cat, open("library/catalog.json", "w"), indent=1); print(len(cat), "tracks")
