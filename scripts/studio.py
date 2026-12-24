"""给创作者的本地入口。示范工程与技能包分开，新建工程不会覆盖已有目录。"""
import argparse
import os
import shutil
import subprocess
import sys
import uuid
import wave
from pathlib import Path

from timing import FPS, SR, check, compile_timeline, digest, dump, load, need, subtitles

STAGE = ["forms.py", "cast.py", "district.py", "mailbeast.py", "blocking.py", "setpieces.py"]


def run(cmd, cwd, capture=False):
    result = subprocess.run([str(p) for p in cmd], cwd=cwd, check=True,
                            stdout=subprocess.PIPE if capture else None)
    if capture:
        return result.stdout.decode("utf-8", "replace")


def exe(name):
    value = os.environ.get(name.upper()) or shutil.which(name)
    need(value, f"找不到 {name}，请让助手设置 {name.upper()} 为它的完整路径。")
    return value


def init(root):
    here = Path(__file__).resolve().parent
    templates = here.parent / "templates"
    need(templates.is_dir(), "请用技能包 scripts 里的 studio.py 新建工程。")
    root.mkdir(parents=True, exist_ok=False)
    for path in sorted(templates.glob("*.template.json")):
        shutil.copyfile(path, root / path.name.replace(".template", ""))
    for name in STAGE + ["plaza.py", "studio.py", "timing.py", "voice.py"]:
        shutil.copyfile(here / name, root / name)
    shutil.copytree(templates / "web", root / "web", ignore=shutil.ignore_patterns("node_modules", "dist"))
    check(root)
    print("小镇已备好，下一步请选配音。工程在", root)


def place_effect(root, peak, cleared):
    """只剪接已有、已获准使用的单次撞击音。绝不在这里合成音乐。"""
    from array import array
    need(cleared, "先确认 impact.wav 可以用于本片。")
    tl = compile_timeline(root)
    hits = [e["sample"] for e in tl["events"] if e.get("pre_roll_s")]
    need(hits, "本集没有撞击。")
    effect = root / "impact.wav"
    with wave.open(str(effect), "rb") as fx:
        need((fx.getframerate(), fx.getnchannels(), fx.getsampwidth()) == (SR, 1, 2),
             "请用 48 kHz、单声道、16 位 PCM 的单次音效。")
        pcm = array("h", fx.readframes(fx.getnframes()))
    if sys.byteorder == "big":
        pcm.byteswap()
    need(pcm and any(pcm), "音效是空的或全静音。")
    if peak is None:
        peak = max(range(len(pcm)), key=lambda i: abs(pcm[i]))
    need(0 <= peak < len(pcm), "音效峰值不在文件内。")
    parts = ["[0:a]volume=0.82[v]"]
    inputs, layers = ["-i", "voice.wav"], "[v]"
    for i, target in enumerate(hits, 1):
        trim, delay = max(0, peak - target), max(0, target - peak)
        inputs += ["-i", "impact.wav"]
        parts.append(f"[{i}:a]atrim=start_sample={trim},asetpts=PTS-STARTPTS,adelay={delay}S:all=1,volume=0.17[s{i}]")
        layers += f"[s{i}]"
    parts.append(f"{layers}amix=inputs={len(hits)+1}:duration=first:normalize=0[out]")
    need(not (root/"mix.wav").exists(), "已有混音，请先给原版另存一份或新建工程。")
    ff(root, *inputs, "-filter_complex", ";".join(parts), "-map", "[out]", "-ar", SR, "-c:a", "pcm_s16le", "mix.wav")
    dump(root/"mix-info.json", {"sources":{n:digest(root/n) for n in ["voice.wav","timings.json","plan.json","impact.wav"]},
                               "peak":peak, "targets":hits, "output":digest(root/"mix.wav")})
    print("已把现有音效的峰值贴到落点。请听 mix.wav，确认重音清楚、没有盖住人声。")


def movie_inputs(root):
    mix = root / "mix.wav"
    if mix.exists():
        if (root/"mix-info.json").exists():
            info = load(root/"mix-info.json")
            need(info["output"] == digest(mix) and all(digest(root/name)==value for name,value in info["sources"].items()),
                 "自动混音或原料已变，请为新版本重新混音。")
        with wave.open(str(mix), "rb") as m, wave.open(str(root / "voice.wav"), "rb") as v:
            need(m.getframerate() == SR and m.getnframes() == v.getnframes(),
                 "混音的开头、长度和采样率必须与配音一致。")
        return mix
    return root / "voice.wav"


def snapshot(root, route, font):
    files = STAGE + ["assets_manifest.json", "script.json", "plan.json", "timings.json",
             "voice.wav", "studio.py", "timing.py", "timeline.json", "captions.ass", "captions.srt"]
    if route == "a":
        files += ["plaza.py"]
    else:
        files += ["web/package.json", "web/timeline.json", "web/scene.json"]
        files += [p.relative_to(root).as_posix() for p in sorted((root/"web"/"src").rglob("*")) if p.is_file()]
        if (root/"web"/"package-lock.json").exists():
            files += ["web/package-lock.json"]
    if (root/"mix.wav").exists():
        files += ["mix.wav"]
    return {"route":route, "font":font, "files":{name:digest(root / name) for name in files}}


