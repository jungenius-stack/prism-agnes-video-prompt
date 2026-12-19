---
name: prism-agnes-video-prompt
description: "Prism-rule variant of agnes-video-prompt for Agnes Video 2.5 / 2.5 Flash, delivered API-ready. Use when the user explicitly asks for the prism rule version (棱镜版) of an Agnes video prompt; for the official three-part rule use agnes-video-prompt instead. Rule layer: official three-part shell (参考素材说明＋核心创意＋画面过程说明) plus six-section coverage split static/dynamic — static dims (主体与场景/视觉风格/一致性要求) written once in a 【全局设定】 block, dynamic dims (动作与变化/镜头语言/声音与节奏) in each time-axis segment; guide constraints preserved (per-shot positive＋negative, ▍blocks, dialogue/text verbatim, 切镜一致性, 一镜到底, lyrics). Language follows the subject matter: Chinese subject → all-Chinese body AND labels; no mixed label/body. API delivery must use <Picture N>/<Audio N> — the guide's web syntax @图片N never binds (lint R055 hard-fails it). Lint adds prism-only R053/R054 and length hint R056; a 5-dimension quality rubric is on-demand, not default. Writes prompt text and API payloads only; never calls the generation API."
description_zh: "agnes-video-prompt 的棱镜版（Prism）独立技能，为 Agnes Video 2.5 / 2.5 Flash 编写与审查提示词，默认 API 就绪。与官方三段式技能唯一区别＝提示词规则层为棱镜版：官方三段壳（参考素材说明＋核心创意＋画面过程说明）＋六段式覆盖按静态/动态拆分——静态三维（主体与场景/视觉风格/一致性要求）进【全局设定】块写一次；动态三维（动作与变化/镜头语言/声音与节奏）进时间轴每段正向；保留指南全部约束（每段正向＋反向、▍块、台词/文字原文、切镜一致性、一镜到底、音频歌词）。与 agnes-video-prompt 同源但已分叉（v0.40.0 起以下改动只在棱镜版，原版仍是旧口径：默认英文、无 R055）：①语言跟随题材——中文题材（台词/画面文字为中文，或用户用中文提需求）正文与标签全用中文，对齐官方全中文案例；英文题材或用户明示才全英文；不做中英混排（依据见 references/language-strategy.md）；②机检新增 R055——API 交付必须用 <Picture N>/<Audio N>，指南正文的网页端 @图片N 不会绑定素材（默认 --delivery api；只有判指南原文稿才用 --delivery web）。机检另有两条棱镜版专属提示 R053/R054。用户明确要棱镜版（Prism）规则时用本技能；要官方三段式时用 agnes-video-prompt。只写改提示词与 API 请求体，不调生成接口。"
agent_created: true
version: 1.0.0
---

# Agnes Video Prompt · Prism（棱镜版 · API 就绪）

把剧本、分镜想法或旧提示词，按**棱镜版规则**编译成 Agnes Video 2.5 / 2.5 Flash 能稳定执行、**可直接提交 API** 的提示词＋请求体。

> 本技能以 agnes-video-prompt 为底本，**提示词规则层换成棱镜版（三段壳 × 六维覆盖）**。⚠️ **棱镜版已领先原版，不再逐字节一致**：v0.40.0 起语言跟随题材、R055 交付通道硬闸、R016/R020/R033/R034 硬闸升级只在棱镜版做了；原版仍是旧口径（默认英文、无 R055），差异见 CHANGELOG「未同步项」。机检比原版多棱镜版专属 R053/R054（只在含【全局设定】时触发）＋交付通道 R055、长度 R056 与对应夹具；其余 52 条与原版同一份代码。原技能保持官方三段式不变。
> 实验溯源：2026-11-24 用户 6 题材 ×2 规则 ×3 seed 共 36 段盲评，T≈F（T−F −3.7，p=0.62，未检出显著差异）——棱镜版未检出优势也未检出劣势，按需选用。

## 约束来源（与原技能一致）

