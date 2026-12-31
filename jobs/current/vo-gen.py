import asyncio, json, os, ssl, subprocess

import aiohttp, edge_tts

# Per-sentence prosody: rate/pitch variation + natural pauses so Ardi
# sounds expressive instead of flat/robotic. Word order/count unchanged.
SEGMENTS = [
    ("Baru dengar ini, napasmu jadi manual.", "+8%", "+6Hz", 0.35),
    ("Serius. Sekarang kamu sadar tiap tarikan napas.", "-2%", "-2Hz", 0.40),
    ("Biasanya otakmu mengatur napas otomatis, tanpa kamu pikirkan.", "+2%", "+2Hz", 0.35),
    ("Begitu disadari, otak menyerahkan kendalinya ke kamu.", "+6%", "+4Hz", 0.45),
    ("Maaf ya...", "-6%", "+2Hz", 0.50),
    ("sekarang napas sendiri!", "+4%", "+12Hz", 0.0),
]


def duration(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", path])
    return float(json.loads(out)["format"]["duration"])


async def gen(ctx, i, text, rate, pitch):
    comm = edge_tts.Communicate(
        text, "id-ID-ArdiNeural", rate=rate, pitch=pitch,
        boundary="WordBoundary",
        connector=aiohttp.TCPConnector(ssl=ctx),
        connect_timeout=30, receive_timeout=120, max_retries=3)
    words = []
    path = f"./vo-seg{i}.mp3"
    with open(path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "text": chunk["text"],
                    "start": chunk["offset"] / 1e7,
                    "end": (chunk["offset"] + chunk["duration"]) / 1e7,
                })
    return path, words


async def main():
    ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE"))
    import edge_tts.communicate as _c
    _c.SSL_CTX = ctx
    parts, all_words, offset = [], [], 0.0
    for i, (text, rate, pitch, pause) in enumerate(SEGMENTS):
        for attempt in range(3):
            try:
                path, words = await gen(ctx, i, text, rate, pitch)
                break
            except Exception as e:
                print(f"seg{i} attempt {attempt} failed: {e!r}", flush=True)
                if attempt == 2:
                    raise
                await asyncio.sleep(3)
        dur = duration(path)
        for w in words:
            all_words.append({
                "text": w["text"],
                "start": round(w["start"] + offset, 3),
                "end": round(w["end"] + offset, 3),
            })
        parts.append((path, pause))
        offset += dur + pause
        print(f"seg{i} dur={dur:.2f} rate={rate} pitch={pitch} pause={pause}")
    inputs, filt = [], []
    for i, (path, pause) in enumerate(parts):
        inputs += ["-i", path]
        filt.append(f"[{i}:a]aresample=48000[a{i}]")
        if pause > 0:
            filt.append(f"anullsrc=r=48000:cl=mono,atrim=0:{pause}[s{i}]")
    seq = []
    for i, (path, pause) in enumerate(parts):
        seq.append(f"[a{i}]")
        if pause > 0:
            seq.append(f"[s{i}]")
    filt.append("".join(seq) + f"concat=n={len(seq)}:v=0:a=1[out]")
    subprocess.check_call(
        ["ffmpeg", "-y", "-v", "error"] + inputs +
        ["-filter_complex", ";".join(filt), "-map", "[out]",
         "-codec:a", "libmp3lame", "-q:a", "2", "./vo-ardi.mp3"])
    json.dump({"duration": round(offset, 3)}, open("./vo-meta.json", "w"))
    json.dump(all_words, open("./vo-words.json", "w"),
              ensure_ascii=False, indent=1)
    print(f"words={len(all_words)} last_end={all_words[-1]['end']:.3f}")
    for w in all_words:
        print(f"{w['start']:.3f}-{w['end']:.3f} {w['text']}")


asyncio.run(main())
