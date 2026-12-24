"""仅在创作者明确选用在线 Edge-TTS 后调用。也可直接提供本地 voice.wav 与 timings.json。"""
import asyncio
import shutil
import subprocess
import wave
from array import array

from timing import SR, check, compile_timeline, digest, dump, from_boundaries, load, need


def ingest(root, source):
    """导入全片逐词时间表。校验通过才写入，不会替用户生成虚构时间。"""
    import csv
    _, _, plan = check(root)
    wav, csvfile = root / "voice.wav", root / "words.csv"
    need(wav.is_file() and csvfile.is_file(), "请放入这次录音的 voice.wav 和实测逐词表 words.csv。")
    need(not load(root / "timings.json")["beats"], "已有词表，请在新一版工程里导入。")
    with csvfile.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    beats, n = [], 0
    for b in plan["beats"]:
        tokens = []
        for i, word in enumerate(b["words"]):
            need(n < len(rows) and rows[n].get("beat") == b["id"] and rows[n].get("text"),
                 f'逐词表第 {n+2} 行应是 {b["id"]} 的「{word}」。请核对表头、顺序和词数。')
            row = rows[n]
            token = {"id":f"w{i}", "text":row["text"], "start_s":float(row["start_s"]),
                     "end_s":float(row["end_s"]), "source":source}
            if row.get("stress_s"):
                token["stress_s"] = float(row["stress_s"])
            tokens.append(token)
            n += 1
        beats.append({"id":b["id"], "words":tokens})
    need(n == len(rows), "逐词表有多余的词，请检查分词。")
    table = {"sample_rate":SR, "voice_sha256":digest(wav), "beats":beats}
    compile_timeline(root, table)
    dump(root / "timings.json", table)
    print("逐词表已导入，请听 voice.wav，核对口播和重音。")


async def synth(cache, lines, voice, rate):
    try:
        import edge_tts
    except ImportError:
        raise ValueError("当前 Python 里缺 edge-tts。请在项目的虚拟环境中安装，再试一次。") from None
    import os
    ff = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    need(ff, "请先让这台电脑找到 FFmpeg。")
    cache.mkdir(parents=True, exist_ok=False)
    for line in lines:
        key, text = line["id"], "".join(line["say"])
        track, words = cache / (key + ".mp3"), []
        request = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
        with track.open("wb") as out:
            async for piece in request.stream():
                if piece["type"] == "audio":
                    out.write(piece["data"])
                elif piece["type"] == "WordBoundary":
                    words.append({"text":piece["text"], "offset_s":piece["offset"] / 10_000_000,
                                  "duration_s":piece["duration"] / 10_000_000})
        need(words, key + " 只有句子时间或没有词表，请改用实测对齐。")
        dump(cache / (key + ".json"), {"say":text, "voice":voice, "rate":rate, "raw":words})
        subprocess.run([ff, "-nostdin", "-loglevel", "error", "-n", "-i", str(track),
                        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
                        str(cache / (key + ".wav"))], check=True)


def trim(file):
    with wave.open(str(file), "rb") as src:
        need((src.getframerate(), src.getnchannels(), src.getsampwidth()) == (SR, 1, 2),
             "缓存应为 48 kHz 单声道 PCM16。")
        pcm = array("h", src.readframes(src.getnframes()))
    import sys
    if sys.byteorder == "big":
        pcm.byteswap()
    step = SR // 200
    active = [i for i in range(0, len(pcm), step)
              if sum(abs(v) for v in pcm[i:i+step]) > 0.012 * 32768 * step]
    need(active, file.name + " 没听见人声，请先查录音。")
    pad = round(.035 * SR)
    start, stop = max(0, active[0] - pad), min(len(pcm), active[-1] + step + pad)
    if sys.byteorder == "big":
        pcm.byteswap()
    return pcm[start:stop].tobytes(), start / SR


def build(root, online=False, voice="zh-CN-XiaoxiaoNeural", rate="+8%"):
    _, script, plan = check(root)
    cache = root / "speech"
    target = root / "voice.wav"
    if not online:
        need(all((cache / (b["id"] + ext)).is_file() for b in plan["beats"] for ext in (".json", ".wav")),
             "align 只重排七拍 Edge 缓存。已有本人录音时，请准备 voice.wav 和逐词 words.csv，再运行 ingest。")
    need(not target.exists() and not load(root / "timings.json")["beats"],
         "这里已有配音或词表。请在新一版工程里配音，保留原版。")
    if online:
        need(not cache.exists(), "已有 speech 缓存，用 align 重排，或另开一版再录。")
        asyncio.run(synth(cache, script["lines"], voice, rate))
    timeline, pcm = [], bytearray()
    prev_end, gap = 0, .10
    for b, line in zip(plan["beats"], script["lines"]):
        key = b["id"]
        info = load(cache / (key + ".json"))
        need(info["say"] == "".join(line["say"]), key + " 台词改过，请重录。")
        data, head = trim(cache / (key + ".wav"))
        try:
            words = from_boundaries(b["words"], info["raw"], head, len(data) / (2 * SR), 0)
        except ValueError as error:
            raise ValueError(f"{key} 对词失败。{error} 原始时间已留在 speech/{key}.json，改好后运行 align。") from error
        # 让反转气口从前一词尾算到下一词头，减去音频自带的两端空白。
        space = max(0, round((prev_end + gap - words[0]["start_s"]) * SR) - len(pcm) // 2)
        pcm.extend(b"\0\0" * space)
        origin = len(pcm) / (2 * SR)
        for w in words:
            for name in ("start_s", "end_s"):
                w[name] += origin
        pcm.extend(data)
        timeline.append({"id":key, "trim_lead_s":head, "offset_s":origin, "words":words})
        prev_end, gap = words[-1]["end_s"], b["pause_after_s"]
    pcm.extend(b"\0\0" * max(0, round((prev_end + gap) * SR) - len(pcm) // 2))
    with wave.open(str(target), "wb") as out:
        out.setparams((1, 2, SR, 0, "NONE", "NONE"))
        out.writeframes(pcm)
    dump(root / "timings.json", {"sample_rate":SR, "voice_sha256":digest(target), "beats":timeline})
    print(f"人声长 {len(pcm)/(SR*2):.3f} 秒。请听 voice.wav，检查读音、断句和反转前的停顿。")