def ff(root, *args):
    run([exe("ffmpeg"), "-nostdin", "-hide_banner", "-loglevel", "error", "-n", *args], root)


def ass_filter():
    result = "ass=filename='captions.ass'"
    if os.name == "nt":
        fontdir = (Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts").as_posix()
        result += ":fontsdir='" + fontdir.replace(":", r"\:") + "'"
    return result


def render(root, folder, tl, route, full):
    if route == "a":
        run([exe("blender"), "-b", "--factory-startup", "--python-exit-code", "1",
             "-P", root / "plaza.py", "--", "--timeline", root / "timeline.json",
             "--out", folder, *(["--full"] if full else [])], root)
    else:
        web = root / "web"
        cli = web / "node_modules/@remotion/cli/remotion-cli.js"
        need(cli.is_file(), "请先在本集 web 文件夹安装依赖，再开网页预览。")
        base = [exe("node"), cli]
        opt = ["--gl=swangle"]
        # Webpack 会把感叹号解释为 loader 分隔符。只改这个进程的临时目录。
        need("!" not in str(web), "请把网页工程放入不带感叹号的路径。")
        if any("!" in os.environ.get(key, "") for key in ("TMP", "TEMP", "TMPDIR")):
            cache = web / ".render-cache"
            cache.mkdir(exist_ok=True)
            for key in ("TMP", "TEMP", "TMPDIR"):
                os.environ[key] = str(cache)
        if os.environ.get("TOWN_BROWSER"):
            opt.append("--browser-executable=" + os.environ["TOWN_BROWSER"])
        if full:
            # 两路都交给同一套系统 FFmpeg 合成，避免浏览器端二次有损编码。
            frames = folder / "web-frames"
            run([*base, "render", "src/index.jsx", "Town", frames, "--sequence",
                 "--image-format=png", "--concurrency=1", *opt], web)
            files = sorted(frames.glob("element-*.png"), key=lambda p:int(p.stem.split("-")[-1]))
            need([int(p.stem.split("-")[-1]) for p in files] == list(range(tl["total_frames"])),
                 "网页出图序号缺失，请检查 web-frames。")
            for i, path in enumerate(files, 1):
                path.rename(folder / f"frame_{i:04d}.png")
        else:
            for f in tl["preview_frames"]:
                run([*base, "still", "src/index.jsx", "Town", folder / f"frame_{f+1:04d}.png",
                     f"--frame={f}", *opt], web)


def preview(root, route, font):
    tl = compile_timeline(root)
    dump(root / "timeline.json", tl)
    if route == "b":
        dump(root / "web/timeline.json", tl)
        run([sys.executable, "-B", root / "blocking.py"], root)
    subtitles(tl, root, font)
    listen = movie_inputs(root)
    folder = root / ("preview-" + uuid.uuid4().hex[:8])
    folder.mkdir()
    state = snapshot(root, route, font)
    render(root, folder, tl, route, False)
    pictures = {}
    for f in tl["preview_frames"]:
        source = folder / f"frame_{f+1:04d}.png"
        target = folder / f"check_{f+1:04d}.png"
        # 静帧从零时刻读入，先把 PTS 放回本集的时间线上再烧字幕。
        ff(root, "-framerate", FPS, "-i", source, "-vf",
           f"scale=1080:1920,setpts=PTS+{f},{ass_filter()},setpts=PTS-STARTPTS,scale=540:960",
           "-frames:v", "1", "-update", "1", target)
        pictures[target.relative_to(root).as_posix()] = digest(target)
    need(state == snapshot(root, route, font), "预览时修改了工程，请重新预览。")
    dump(root / "review.json", {"state":state, "pictures":pictures})
    print("先听", listen, "，再看", folder, "里的 check 图。文件名从 1 开始。")
    print("请逐张核对脸、灯光、遮挡、穿模、字幕和动作，拿不准就先修。")


def gate(root, route, font, tl, args):
    need((root / "review.json").exists(), "先出预览。")
    data = load(root / "review.json")
    need(data["state"] == snapshot(root, route, font), "配音、字幕、场景或路线变了，请重做预览。")
    need(tl == load(root / "timeline.json"), "时间表不是这版，请重做预览。")
    expected = {f"check_{i+1:04d}.png" for i in tl["preview_frames"]}
    pics = data["pictures"]
    need(len(pics) == len(expected) and {Path(n).name for n in pics} == expected and
         all((root / n).resolve().is_relative_to(root) and (root/n).is_file() and
             digest(root/n) == d for n, d in pics.items()), "预览图缺失或已更换，请重做预览。")
    need(args.heard and args.seen and args.cleared, "请先实际听过、看过，确认素材可用，再交付。")
    need(any(tl["mouth_envelope"]), "人声轨全静音或几乎听不见。请检查原声，重新对齐并预览。")


def probe(root, path, tl):
    import json
    raw = run([exe("ffprobe"), "-v", "error", "-show_streams", "-show_format",
               "-of", "json", path], root, capture=True)
    result = json.loads(raw)
    video = next(x for x in result["streams"] if x["codec_type"] == "video")
    audio = next(x for x in result["streams"] if x["codec_type"] == "audio")
    from fractions import Fraction
    need((video["width"], video["height"], video["codec_name"], video["pix_fmt"]) ==
         (1080,1920,"h264","yuv420p") and Fraction(video["avg_frame_rate"]) == FPS and
         int(video["nb_frames"]) == tl["total_frames"], "视频尺寸、编码或帧数不对。")
    need(audio["codec_name"] == "aac" and int(audio["sample_rate"]) == SR and
         abs(float(audio["duration"]) - tl["duration_s"]) <= 1/FPS and
         abs(float(video["duration"]) - float(audio["duration"])) <= 1/FPS + 1e-5 and
         30 <= float(result["format"]["duration"]) <= 90, "成片时长或声音不对，请检查封装。")
    return {"frames":int(video["nb_frames"]), "video_s":float(video["duration"]),
            "audio_s":float(audio["duration"]), "fps":FPS}


def compose(root, folder, tl, route):
    total = tl["total_frames"]
    need(all((folder / f"frame_{i:04d}.png").is_file() for i in range(1, total + 1)),
         "中途漏帧，请补齐后再合成。")
    source = ["-framerate", FPS, "-start_number", "1", "-i", folder / "frame_%04d.png"]
    report = {}
    for name in ("clean", "captioned"):
        dest = folder / (name + ".mp4")
        filters = ["-vf", ass_filter()] if name == "captioned" else []
        ff(root, *source, "-i", movie_inputs(root), "-map", "0:v:0", "-map", "1:a:0", *filters,
           "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac",
           "-ar", SR, "-b:a", "192k", "-movflags", "+faststart", dest)
        report[name] = probe(root, dest, tl)
    picks = set(tl["preview_frames"])
    for i in range(1, 21):
        if len(picks) == 9:
            break
        picks.add(total * i // 21)
    expr = "+".join(f"eq(n\\,{f})" for f in sorted(picks))
    ff(root, "-i", folder / "captioned.mp4", "-vf", f"select={expr},scale=270:480,tile=3x3",
       "-frames:v", "1", "-update", "1", folder / "sheet.jpg")
    for name in ["captions.srt", "captions.ass"]:
        shutil.copyfile(root / name, folder / name)
    dump(folder / "quality.json", report)
    print("已生成两版影片和九宫格，最后请在手机尺寸看一遍。", folder)


def main():
    parser = argparse.ArgumentParser(description="小镇短剧开拍工具")
    parser.add_argument("step", choices=["init", "check", "edge", "align", "ingest", "mix", "preview", "export"])
    parser.add_argument("--source", choices=["aligned","manual","WordBoundary"], default="aligned")
    parser.add_argument("--peak-sample", type=int)
    parser.add_argument("folder", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--route", choices=["a","b"], default="a")
    parser.add_argument("--font", default="Microsoft YaHei" if os.name == "nt" else "Noto Sans CJK SC")
    parser.add_argument("--voice", default="zh-CN-XiaoxiaoNeural")
    parser.add_argument("--rate", default="+8%")
    for name in ("online", "heard", "seen", "cleared"):
        parser.add_argument("--" + name, action="store_true")
    args = parser.parse_args()
    root = args.folder.resolve()
    if args.step in ("preview","export") and root != Path(__file__).resolve().parent:
        for name in ("studio.py","timing.py"):
            need((root/name).is_file() and digest(root/name)==digest(Path(__file__).resolve().with_name(name)),
                 "本集工具和入口版本不一致。请切换到本集目录，用本集 studio.py 运行。")
    if args.step == "init":
        init(root)
    elif args.step == "check":
        check(root)
        if (root / "voice.wav").exists() or load(root / "timings.json")["beats"]:
            tl = compile_timeline(root)
            print("配音与词表能对上，时长", round(tl["duration_s"], 3), "秒，共", tl["total_frames"], "帧。")
        else:
            print("素材、台词和分镜引用已核对。还没有配音，时长和画面待查。")
    elif args.step == "ingest":
        from voice import ingest
        ingest(root, args.source)
    elif args.step in ("edge","align"):
        from voice import build
        need(args.step != "edge" or args.online, "这条路会把台词送到在线语音服务。需创作者选用后才加 --online。")
        build(root, args.step == "edge", args.voice, args.rate)
    elif args.step == "mix":
        place_effect(root, args.peak_sample, args.cleared)
    elif args.step == "preview":
        preview(root, args.route, args.font)
    else:
        tl = compile_timeline(root)
        gate(root, args.route, args.font, tl, args)
        exe("ffmpeg"), exe("ffprobe")
        folder = root / ("output-" + uuid.uuid4().hex[:8])
        folder.mkdir()
        render(root, folder, tl, args.route, True)
        gate(root, args.route, args.font, tl, args)
        compose(root, folder, tl, args.route)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, StopIteration, IndexError,
            subprocess.CalledProcessError, wave.Error) as error:
        sys.exit(f"先停在这一步。{error}")