- **提示词约束最高来源＝官方《Agnes Video 2.5 提示词模板指南》v1.0**，全量逐字继承于 `references/template-guide.md`。棱镜版继承其全部硬约束，只改组织方式。
- **API 传输格式以官方 Flash 集成文档为准**（`references/api-reference.md`）。
- 写提示词前**先读 `references/template-guide.md`**。

## 本技能的提示词规则＝棱镜版

设计原理：三段公式提供执行轴（素材绑定＋全局锚点＋时间轴正向反向）；六段式提供覆盖轴（六维零遗漏）。**继承官方三段式的全部约束，叠加六维覆盖＋静态/动态分层。** 六要素在棱镜版里按静态/动态重排（①④⑥→【全局设定】，②③⑤→时间轴），**不按官方 1→6 线性顺序**；官方原文是「建议按以下顺序描述」，非强制，重排是棱镜版的设计而非冲突。

```
【参考素材说明】  ← 同官方：<Picture N> 编号＋13用途＋锁特征＋音频歌词
【核心创意】      ← 同官方：五要素＋时长画幅（全局故事锚点）
【全局设定】      ← 六段式·静态三维，一次写清全程生效：
  主体与场景：人物/物体/环境/时间（六段①）
  视觉风格：光线/色彩/材质/写实程度/氛围（六段④）
  一致性要求：保持不变的主体外观/产品细节/构图（六段⑥）
【画面过程描述】  ← 同官方时间轴，每段正向覆盖六段式·动态三维：
  0–X秒：正向：[景别·镜头语言③][动作与变化②][环境光线][声音与节奏⑤]。反向：不要…。
  X–X秒：正向：[运镜][动作]，说："[台词原文]"。[声音]。反向：不要…。
  ▍[视角/连续性/风格]约束：…
  ▍声音：…。不要人声、对白、歌词和旁白。（或按需保留）
```
＋ 请求体 JSON（见 `assets/api-request-template.md`）。

**语言＝跟随题材（v0.40.0 起，本技能不再沿用原技能的「正文默认英文」）：**

- **中文题材 → 全中文正文**：台词/画面文字/歌词是中文，或用户用中文提需求时，正文与标签**都用中文**（官方 5 案例＋3 模式示例全是纯中文）。
- **英文题材或用户明示英文 → 全英文正文**，标签也用英文（`[Reference Materials]`/`[Core Idea]`/`[Visual Process]`，机检同样识别）。
- **不做中英混排**：标签与正文必须同语言。「中文标签＋英文正文」这种混排**没有任何官方先例**，只有用户明确要求时才用。
- **台词、画面文字、歌词一律原文照抄不翻译**（指南原则 2/7/10）。
- 依据与边界：官方无语言要求、API 无重写层、本机唯一干净语言对照（B4，n=3）未检出中文劣势——**语言不是已证的质量变量**，所以按题材走最省事、也最贴官方示例。完整证据分级见 `references/language-strategy.md`（该文件第一至三节的证据与已推翻说法全部保留，只改第四节落地规则）。

### 棱镜专属规则
1. 静态三维集中写一次（全局设定），不每段重复。
2. 动态三维进时间轴每段正向（动作＋镜头＋声音），逐帧可验收。**机检口径**：每段镜头语言（景别或运镜）＝R054 按段提示；动作＝R021 段内提示；声音官方为「需要时」，按段不设闸，**全文至少一处＝R020（v0.40.0 起是硬闸）**。
3. 反向约束保留（每段反向＋▍声音）——棱镜版相对纯六段式的增量。
4. 台词原文＋时长对齐＋跨shot「接着上个shot继续说」＋画内画外、文字原文、音频歌词、切镜一致性——全继承官方。
5. 一镜到底/多分镜择一：一镜到底时全局设定写「一镜到底」，画面过程不出现「镜头N」，景别变化靠运镜而非切镜。
6. 核心创意仍是一句话全局锚点，全局设定是其展开（不替代）。
7. 时长画幅：核心创意写「XX秒，XX:XX」＋请求体 seconds/aspect_ratio。
8. **【全局设定】在机检里是独立的一段**：它不算进【核心创意】，也不替核心创意"作证"——核心创意缺运镜/缺风格时，全局设定里写了「固定机位」「冷蓝色调」照样会提示缺要素。五要素、时长画幅、单段这几条只看【核心创意】自己的正文。

