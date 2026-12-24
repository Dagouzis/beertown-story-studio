"""本集的中文词序、分镜、字幕与两种渲染器共用的逐帧约定。只依赖 Python 标准库。"""
import hashlib
import json
import math
import re
import unicodedata
import wave
from pathlib import Path

FPS, SR = 30, 48000
COLORS = {"gold": "&H6FE2FE&", "alert": "&H7678FD&", "twist": "&H6FE2FE&"}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2,
                                     allow_nan=False) + "\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clean(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def seconds(x):
    return type(x) in (float, int) and math.isfinite(x) and x >= 0


def frame(t):
    # 零基。用音频样本所在的帧，不把接触事件挪到下一帧。
    return math.floor(t * FPS + 1e-9)


def mouth_envelope(audio, total):
    """读取旁白干声的实测振幅。它只控制张嘴幅度，不决定词边界。"""
    from array import array
    import sys
    need(audio.getsampwidth()==2 and audio.getcomptype()=="NONE",
         "人声请另存为 48 kHz 的 PCM16 WAV，再按新文件重做词表和口型。")
    audio.rewind()
    levels = []
    for _ in range(total):
        pcm = array("h", audio.readframes(SR//FPS))
        if sys.byteorder == "big":
            pcm.byteswap()
        levels.append(math.sqrt(sum(x*x for x in pcm)/max(1,len(pcm))))
    peak = max(256, sorted(levels)[int(.94*len(levels))])
    pad = [0]+levels+[0]
    return [round(max(0,min(1, (pad[i]*.12+pad[i+1]*.76+pad[i+2]*.12)/peak-.05)),3)
            for i in range(total)]


def check(root):
    assets, script, plan = [load(root / (s + ".json")) for s in ("assets_manifest", "script", "plan")]
    fmt = assets["format"]
    need((fmt["width"], fmt["height"], fmt["fps"]) == (1080, 1920, FPS), "示范工程需要 1080×1920、30 帧。")
    need(plan["scene"] in assets["scenes"], "找不到场景，请先查玩具箱。")
    need(not set(assets["characters"]) & set(assets["props"]), "演员和道具重名了。")
    actors = {**assets["characters"], **assets["props"]}
    ids = ["b" + str(i) for i in range(1, 8)]
    need([b["id"] for b in plan["beats"]] == [b["id"] for b in script["lines"]] == ids,
         "台词和分镜都需要顺排 b1 到 b7。")
    observed = []
    for line, b in zip(script["lines"], plan["beats"]):
        k = b["id"]
        need(b["camera"] in assets["cameras_9x16"], k + " 没有这个机位。")
        need(set(b["props"]) <= set(assets["props"]), k + " 含未登记的道具。")
        need(seconds(b["pause_after_s"]), k + " 气口不能是负数。")
        need(line["say"] and all(isinstance(x, str) and clean(x) and
             not re.search(r"[\\{}\r\n]", x) for x in line["say"]), k + " 请把字幕写成干净的短句。")
        words = b["words"]
        need(words and all(clean(w) for w in words), k + " 词表有空词。")
        need(clean("".join(line["say"])) == "".join(map(clean, words)),
             k + " 对不上原文，请检查漏字、错字或改过的读音。")
        # 每条字幕必须落在逻辑词边界上，禁止靠重复查找定位。
        i = 0
        for piece in line["say"]:
            need(len(screen_text(piece)) <= 8, k + " 字幕太宽，先拆成八字以内的短句。")
            part = ""
            while len(part) < len(clean(piece)) and i < len(words):
                part += clean(words[i])
                i += 1
            need(part == clean(piece), k + " 字幕在词中间断开了。")
        refs = {"w" + str(i): w for i, w in enumerate(words)}
        previous = 0
        for cut in b.get("cuts", []):
            ref = cut["anchor"]
            need(cut["camera"] in assets["cameras_9x16"], k + " 切到的机位还没登记。")
            need(ref in refs and clean(refs[ref]) == clean(cut["expect"]), k + " 换镜的词对不上。")
            need(int(ref[1:]) > previous, k + " 换镜要按词序排，首词用本拍的起始机位。")
            previous = int(ref[1:])
        for ref, style in b["highlight"].items():
            if isinstance(style, dict):
                suffix = clean(style.get("suffix",""))
                need(suffix and clean(refs.get(ref,"")).endswith(suffix), k + " 上色的词尾和台词对不上。")
                style = style.get("color")
            need(ref in refs and style in COLORS, k + " 字幕高亮词序或颜色不对。")
        need(b["events"], k + " 还没安排表演。")
        last_action = {}
        for e in b["events"]:
            actor, act, ref = e["actor"], e["action"], e["anchor"]
            need(actor in actors and act in assets["actions"] and act in actors[actor]["actions"],
                 f"{k} 的 {actor} 没有 {act} 这个动作。")
            need(actor not in assets["props"] or actor in b["props"], k + " 道具没有进场。")
            need("prop" not in e or e["prop"] in b["props"], k + " 动作缺道具。")
            need(ref in refs and clean(refs[ref]) == clean(e["expect"]), f"{k} 的 {ref} 指错了词。")
            same = [idx for idx, word in refs.items() if clean(word) == clean(e["expect"])]
            if len(same) > 1 or "occurrence" in e:
                need(e.get("occurrence") == same.index(ref) + 1,
                     f"{k} 的 {ref} 与第几声对不上。请按出现顺序检查 occurrence。")
            idx = int(ref[1:])
            need(idx > last_action.get((actor, act), -1), k + " 同一演员的重复动作要按词序分开。")
            last_action[(actor, act)] = idx
            observed.append({**e, "beat":k})
            lead = e.get("pre_roll_s", 0)
            impact = act in assets["impact_actions"] or act in ("drop", "fall", "slam")
            need(seconds(lead) and (0.25 <= lead <= 0.40 if impact else lead == 0),
                 k + " 撞击要提前 0.25–0.40 秒，普通动作贴着起手字。")
    for rule in assets.get("required_events", []):
        matches = [e for e in observed if (e["actor"], e["action"]) == (rule["actor"], rule["action"])]
        valid = [e for e in matches if e["beat"] == rule["beat"] and
                 ("occurrence" not in rule or e.get("occurrence") == rule["occurrence"]) and
                 ("prop" not in rule or e.get("prop") == rule["prop"])]
        if "occurrence" in rule:
            need(len(valid)==len([e for e in matches if e["beat"]==rule["beat"]])==rule["count"],
                 f'{rule["beat"]} 的 {rule["actor"]} 应在第 {rule["occurrence"]} 声动作。')
        need(len(valid) == rule["count"], f'{rule["beat"]} 须安排 {rule["count"]} 次 {rule["actor"]}/{rule["action"]} 并带齐道具。')
        if rule["action"] in ("open", "drop", "look_up"):
            need(len(matches) == rule["count"], "该场景的开箱、落箱与抬头事件不得跨拍重复。")
    need(0.4 <= plan["beats"][4]["pause_after_s"] <= 0.6, "反转前请留 0.4–0.6 秒。")
    return assets, script, plan


def from_boundaries(words, raw, lead, duration, offset):
    """raw 已换为秒，仍以未裁的单段为原点。只合并相邻词，不臆测内部分界。"""
    intervals, text = {}, ""
    for event in raw:
        token = clean(event["text"])
        if not token:
            continue
        st = max(0, event["offset_s"] - lead)
        et = min(duration, event["offset_s"] + event["duration_s"] - lead)
        need(st < et, "词边界落在音频外，请重新对齐。")
        intervals[len(text)] = (len(text) + len(token), st, et)
        text += token
    need(text == "".join(map(clean, words)), "原生词表与朗读稿不一致，请用这版人声重新对齐。")
    pos, result = 0, []
    for n, word in enumerate(words):
        end, start = pos + len(clean(word)), intervals[pos][1]
        while pos < end:
            pos, _, stop = intervals[pos]
        need(pos == end, f"词 w{n}「{word}」切在原生词中间。按原生边界合并分词并重排词号，或做强制对齐。")
        result.append({"id": f"w{n}", "text": word, "start_s": start + offset,
                       "end_s": stop + offset, "source": "WordBoundary"})
    return result


def screen_text(piece):
    return re.sub(r"[，。！？、；：…]+", "", piece).strip()


def caption(piece, tokens, styles):
    """烧录版去掉中文停顿符，朗读稿和外挂字幕保留原始文字。"""
    spans = []
    for token in tokens:
        style = styles.get(token["id"])
        length = len(clean(token["text"]))
        if isinstance(style, dict):
            tail = len(clean(style["suffix"]))
            spans += [None]*(length-tail) + [style["color"]]*tail
        else:
            spans += [style]*length
    chars, n, last = [], 0, None
    for c in screen_text(piece):
        key = clean(c)
        style = spans[n] if key else None
        if style != last:
            chars.append("{\\c" + (COLORS[style] if style else "&HFAFCFC&") + "}")
            last = style
        chars.append(c)
        n += len(key)
    return "".join(chars)


def stamp(t, srt=False):
    unit = 1000 if srt else 100
    h, rest = divmod(round(t * unit), 3600 * unit)
    m, rest = divmod(rest, 60 * unit)
    s, frac = divmod(rest, unit)
    if srt:
        return f"{h:02}:{m:02}:{s:02},{frac:03}"
    return f"{h}:{m:02}:{s:02}.{frac:02}"


def subtitles(tl, out, font):
    need(not re.search(r"[,\r\n]", font), "请填字体家族名。")
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Town,{font},109,&H00FAFCFC,&H006FE2FE,&H00130F0C,&H45000000,-1,0,0,0,100,100,0,0,1,9,4,5,75,75,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass, srt = [header], []
    for i, sub in enumerate(tl["subtitles"], 1):
        a, b = sub["start_s"], sub["end_s"]
        # ASS 用百分之一秒。重音若落在帧中间，仍应在同一帧切到新字幕。
        first, past = frame(a), math.ceil(b * FPS - 1e-9)
        if i < len(tl["subtitles"]):
            past = min(past, frame(tl["subtitles"][i]["start_s"]))
        need(first < past, "字幕不到一帧，请合并相邻短句。")
        on, off = (idx * 100 // FPS / 100 for idx in (first, past))
        ass.append(f"Dialogue: 0,{stamp(on)},{stamp(off)},Town,,0,0,0,,{{\\pos(540,1500)}}{sub['styled']}\n")
        srt.append(f"{i}\n{stamp(a, True)} --> {stamp(b, True)}\n{sub['text']}\n\n")
    (out / "captions.ass").write_text("".join(ass), encoding="utf-8-sig")
    (out / "captions.srt").write_text("".join(srt), encoding="utf-8-sig")


def compile_timeline(root, table=None):
    assets, script, plan = check(root)
    if table is None:
        table = load(root / "timings.json")
    wav = root / "voice.wav"
    need(wav.is_file() and table["voice_sha256"] == digest(wav),
         "缺少配音，或换了配音。请用同一版 voice.wav 重做词表。")
    with wave.open(str(wav), "rb") as audio:
        need(audio.getframerate() == table["sample_rate"] == SR, "请先统一成 48000 Hz 的 WAV。")
        samples = audio.getnframes()
        need(len(audio.readframes(samples)) == samples * audio.getnchannels() * audio.getsampwidth(), "人声文件不完整。")
        envelope = mouth_envelope(audio, math.ceil(samples * FPS / SR)) if 30*SR <= samples <= 90*SR else []
    length = samples / SR
    total = math.ceil(samples * FPS / SR)
    need(30 <= length <= 90, f"人声总长 {length:.3f} 秒。请改写后重录，目标 30–90 秒。")
    beats, events, subs = [], [], []
    need([t["id"] for t in table["beats"]] == [b["id"] for b in plan["beats"]], "词表的七拍缺失或乱序。")
    last = 0.0
    for b, line, measured in zip(plan["beats"], script["lines"], table["beats"]):
        k, ticks = b["id"], measured["words"]
        need(len(ticks) == len(b["words"]), k + " 词数变化，请重做对齐。")
        for i, (t, word) in enumerate(zip(ticks, b["words"])):
            need(t["source"] in ("WordBoundary", "aligned", "manual"), k + " 存在估算时间，请用实际配音核对。")
            need(t["id"] == f"w{i}" and clean(t["text"]) == clean(word), f"{k} 的 w{i} 发生变化。")
            a, z = t["start_s"], t["end_s"]
            need(seconds(a) and seconds(z) and last <= a + 1e-7 and a < z <= length + 1e-7,
                 f"{k} 的 w{i} 时间倒退、重叠或越界。")
            need(seconds(t.get("stress_s", a)) and a <= t.get("stress_s", a) < z, k + " 重音不在词内。")
            if k == "b6" and i == 0:
                need(.4 - 1e-7 <= a - last <= .6 + 1e-7, f"反转前实测停了 {a-last:.3f} 秒，要在 0.4–0.6 秒内。")
            last = z
        if k == "b1":
            need(last <= 3, "镇规没在前三秒内说完，请缩短第一拍。")
        first = 0 if not beats else frame(ticks[0]["start_s"])
        by_id = {t["id"]: t for t in ticks}
        for e in b["events"]:
            t = by_id[e["anchor"]]
            lead = e.get("pre_roll_s", 0)
            impact = t.get("stress_s", t["start_s"]) if lead else t["start_s"]
            hit = frame(impact)
            start = hit - round(lead * FPS)
            need(start >= 0 and hit < total, k + " 动作没有起手空间，请前移镜头或重排台词。")
            first = min(first, start)
            events.append({**e, "beat":k, "start_frame":start, "hit_frame":hit,
                           "time_s":impact, "sample":math.floor(impact * SR + 1e-7)})
        if beats:
            need(first > beats[-1]["start_frame"] and
                 all(e["hit_frame"] < first for e in events if e["beat"] == beats[-1]["id"]),
                 k + " 提前动作撞到上一个镜头，请调整分镜。")
            beats[-1]["end_frame"] = first
        beats.append({"id":k, "camera":b["camera"], "start_frame":first, "end_frame":total})
        j = 0
        for piece in line["say"]:
            begin, count = j, 0
            while count < len(clean(piece)):
                count += len(clean(ticks[j]["text"]))
                j += 1
            subs.append({"text":piece, "start_s":ticks[begin]["start_s"], "end_s":ticks[j-1]["end_s"],
                         "styled": caption(piece, ticks[begin:j], b["highlight"])})
    for i, sub in enumerate(subs):
        limit = subs[i+1]["start_s"] if i+1 < len(subs) else length
        sub["end_s"] = min(sub["end_s"] + .08, limit)
    shots = []
    for beat, b, measured in zip(beats, plan["beats"], table["beats"]):
        start, camera = beat["start_frame"], beat["camera"]
        ticks = {w["id"]:w for w in measured["words"]}
        for cut in b.get("cuts", []):
            end = frame(ticks[cut["anchor"]]["start_s"])
            need(start < end < beat["end_frame"], b["id"] + " 切镜挤在同一帧，或已越过本拍。")
            shots.append(dict(beat=b["id"], camera=camera, start_frame=start, end_frame=end))
            start, camera = end, cut["camera"]
        shots.append(dict(beat=b["id"], camera=camera, start_frame=start, end_frame=beat["end_frame"]))
    def pick(beat, camera, portion=.5, fallback=0):
        row = next((s for s in shots if s["beat"] == beat and s["camera"] == camera),
                   [b for b in beats if b["id"]==beat][fallback])
        return row["start_frame"] + round((row["end_frame"]-row["start_frame"]-1)*portion)
    impact = next((e["hit_frame"] for e in events if e.get("pre_roll_s")), pick("b2","duo"))
    preview = sorted(set([pick("b1","omen",.47), pick("b2","lan_wave",.48), impact,
                          pick("b4","li_face"), pick("b6","reveal",.67), pick("b7","ending",.53)]))
    need(4 <= len(preview) <= 6, "请另选 4–6 张有代表性的预览。")
    return {**assets["format"], "total_frames":total, "duration_s":length,
            "beats":beats, "shots":shots, "events":events, "subtitles":subs, "preview_frames":preview,
            "mouth_envelope":envelope}
