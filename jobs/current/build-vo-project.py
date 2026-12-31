import copy, json

P = json.load(open("./project.json"))
words = json.load(open("./vo-words.json"))
OFF = 0.25  # head pad added to VO wav
TOTAL = round(json.load(open("./vo-meta.json"))["duration"] + OFF, 3)  # must equal voice wav length exactly
K = TOTAL / 17.2  # scale shot boundaries to new VO length

def w(i):  # word start/end with offset
    return round(words[i]["start"] + OFF, 3), round(words[i]["end"] + OFF, 3)

# caption groups by word index ranges, text exactly as spoken
groups = [
    (0, 2, "Baru dengar ini,"),
    (3, 5, "napasmu jadi manual."),
    (6, 9, "Serius. Sekarang kamu sadar"),
    (10, 12, "tiap tarikan napas."),
    (13, 16, "Biasanya otakmu mengatur napas"),
    (17, 20, "otomatis, tanpa kamu pikirkan."),
    (21, 23, "Begitu disadari, otak"),
    (24, 27, "menyerahkan kendalinya ke kamu."),
    (28, 29, "Maaf ya..."),
    (30, 32, "sekarang napas sendiri!"),
]
caps = []
for a, b, text in groups:
    s, _ = w(a); _, e = w(b)
    caps.append({"start": s, "end": round(e + 0.15, 3), "text": text})
caps[-1]["end"] = round(caps[-1]["end"] + 0.45, 3)
for i in range(len(caps) - 1):
    caps[i]["end"] = min(caps[i]["end"], round(caps[i + 1]["start"] - 0.02, 3))
P["captions"] = caps

def pose_keys(y0, dur):
    keys, t, up = [], 0.0, False
    while t < dur - 0.45:
        keys.append({"t": round(t, 2), "y": y0 - (52 if up else 0), "angle": 0.055 if up else -0.055})
        t += 0.9; up = not up
    keys.append({"t": round(dur-0.02,3), "y": y0, "angle": 0})
    return keys

def retime(shot, start, end, froms):
    shot = copy.deepcopy(shot)
    dur = round(end - start, 3)
    shot["start"], shot["end"] = start, end
    for layer in shot["layers"]:
        lid = layer.get("id")
        if lid in froms:
            layer["from"] = froms[lid]
        if layer["type"] == "pose":
            layer["keys"] = pose_keys(layer["y"], dur)
        elif layer["type"] == "text":
            y = layer["y"]
            layer["keys"] = [{"t": 0, "y": y + 26, "alpha": 0},
                             {"t": 0.4, "y": y, "alpha": 1},
                             {"t": round(dur-0.02,3), "y": y - 8, "alpha": 1}]
        elif layer["type"] == "image":
            x, y = layer["x"], layer["y"]; f = layer.get("from", 0)
            layer["keys"] = [{"t": 0, "x": x, "y": y, "alpha": 0},
                             {"t": 0.45, "x": x + 50, "y": y - 44, "alpha": 1},
                             {"t": round(dur * 0.55, 2), "x": x + 100, "y": y, "angle": 0.04},
                             {"t": round(dur-0.02,3), "x": x + 50, "y": y - 30, "angle": 0}]
        elif layer["type"] in ("arrow", "underline"):
            f = layer.get("from", 0.3)
            layer["keys"] = [{"t": f, "progress": 0},
                             {"t": round(f + 0.6, 2), "progress": 1},
                             {"t": round(dur-0.02,3), "progress": 1}]
    return shot

old = P["shots"]
s1 = retime(old[0], 0, round(3.6*K,2), {"t1b": 1.7, "bulb": 1.85, "arr1": 2.05})
s2 = retime(old[1], round(3.6*K,2), round(5.75*K,2), {"note": 0.7})
s3 = retime(old[2], round(5.75*K,2), round(9.85*K,2), {"t3b": 1.55, "script": 0.4, "arr3": 2.1})
s4 = retime(old[3], round(9.85*K,2), round(13.55*K,2), {"t4b": 1.4, "bulb2": 1.55})
s5 = retime(old[3], round(13.55*K,2), TOTAL, {"t4b": 1.6, "bulb2": 1.75})
# s5 texts + ids
for layer in s5["layers"]:
    layer["id"] = layer["id"].replace("4", "5").replace("bulb2", "bulb5")
    if layer["id"] == "t5a": layer["text"] = "KENDALI"
    if layer["id"] == "t5b": layer["text"] = "DI KAMU!"
s5["portrait"]["intent"] = "Penutup: menular lewat empati, judul akhir dan bohlam"
s5["portrait"]["regions"][0]["layer_ids"] = [l["id"] for l in s5["layers"]]
TEXTS = {"t1a":"NAPASMU","t1b":"MANUAL?","t2a":"BUKAN","t2b":"OTOMATIS.","t3a":"OTAK","t3b":"MENYERAHKAN","t4a":"SADAR =","t4b":"MANUAL!"}
for _shot in (s1,s2,s3,s4):
    for _l in _shot["layers"]:
        if _l.get("id") in TEXTS: _l["text"] = TEXTS[_l["id"]]
P["shots"] = [s1, s2, s3, s4, s5]

P["voice"] = {"path": "vo-ardi-padded.wav", "lead": 0, "tail": 0}
P["music"]["gain"] = 0.07
P["ambience"][0].update({"end": TOTAL, "gain": 0.025})
P["sfx"] = [
    {"time": round(1.85*K,2), "kind": "pop", "gain": 0.07},
    {"time": round(5.9*K,2), "kind": "paper", "gain": 0.07},
    {"time": round(10.26*K,2), "kind": "tap", "gain": 0.07},
    {"time": round(15.18*K,2), "kind": "chime", "gain": 0.07},
]
P["reference_review"]["capability"] = {
    "mode": "limited",
    "environment": "Code Engine lokal, pose atlas bawaan, narasi Edge-TTS id-ID-ArdiNeural",
    "limitations": [
        "Hanya pose atlas bawaan 3 pose, bukan artwork khusus cerita seperti contoh resmi",
        "Caption sinkron ke word boundary Edge-TTS asli",
    ],
}
json.dump(P, open("./project-vo.json", "w"), ensure_ascii=False, indent=1)
print("captions:")
for c in caps: print(c)
print("shots:", [(s["start"], s["end"]) for s in P["shots"]])