### 六维覆盖映射（必须全到；括号内是机检站点，缺维会被提示）

①主体与场景→全局设定（R053）｜②动作与变化→过程正向（R021）｜③镜头语言→过程正向（R018/R019 全文＋R054 按段）｜④视觉风格→全局设定（R053）｜⑤声音与节奏→过程正向＋▍声音（**R020 全文硬闸**）｜⑥一致性要求→全局设定（R053）。

R053 只看【全局设定】块内三行：`主体与场景：`/`视觉风格：`/`一致性要求：` 冒号后要写具体内容，「（略）」「同上」、留空、只留方括号占位都算空壳。英文行 `Subject & scene:` / `Visual style:` / `Consistency:` 同样认。

## 默认输出＝API 就绪（用户走 API 生成）

交付两件东西：**① prompt 字段文本**（按棱镜骨架组织，素材用 `<Picture N>/<Audio N>`）＋ **② 可直接 POST 的请求体 JSON**（`assets/api-request-template.md`）。占位符编号从 1 起、与 images/audios 上传顺序对应。

> ⚠️ **API 只认 `<Picture N>/<Audio N>/<Video N>`。** 指南正文（最高指示）通篇是网页端 `@图片1/@音频2/@视频3`，**照案例抄会静默失效**——参考图传了也不会绑定，本机链路没有适配层。写完一律用 `<Picture N>`，机检 R055 会在默认 `--delivery api` 下硬拦网页端写法。

### 提交前必过：硬闸（与机检同一套判据）

**全部写成「必须做什么」**（实测：长任务里「不要…」型约束的遵守率会从 73% 掉到 33%，而「必须…」型保持 100%——arXiv 2604.20911，4,416 次试验、12 个模型）：

| 必须做到 | 依据 |
|---|---|
| 三段齐全；有素材时写【参考素材说明】 | 指南 §一 |
| 每个占位符都写清用途与锁定特征 | 指南原则 3 |
| **至少写一处排除约束**：反向句（不要…）**或**正向排他（「街上空无一人，她是画面里唯一的人」／`the only person`） | 指南原则 4＋行业实证（Nova Reel 官方：否定词会得到相反结果） |
| 有台词就用引号写原文 | 指南原则 2 |
| 一镜到底与多分镜二选一 | 指南原则 6／§3.3 |
| 音频复刻/对口型时附完整歌词原文 | 指南原则 10 |
| **画面过程按时间轴分段，或按故事线分 ≥2 拍**（R016） | 指南 §2.3「按时间轴**或故事线**分段」（官方 9/9） |
| **全文至少写一处音效/环境声**（R020） | 指南 §2.3 正向第五项（官方 9/9） |
| **核心创意写上「X秒，Y:Z 横/竖版」**（R033/R034） | 指南 8/8 完整示例都写 |
| **占位符一律写 `<Picture N>/<Audio N>`**（R055） | 官方 API 文档：只绑定这种写法，`@图片N` 传了图也不绑定 |
| 参数只进请求体；Flash 写 720P、不传视频素材 | 官方 wiki 明文（写错就 400） |
| 模式互斥：text 纯文字／reference 带占位符／keyframe 写明首尾帧 | 官方模式互斥表（**需传 `--mode` 才判**） |

> 写之前先扫一遍；被机检打回再改，要多花一整轮。
> **交付前把这张表从头到尾再念一遍**（重述）——同一项研究里，在「安全轮深」之前重新注入约束可把遵守率拉回来。

## 三类模式（指南第四节＋API 互斥）

