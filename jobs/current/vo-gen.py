import asyncio, json, os, ssl, sys

import aiohttp, edge_tts

TEXT = open("./naskah.txt").read().strip()

async def main():
    ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE"))
    import edge_tts.communicate as _c; _c.SSL_CTX = ctx
    comm = edge_tts.Communicate(TEXT, "id-ID-ArdiNeural", rate="+0%", pitch="+0Hz", boundary="WordBoundary",
        connector=aiohttp.TCPConnector(ssl=ctx),
        connect_timeout=30, receive_timeout=120, max_retries=3)
    words = []
    with open("./vo-ardi.mp3", "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "text": chunk["text"],
                    "start": chunk["offset"] / 1e7,
                    "end": (chunk["offset"] + chunk["duration"]) / 1e7,
                })
    json.dump(words, open("./vo-words.json", "w"), ensure_ascii=False, indent=1)
    print(f"words={len(words)} last_end={words[-1]['end']:.3f}" if words else "no words")
    for w in words:
        print(f"{w['start']:.3f}-{w['end']:.3f} {w['text']}")

asyncio.run(main())
