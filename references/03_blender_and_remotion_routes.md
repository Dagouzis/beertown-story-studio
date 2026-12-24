# 03　选路、预演、出片

给创作者讲一句就够。“电脑里有 Blender，我就让它搭景。想边看边改，咱就走浏览器那条路。两边都先看六张图，哪儿穿帮只修哪儿。”

## 先确认能做哪一步

只读检查能否创建本集文件、运行命令、查看图像和试听。不要把产品名当成权限。Blender 能用且无偏好就选 A，用户指定网页路线或不装 Blender 就选 B。没有执行权就直接给文末的导演包。不因缺少某个网上服务改用视频模型。

| 共同准备 | A 增加 | B 增加 |
|---|---|---|
| Python 3.10+、带 `ass` 滤镜和 libx264 的 FFmpeg、ffprobe、可用的中文粗体、能写的独立目录 | Blender 4.5 LTS 为已测基线，更高版先跑预览核实 API | Node.js 与 npm、可用 Chromium 浏览器。示例用 Node 24，依赖锁在 `web/package-lock.json`，另查 [Remotion 许可](https://www.remotion.dev/license) |

助手先运行 `python --version`、`ffmpeg -version`、`ffprobe -version` 和 `ffmpeg -filters`。按路线查 `blender --version` 或 `node --version`、`npm --version`。命令找不到先查已有安装，可给当前进程设 `BLENDER`、`FFMPEG`、`FFPROBE`、`NODE`、`TOWN_BROWSER` 指向可执行文件。别把自己的电脑路径写回分发包。安装依赖、下载浏览器或联网配音前按实际权限办。

### 一次建好一集

下面是给助手跑的命令。以技能目录为起点，`../episode-01` 只是写法示例。实际请换到用户选定的、未占用的创作目录，别把成片放进技能发现目录。

```sh
python scripts/studio.py init ../episode-01
cd ../episode-01
python studio.py check
```

这会把四个输入样板、十个 Python 脚本和网页模板放入新目录。已有目录不会覆盖。无声时 `check` 只查素材和分镜。有声时继续检查是否为同版音频、逐词时间、前三秒、气口、总长和提前量。用[声音小册子](04_voice_audio_and_copyright.md)准备声音，再执行 `check`。缺声音时禁止伪造词表。

示例剧中 `lan/drop` 和 `parcel/open` 各一次，`li`、`lan` 各有一次 `look_up`。先按[视觉示范](05_visual_direction.md)选演员、布景和机位。两条路线共用 [blocking.py](../scripts/blocking.py)。换故事要按本集玩具箱修改共用场景、动作和镜头，再生成分镜。改演员、道具、特殊动作、摄像机、时长或白名单时，检查源代码里每个必需事件，更新取帧规则。清单负责核对引用，新增一个名字不会自动生成新的动作。

## A　Blender

1. 以 [plaza.py](../scripts/plaza.py) 为起点。在独立后台进程用 `--factory-startup`，拒绝覆盖打开的工程。以 Blender 4.5 的 `BLENDER_EEVEE_NEXT` 搭直边长方体身体和窄圆边柱头，视线朝 −Y，Z 向上。脚底贴地，转轴放肩、髋、箱盖铰链。先按绝对帧求姿态，再叠短回弹和眨眼，跳到任意帧都要得到同一画面。
2. 竖屏蓝天、方云、浅米石砖、格窗店屋、旗串和远楼。近景能看清布纹，前后景靠光影和焦点分开。让明暗分界落在脸外。发光和景深不能淹掉眉眼。示例用 Standard，若改 AgX 请看排错表。
3. 运行 `python studio.py preview`。调度器先编译 `timeline.json` 和字幕，再以 540×960、16 采样渲染六张图并烧字幕供审核。4.5 正式档为 1080×1920、24 采样。5.x 分支选 Cycles，预览 10、正式 20 采样，暂不接入 4.5 的合成节点。这个分支未做版本实测，先核对接口和效果。帧号从 1 开始，`frame_0001.png` 对应时间零。禁止直接越过检查调用底层全帧开关。
4. 通过下方门禁才运行 `python studio.py export --heard --seen --cleared`。助手负责替用户管命令，不能预先填入未经确认的标志。

## B　Three.js + Remotion

[网页样板](../templates/web/src/index.jsx) 用 ThreeCanvas。与 Blender 一致，Z 向上，人物面朝 −Y。局部旋转在 Blender 用 XYZ，在 Three.js 传同一组弧度并设 `ZYX`。每帧先恢复默认姿态，再应用这一帧的变化。水平画幅 36 mm，网页端按宽高比换成垂直视场角。全局 `useCurrentFrame()` 从 0 开始。用绝对帧驱动起跳、落箱、镜头和粒子，随机数固定种子。避免 `Date.now()`、累加帧差和独立播放循环。在局部 Sequence 内要换回全片帧。具体见 [ThreeCanvas](https://www.remotion.dev/docs/three-canvas)。

在本集目录中，装好依赖后先出静帧。首次启动前设好本机 Chrome 路径可减少浏览器下载。Windows 如遇 PowerShell 拦截脚本，可用 `npm.cmd`。

```sh
npm ci --prefix web --ignore-scripts --no-fund --no-audit
python studio.py preview --route b
npm --prefix web run studio
```

`preview` 生成 `web/timeline.json` 与 `web/scene.json`。前者含镜头、字幕和音频时钟，后者含模型与逐帧姿态。随后对 `Town` 组件按帧调用 [still](https://www.remotion.dev/docs/cli/still)。Studio 是浏览器里的**无声画面工作台**，拖进度条看动作、改构图。正式字幕看 `check_*.png`，声音另听。修改后重跑预览。通过门禁后执行 `python studio.py export --route b --heard --seen --cleared`，先用 [render](https://www.remotion.dev/docs/cli/render) 输出 PNG 序列，按零基 `element-*` 的数字顺序校验和改名，最后用系统 FFmpeg 合成双版。这样可以跳过部分电脑上无法运行的 Remotion 内置编码器。预留足够的序列帧空间，1080×1920 每一千帧可能占用数 GB。

若 Webpack 报 `output.path` 含 `!`，换不带感叹号的工程目录。随包工具在系统临时路径含 `!` 时会为子进程使用本集的 `web/.render-cache`。直接开 Studio 时也要让 TMP、TEMP 指向不带感叹号的可写目录。WebGL 黑屏先确认浏览器可用，示例 CLI 使用 `--gl=swangle`，不要先跑全片。

## 预览门禁

**没有通过就不渲全片。** 两条路线都查 4–6 张实际渲染图。示例抽开场巨物、小蓝挥手、精确接触、栗子反应、小快递员露脸和结尾巨物。不同故事自己改选帧。连续运动有疑问再做局部小样，单张静帧证明不了整段动作。

- 看 `preview-*/check_*.png`，对照无字底图。脸朝哪？手有没有被墙、箱子或画幅截断？灯有没有把眼睛打黑？脚和箱底有没有陷入地面？飞屑是否从外圈出来？
- 在手机尺寸叠平台界面检查。字幕居中偏下。1080×1920 以 `(540,1500)` 为字心，微软雅黑粗体 109、近黑描边 9、阴影 4，单行通常 4–8 字。普通字白色，提示和反转用金黄，危险用偏粉的红。实际以字宽与目标平台遮挡为准。长句拆开，别挤到人脸上。
- 写下“哪一帧／哪儿有问题／怎么改／复看结果”。`review.json` 是预览版本记录。`--heard` 表示真的听过，`--seen` 表示真的看过并通过，`--cleared` 表示已核对使用权。不能听或看时，请创作者代审相关项目。文件指纹只能检查版本，代替不了判断。
- 复查混音、画面、字幕和脚本是同一版。改了任何影响成片的输入都重做预览。若换了字体文件、程序版本或外部素材，就算指纹相同也要复查。

### 出片再验一次

在新 `output-*` 目录检查干净版 `clean.mp4`、高亮版 `captioned.mp4`、`captions.srt`、`captions.ass`、`sheet.jpg` 和 `quality.json`。干净版保留声音。逐号查序列帧，不只数文件。两版从同一画面源编码。用 ffprobe 核实 H.264、yuv420p、1080×1920、恒定 30 fps、AAC 48 kHz、帧数与 30–90 秒实长，音画尾差不超过一帧。听片头、撞击、反转和末尾，确认无截字、爆音或错位。未验证的项目如实列出。

## 七条排错

前六条整理自 BeerTownTutorial 的本机实测，最后一条是图标补充。数值只作起点。

| 看到什么 | 先怎么修 | 怎么验 |
|---|---|---|
| ① “乐”读错、感叹号后卡住 | 用明确短语，改朗读稿和断句。英文拼写留给字幕 | 重听问题句和相邻两句，重做词表 |
| ② Blender 4.5 中 `use_bloom` 不存在 | 停用旧开关。合成器新建 `CompositorNodeGlare`，用下面的输入插口设值 | 渲一帧，确认灯边有光且脸清楚 |
| ③ 想抬头却看鞋 | 面朝 −Y、局部 X 轴未反转时，抬头用负角，如 −24° | 侧面查鼻尖朝向，再看正机位 |
| ④ AgX 把红字映成珊瑚粉 | 压深红色基色，降 Emission。原例文字约 0.35、警示圈约 1.55 | 在最终色彩管理下对比白背景和阴影 |
| ⑤ 压扁后一团头发 | 让髋部仰面转约 −86°，沿厚度压扁，调高度贴地。箱子移开或回弹，碎块在底边外圈 | 俯视仍然看得见脸、衣服和地面接触 |
| ⑥ Windows 找不到 ASS 或字幕是方框 | 转义盘符，指定字体目录和实际存在的中文粗体，保存 UTF-8。通过 libass 日志看命中的字体 | 烧一张含“镇、乐、得”的图，用眼读出来 |
| ⑦ 单色 Emoji 变豆腐块 | 改成小立方体、几何标牌或内联彩色 SVG。先栅格化再合成，不把 SVG 塞进 ASS | 换台机器也不依赖某套表情字体 |

```python
# Blender 4.5，节点树 tree 已建好，把它接在 Render Layers 和 Composite 之间。
glare = tree.nodes.new("CompositorNodeGlare")
glare.glare_type = "FOG_GLOW"
for name, value in {"Threshold": 1.45, "Strength": 0.45, "Size": 0.65}.items():
    glare.inputs[name].default_value = value
```

用参数数组把下面整段作为 `-vf` 的**一个参数**。示例是滤镜收到的最终字符串。Windows 转正斜杠、盘符冒号前加一个反斜杠。ASS 的 Fontname 写 `Microsoft YaHei`、Bold 写 `-1`，系统须有微软雅黑粗体。其他系统选已安装且可用的中文粗体，同步指定 `--font`。复杂路径优先把工作目录设为工程目录，用相对文件名。

```text
ass=filename='D\:/Town/captions.ass':fontsdir='C\:/Windows/Fonts'
```

## 导演包

没有执行权就直接给齐下面五样。不让创作者先学会编程。

1. 先给玩具箱 JSON，标明哪些来自用户、哪些脚本现场搭。再给七拍表，逐句对应“嘴里说什么／谁在哪儿动／哪个词触发／镜头看哪儿”。
2. 给干净口播稿、分镜 JSON、空词表格式、配音操作和取词时间办法。未录音的时间都写“待录”，不输出伪精确 SRT。
3. 给**一份本集完整可运行的入口**，默认 `make_town.py`，能自动建目录、检查依赖、从声音提取实测词表、生成本集场景和字幕、先预览后导出。已有录音就给可执行的中文对齐或波形标注办法，不能让用户手写 JSON。可把本集 JSON 和 Blender 脚本作为字符串内嵌，也可把所有必需文件一并给全。若只支持文字，按文件名给完整代码块。不能用省略号、远程拉取未知脚本、只给伪代码，或要求用户自行补依赖文件。列明需要安装的软件和只需执行的一条预览命令。缺音频时入口应说明把录音放哪里，再停下。
4. 给剪映步骤。新建 9:16 项目，导入干净版，保留已有声音。换独立混音就先静音原轨，把同版混音贴零点。导入 SRT，检查第一句、第二声“快跑”、撞击和尾句。调粗字、描边、安全区。若用了已烧字版本，别再导入字幕。导出 1080×1920、30 帧，回看一次。
5. 告诉用户哪些已写好、哪些需要在电脑上跑。让他只回传具体报错、试听判断或预览图。拿到材料从卡住的步骤接着做。

## 参考实现

- [Town Story Engine](https://github.com/CocajolaOffical/town-story-engine) 提供 Blender 生产流程参考。[英文分镜解析器](https://github.com/CocajolaOffical/town-story-engine/blob/main/bounce/tools/plan_story.py#L25-L94) 的切词与默认帧率不直接套入中文工程。
- [Roblox Reels Skill](https://github.com/playlikemen/roblox-reels-skill) 提供 Three.js + Remotion 思路。检查其[英文对齐脚本](https://github.com/playlikemen/roblox-reels-skill/blob/main/skills/roblox-reels/scripts/words.py)和[第三方说明](https://github.com/playlikemen/roblox-reels-skill/blob/main/THIRD_PARTY_NOTICES.md)。本包不带该仓库的媒体。
- [laSenu 的规则与排错 Skill](https://github.com/laSenu/roblox-in-this-town) 使用 Roblox Studio MCP，可参考机位与预审方法。运行此包不需要它。
- 本机中文工程 BeerTownTutorial 的 `01_generate_tts_plan.py`、`02_build_and_render.py`、`03_synthesize_audio_mix.py`、`04_compose_deliverables.py` 分别提供中文词界与裁切、六帧预演、按动作锚点分轨、双版字幕和九宫格的实践依据。配套两版教程提供口语表达及六项实录。这里采用独立脚本和新故事，无需原工程或其目录。