| 模式 | 要点 | API 媒体字段（互斥） |
|---|---|---|
| text 纯文字 | 无素材；文字更具体；大全景＋中景＋特写分层 | 无媒体；禁 first_frame/last_frame/images/audios/videos |
| keyframe 图生视频 | 单图说清首帧/尾帧；双图只补两帧间动作光影声音 | first_frame 和/或 last_frame（至少一）；禁 images/audios/videos |
| reference 多模态参考 | 人物图+场景图+音乐可同时，每个素材写清角色 | images 和/或 audios（至少一类）；禁 first_frame/last_frame/videos |

## API 传输层（与原技能一致，集成文档权威）

模型 agnes-video-2.5-flash（默认）/agnes-video-2.5；Base https://apihub.agnes-ai.com/v1；POST /v1/videos；Flash 仅 size="720P"、图≤5、音频≤3、视频不支持（400）；seconds 字符串"4"–"12"默认"5"；n=1；aspect_ratio 白名单 21:9/16:9/4:3/1:1/3:4/9:16 默认 16:9；查询 GET /agnesapi?video_id=<ID>&model_name=agnes-video-2.5-flash；判定只看 status+url；503 独立重试不扣额度；500 超时重新投递。详见 `references/api-reference.md`。**只产出 prompt＋请求体，不调 API**（调用由 agnes-video-gen 负责）。

## 用户预设（与原技能一致）

固定妆造站位/黄金时刻16:9/微表情呼吸节奏；禁运镜变焦切镜换脸漂移穿模分身字幕Logo水印（`references/presets.md`）。用户禁运镜时核心创意运镜写「固定机位」、画面过程不写切镜。当轮明确指令可覆盖预设，但指南约束与 API 硬限制不可覆盖。

## B 级实测＝补充警告（与原技能一致）

情绪转折写情绪词／镜头预算给脸／**默认长度 1000–1500 字**（官方 8 个完整示例实测 929–1422 字；主流视频模型官方口径更短：即梦 ≤800 字、Nova Reel ≤512 字符、通义万相 ≤800 字符；超 1500 字机检 R056 提示）／语言无关（B4，**弱证据，见 `language-strategy.md` 第零节**）／慢动作≤3.5s／词密度≤200 软指南（`references/writing-rules.md`）。指南有明确规定处从指南。单模型同题材小样本，换题材未测。

> ⚠️ **B1「中文 1500–3000 字」不再作默认口径**：它来自单题材（仙侠打斗）小样本，未复验，且与官方示例长度和主流厂商官方上限相反。保留为该题材的本地发现，写长稿时自行判断。

## 质量量表（按需，不进默认工作流）

机检只管「结构对不对」，判不了「写得好不好」。**需要时**才读 `references/quality-rubric.md`：5 维 1–5 锚定（主体可辨／动作可拍／镜头可执行／声音可听／一致性可锁），维度全部对应官方条款。

- **三种用法**：生成前自评（任何一维 <3 分就只改那一维）／生成后成对盲评（只说哪稿更好，不报绝对分）／改规则后验收（机检数字没变但维度分掉了＝有副作用）。
- **不是闸**：不进 lint、不硬拦；1 分只代表「这一维没信息」，不是违规。
- **未校准**：锚点没用真实成片校准过，只能当同题材两稿的**相对信号**，不得声称与成片质量相关。
- **默认不读**：只有用户要求自评、做盲评、或改规则验收时才读——不许增加默认阅读量。

## 工作流

1. 读 `references/template-guide.md`（约束来源）→ 2. 定模式 → 3. 按棱镜骨架填（`assets/prism-template.md`：全局设定静态三维＋时间轴动态三维＋反向）→ 4. **对照上面硬闸表逐条自检一遍（重述）** → 5. 组装 API 请求体（`scripts/build_request.py`）→ 6. 机检 → 7. 人工盲评关键帧。
（可选，非默认）用户要求自评或要做 A/B 盲评时，才读 `references/quality-rubric.md` 按 5 维打分。

```
python3 scripts/lint_prompt.py prompt.txt --seconds 12 --format agnes --mode reference --delivery api --json
```
> `--delivery api` 是默认值（API 只认 `<Picture N>`），写出来是为了让「交付通道」这件事在命令里看得见；判指南原文/网页端稿时才用 `--delivery web`。
> Windows 用 `python`（或 `py -3`）替代 `python3`；从标准输入读用 `-`（跨平台），`/dev/stdin` 仅 POSIX 可用。文件可 UTF-8/BOM/CRLF，脚本会归一化。
> 人读去掉 `--json`：每条结果带 `[Rxxx]` ＋「判据/改法」两行（`--brief` 可关）；`--json` 只带编号，判据查 `references/lint-rules.md`。**别为搞懂规则去读 `lint_prompt.py`。**

**编辑纪律（不改质量、只省时间）**：

- 交付文件名一开始就定死（如 `段1_起手缠斗_12s.txt`），不写 `seg1.txt` 再改名。
- 同一文件整篇 `Write` 全流程最多 1 次（初稿）；之后只做定点 `Edit`：一次改一条，`old_string` 取 10–20 字唯一片段。禁止「重写一遍看看」。
- 多段机检一条命令跑完：`for f in 段*.txt; do python3 scripts/lint_prompt.py "$f" --seconds 12 --format agnes --mode reference --delivery api --json; done`，不要一段一段跑。
- 要改自己刚写的文件时，直接按已知内容写 `old_string`，不要为取锚点整篇回读。

机检 agnes：**硬闸表见上文「提交前必过」**（退出码 2）。**提示**（退出码 1）＝核心创意五要素、核心创意是否写成多行、景别/运镜/动作、台词密度、切镜句有没有景别与主体、画外音来源、空泛词有没有锚点、画面文字原文、音频复刻三件套、锁定是否太虚、B 级补充项；传了 `--mode` 时另有 4 条模式写法提示（keyframe 写切镜／双图只标一帧／有素材用途不像首尾帧、text 未做景别分层）。**「每段都写反向」不检查**（官方只有 2/9 逐段写）。**机检过≠成片好**。中英文段名都认（21 种写法，含 `**【核心创意】**\`、`## 核心创意`、`**[Core Idea]**`、反引号），英文否定子句先剥离；`--json` 的 `language`/`delivery` 键仅报告不作闸。**每条结果带 `[Rxxx]`（56 条），判据/改法查 `references/lint-rules.md`，别读 `lint_prompt.py` 源码。** 棱镜版专属两条提示：**【全局设定】静态三维缺失或空壳（R053）**、**某段正向没有任何景别/运镜（R054，仅段数≥2 时判）**——都只在含【全局设定】时触发。

> **工作台口径的边界**：外部编排器（工作台）调用时只传 `--seconds N --json`，不传 `--mode`，所以上面 3 条模式硬闸和 4 条模式提示在工作台里**不会运行**；工作台也不传 `--model`（按默认 `flash` 判）、不传 `--format`（三段/六段自动互认，h3 遗留格式认不出）、不传 `--delivery`（按默认 `api` 判——工作台的镜头写的是 `<Picture N>`，所以 R055 不会误伤）。需要这些结论时用命令行补参数再跑。

改过 `scripts/lint_prompt.py` 之后必须跑六条守卫，任一退出码非 0 不许发版：`python3 scripts/check_sites.py`（56 个检查站点逐个是否被执行到）、`python3 scripts/check_headers.py`（21 种段名写法 43 例，段名被识别且正文切得干净）、`python3 scripts/check_fixtures.py`（55 个夹具的 hard/warn 数与退出码仍等于文档记录值）、`python3 scripts/extract_official_examples.py --gate`（8 个官方完整示例 hard=0，警告集与基线一致；官方示例是网页端写法，脚本固定加 `--delivery web`）、`python3 scripts/check_rules_doc.py`（规则表对齐：`references/lint-rules.md` 必须等于 `lint_rules.py` 现生成内容，56 个 `[Rxxx]` 站点与注册表一一对应）、`python3 scripts/rule_utility.py`（留一法效用：逐条关掉规则看它改变了多少判定，零咬合的规则要么补夹具要么删）。棱镜版多四条：`evals/lint-fixtures/good_prism_global.txt` 必须保持 hard=0 warn=0，证明【全局设定】没被算进核心创意；`bad_prism_global_hollow`（0/1，R053）与 `bad_prism_seg_bare`（0/1，R054）各只报自己那一条；`bad_web_placeholder`（1/0，R055）只报交付通道那一条；`good_positive_exclusive`（0/0）与 `bad_prompt_too_long`（0/1，R056）分别钉住正向排他放行与长度提示。

## references / assets 地图

- **`references/template-guide.md` — 指南全量逐字继承（约束来源，先读）**
- **`references/core-idea.md` — 指南 §2.2 核心创意逐个落地（五要素/单段/时长画幅/内嵌占位符），与原技能一致**
- **`references/visual-process.md` — 指南 §2.3 画面过程逐个落地（正向五项/台词字每秒/切镜拆解/画外音），与原技能一致**
- **`references/shot-breakdown.md` — 指南 §3 镜头拆解（切镜三要素/跨shot台词/一镜到底互斥），与原技能一致**
- **`references/modes.md` — 指南 §4 三类模式写法（4.1 多模态/4.2 首尾帧/4.3 纯文字分层），与原技能一致**
- **`references/asset-tags.md` — 13 个素材用途标签逐个落地（写法＋字段映射＋Flash 可用性＋三处冲突），与原技能一致**
- **`references/language-strategy.md` — 语言策略（证据分级＋已推翻说法＋A/B 方案；v0.40.0 起第四节落地规则改为「跟随题材」，前三节证据未动）**
- **`references/lint-rules.md` — 56 条机检规则的判据＋改法（自动生成，别手改；按结果里的 `[Rxxx]` 查；R053/R054 棱镜版专属、R055 交付通道专属、R056 长度）**
- **`references/quality-rubric.md` — 质量量表（5 维 1–5 锚定，按需加载、未校准）：机检管下限、本表管上限；只在用户要求自评／做 A/B 盲评／改规则验收时读，默认工作流不读**
- `assets/prism-template.md` — **本技能默认模板（棱镜骨架）**
- `assets/api-request-template.md` — API 请求体（四模式，默认交付）
- `assets/agnes-three-part-template.md` / `assets/six-section-template.md` — 官方三段骨架／六段可选自检（与原技能一致）
- `references/api-reference.md` — API 格式权威
- `references/writing-rules.md` / `presets.md` / `pitfalls.md` / `methodology.md` — 与原技能一致
- `references/principles.md` / `references/official-pitfalls.md` — 十条原则逐条落地（机检强度）／官方九条踩坑逐条落地
- `references/official-format.md` — 与原技能一致，仅「六段式」一节的定性改了一句（官方三段版作自检清单、棱镜版作覆盖轴）
- `scripts/build_request.py` — 生成并校验 `api_requests.json`（与原技能一致）
- `scripts/lint_prompt.py` — 机检（--format agnes，工作台契约不变）；比原技能多 R053/R054 两个棱镜版站点，另有 R055 交付通道、R056 长度、`--disable`（仅供留一法评估）
- `scripts/lint_rules.py` / `scripts/gen_lint_rules.py` / `scripts/check_rules_doc.py` — 规则注册表、清单生成与对齐守卫
- `scripts/check_sites.py` / `scripts/check_headers.py` / `scripts/extract_official_examples.py` — 守卫脚本与原技能一致；`scripts/check_fixtures.py` 登记全部 55 个夹具
- **`scripts/rule_utility.py` — 留一法规则效用评估（v0.40.1 新增）**：逐条关掉规则重跑全部夹具＋官方示例，统计它改变了多少条判定；零咬合的规则要么补夹具要么删
- `evals/` — 红绿夹具（55 个）＋官方示例警告基线＋评测设计
- `CHANGELOG.md` — 版本历史（正文不写版本号，当前版本以 manifest.json 为准）