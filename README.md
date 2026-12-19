# prism-agnes-video-prompt

> **Agnes Video 2.5 / 2.5 Flash 的「棱镜版」提示词技能。** 一条提示词，六维无遗漏，56 条规则把关——先过机检，再去生成。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](CHANGELOG.md)
[![npm](https://img.shields.io/npm/v/prism-agnes-video-prompt.svg)](https://www.npmjs.com/package/prism-agnes-video-prompt)
[![Python](https://img.shields.io/badge/python-3.x-blue.svg)](scripts/)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-blue.svg)](https://agentskills.io)

一个 Agent Skill：给 AI 助手装上 Agnes Video 2.5 的「棱镜版」提示词规则，外加一套能跑的机检（linter）和 55 个测试夹具。

[30 秒开始](#30-秒开始) · [效果示例](#效果示例) · [安装](#安装) · [它有什么](#它有什么) · [诚实边界](#诚实边界)

---

## 30 秒开始

**1. 安装** —— 把这句话直接发给你的 AI：

> 帮我安装这个 skill：`https://github.com/jungenius-stack/prism-agnes-video-prompt`。克隆到 `~/.claude/skills/prism-agnes-video-prompt`，装完确认 `SKILL.md`、`scripts/`、`references/` 都在。

或者一行命令：

```bash
npx skills add jungenius-stack/prism-agnes-video-prompt
```

**2. 说人话就行**：

> 用 Agnes 棱镜版，把这段剧本变成 12 秒竖版提示词，要 API 请求体。

**3. 出稿后自检**：

```bash
python3 scripts/lint_prompt.py prompt.txt --seconds 5 --format agnes --mode text --delivery api --json
```

退出码 `0` 过 ｜ `1` 有提示 ｜ `2` 有硬闸失败。

---

## 效果示例

**输入**（一句话分镜）：

> 雨夜城市街头，一位撑着透明雨伞的年轻女生走向街角亮着暖黄色灯光的咖啡馆，5 秒横版，写实电影质感。

**输出**（文生视频 · text 模式，本 README 原文；已过机检：hard 0 / warn 0）：

```
【核心创意】
5秒，16:9横版。写实电影质感，雨夜城市街头，一位撑着透明雨伞的年轻女生沿湿润人行道缓慢走向街角一家亮着暖黄色灯光的咖啡馆，中景侧后方跟拍，镜头平稳向前移动，一镜到底。
【全局设定】
主体与场景：一位二十出头的年轻女生，齐肩深色长发，身穿浅色薄风衣和深色长裤，右手撑一把透明塑料长柄雨伞；场景为深夜雨中的城市街道，湿润人行道反射街灯和车灯，街道一侧排列着亮灯的店铺，前方街角是一家透出暖黄色灯光的咖啡馆，玻璃窗内隐约可见桌椅和暖色吊灯，远处有零星车辆驶过。
视觉风格：写实电影质感，自然夜景光线；冷蓝色雨夜与咖啡馆暖黄色灯光形成冷暖对比，湿润路面呈现柔和的灯光倒影，空气中有细密雨丝，轻微胶片颗粒，画面真实克制，氛围安静。
一致性要求：女生外貌、发型、服装和透明雨伞全程保持一致，步伐节奏自然连贯；街道灯光、咖啡馆暖光与湿润地面的反光方向保持一致；不出现换脸、服装变化、伞面变形和多余手指；画面中不出现任何文字、字幕、水印和标识。
【画面过程描述】
0–2秒：正向：大全景起幅，镜头随即沿女生侧后方平稳推近至中景，女生撑着透明雨伞在湿润人行道上缓慢向前走，步伐自然，雨伞微微前倾，雨滴打在透明伞面上顺着伞沿滑落；镜头保持侧后方平稳跟随，高度与肩齐平，速度与她步行一致。路面清晰倒映出街灯和远处车灯，雨丝在灯光中可见，头发和风衣下摆被微风轻轻吹动，雨声、风声与远处车声铺底。反向：不要出现慢动作；不要字幕、文字和水印；不要切镜；不要额外添加背景音乐。
2–4秒：正向：镜头保持中景侧后方平稳前移，与女生保持稳定距离；她的步幅均匀，左手自然轻摆，透明伞面上的雨滴不断滑落，路面倒影随脚步轻微晃动；远处偶尔有车辆驶过，车灯光束在湿路面短暂划过，街角咖啡馆的暖黄色灯光逐渐占据画面右前方，雨声和脚步声清晰自然。反向：不要奔跑、回头或突变动作；不要镜头加速；不要其他行人挡住主体；不要切镜。
4–5秒：正向：女生放慢脚步，逐渐靠近咖啡馆暖黄色的灯光，身影被暖光轻轻勾出边缘，透明雨伞上的水珠反射着暖光；镜头平稳减速，停在侧后方中景，咖啡馆暖光与冷色雨夜同框，雨声、轻微风声和远处车声持续到结尾。反向：不要出现人物推门或进入咖啡馆；不要镜头猛停或剧烈抖动；不要慢动作；不要字幕和文字；不要额外添加背景音乐。
▍镜头与动态约束：全程一镜到底，仅使用大全景起幅推近至中景后的平稳跟移与结尾自然减速，镜头高度稳定，不出现切镜、变焦、环绕或大幅晃动；画面始终保持正常速度，不出现夸张慢动作、快动作或运动拖影。
▍声音：真实雨声铺满全程，雨滴打在透明伞面的细密声响、湿润路面的轻微脚步声、微风声和远处车辆驶过的声音自然叠加，随远近有轻微强弱变化；不要人声、对白、旁白、歌词和额外背景音乐。
```

文生视频（`text` 模式）不带任何素材占位符；示例用「大全景起幅 → 推近中景」在一镜到底里做了景别分层（指南 §4.3 建议）。要带参考图 / 音频时换 `reference` 模式，素材写成 `<Picture N>/<Audio N>`。外加一份可直接 POST 的请求体 JSON（`assets/api-request-template.md`）。

---

## 这是什么

**Skills 是装在一个文件夹里的指令、脚本和资源，Agent 在需要时动态加载，用来把某类专门任务做稳、做成可重复的流程。**

本技能做的事：把剧本、分镜想法或旧提示词，按**「棱镜版」规则**编译成 Agnes Video 2.5 / 2.5 Flash 能稳定执行、可直接提交 API 的提示词 + 请求体。

「棱镜版」= 官方三段壳 × 六维覆盖，静态/动态分层：

```
【参考素材说明】  ← 素材编号 + 用途 + 锁定特征 + 音频歌词
【核心创意】      ← 五要素 + 时长画幅（全局故事锚点）
【全局设定】      ← 静态三维，一次写清全程生效：
                    主体与场景 / 视觉风格 / 一致性要求
【画面过程描述】  ← 时间轴每段：动态三维（动作与变化 / 镜头语言 / 声音与节奏）+ 反向约束
```

- **三段壳**继承官方《Agnes Video 2.5 提示词模板指南》的全部硬约束
- **六段式**提供覆盖轴：六维零遗漏——静态三维进【全局设定】写一次，动态三维进时间轴每段
- **默认 API 就绪**：交付 prompt 文本 + 可直接 POST 的请求体 JSON
- **自带机检**：56 条规则（R001–R056），硬闸 / 提示两级

## 适合 / 不适合

**✅ 适合**

- 用 Agnes Video 2.5 / 2.5 Flash 做短视频、漫剧、广告分镜
- 手里有剧本 / 分镜 / 旧提示词，想稳定产出 API 就绪的 prompt + 请求体
- 想要「写完先机检」的流程，而不是凭感觉抽卡

**❌ 不适合**

- 用别的视频模型（即梦 / Nova Reel / Veo…）——规则是对着 Agnes 官方文档写的
- 想自动调生成 API——本技能只写提示词和请求体，不碰生成接口
- 想要「官方三段式」规则——那是另一个独立技能 `agnes-video-prompt`（不在本仓库）
- 想要一份纯英文文档——SKILL.md 以中文写成（提示词本身支持中英双语）

## 它有什么

| | |
|---|---|
| **规则有出处** | 每条规则对应官方指南条款；权威分级：指南 ＞ 官方 wiki ＞ B 级实测 ＞ C/D/E |
| **机检可执行** | `lint_prompt.py` 56 条规则、hard/warn 分级、`[Rxxx]` 编号 + 判据 + 改法 |
| **测试齐全** | 55 个夹具、21 种段名写法（43 个用例）、9 个官方示例守门基线（0 硬失败，5 条警告基线不变） |
| **守卫防回归** | 改 lint 后必须跑六条守卫，任一退出码非 0 不许发版；CI 自动跑 |
| **诚实边界** | 「机检过 ≠ 成片好」；质量量表标注未校准；B 级实测是单模型小样本 |
| **防静默坑** | API 只认 `<Picture N>/<Audio N>`，网页端 `@图片N` 会被 R055 硬拦（传了图也不绑定） |
| **语言跟题材** | 中文题材全中文、英文题材全英文、不混排（对齐官方 9 个全中文示例） |
| **按需加载** | 质量量表不进默认工作流，不增加默认阅读量 |

---

## 安装

不同运行环境的安装方式不同。挑一种就行。

### 方式一：一行命令（推荐，跨 runtime）

```bash
npx skills add jungenius-stack/prism-agnes-video-prompt
```

通用 CLI 安装器（[vercel-labs/skills](https://github.com/vercel-labs/skills)，支持 55+ runtime）会自动识别当前 runtime 并把 skill 放到正确目录。需要指定时加 `-a claude-code` / `-a codex` 等参数。

### 方式二：把这段话直接发给 AI

> 帮我安装这个 skill：`https://github.com/jungenius-stack/prism-agnes-video-prompt`。请克隆到 `~/.claude/skills/prism-agnes-video-prompt`，装完确认 `SKILL.md`、`scripts/`、`references/` 都在，然后告诉我装好了。

### 方式三：手动安装

| Runtime | 路径 |
|---|---|
| Claude Code | `~/.claude/skills/prism-agnes-video-prompt/` |
| Codex CLI | `~/.codex/skills/prism-agnes-video-prompt/` |
| WorkBuddy | `~/.workbuddy-ai/skills/prism-agnes-video-prompt/` |
| 其他 | 按你的 agent runtime 的 skills 目录放置 |

```bash
git clone https://github.com/jungenius-stack/prism-agnes-video-prompt ~/.claude/skills/prism-agnes-video-prompt
```

### 方式四：作为参考资料使用

即使 runtime 不支持 Agent Skills 自动加载，也可以把 `SKILL.md` 的内容直接粘进对话——它本质就是一份 markdown + YAML frontmatter。

### 方式五：npm

```bash
npm install prism-agnes-video-prompt
```

装完把 `node_modules/prism-agnes-video-prompt/` 整个目录复制到你的 skills 目录即可（包内就是这套 skill 文件：`SKILL.md`、`references/`、`assets/`、`scripts/`、`evals/`）。

---

## 使用

**触发词**（说人话就行）：

- 「用 Agnes 棱镜版写一条提示词」
- 「棱镜版提示词」「prism 提示词」
- 或者直接说：用棱镜版规则把这段剧本变成 Agnes Video 2.5 的提示词

**示例请求**：

> 用棱镜版把这段剧本变成 12 秒竖版提示词，要 API 请求体。

> 按棱镜版规则改一下这条分镜，再跑一遍机检。

> 这条 Agnes 提示词为什么被机检拦了？按 `[Rxxx]` 给我改法。

**工作流**：读指南 → 定模式（text / keyframe / reference）→ 按棱镜骨架填 → 对照硬闸表自检 → 组装请求体 → 机检。

### 命令行机检

```bash
python3 scripts/lint_prompt.py prompt.txt --seconds 12 --format agnes --mode reference --delivery api --json
```

- `--delivery api`（默认）：`<Picture N>` 写法；写网页端 `@图片N` 会被 R055 硬拦
- `--mode` 可选 `text` / `keyframe` / `reference`（不传则跳过模式专属检查；文生视频用 `--mode text`，见上方效果示例）
- 退出码：`0` 过 ｜ `1` 有提示 ｜ `2` 有硬闸失败

---

## 目录结构

```
prism-agnes-video-prompt/
├── README.md                # 本文件
├── SKILL.md                 # 技能正文（给 agent 读的规则）
├── manifest.json            # 元数据（版本真源）
├── CHANGELOG.md             # 版本历史
├── LICENSE                  # MIT
├── references/              # 规则细节（17 个文档）
│   ├── template-guide.md    #   官方指南全量逐字继承（约束最高来源）
│   ├── lint-rules.md        #   56 条机检规则（自动生成，勿手改）
│   ├── quality-rubric.md    #   质量量表（按需加载，未校准）
│   └── ...
├── assets/                  # 模板：棱镜骨架 / API 请求体 / 官方三段 / 六段
├── scripts/                 # 机检 + 守卫（10 个脚本）
│   ├── lint_prompt.py       #   机检主程序（56 条规则）
│   ├── build_request.py     #   生成并校验 api_requests.json
│   ├── check_sites.py       #   守卫：每个检查站点都被触发过
│   ├── check_headers.py     #   守卫：21 种段名写法 / 43 例
│   ├── check_fixtures.py    #   守卫：55 个夹具的期望值
│   ├── extract_official_examples.py --gate  # 守卫：官方示例 0 硬失败
│   ├── check_rules_doc.py   #   守卫：规则表与源码对齐
│   └── rule_utility.py      #   守卫：留一法规则效用
├── evals/                   # 55 个夹具 + 官方示例基线 + 评测设计
└── .github/workflows/guard.yml  # CI：六条守卫
```

---

## 设计原则

- **证据优先** —— 验证过再宣布成功：六条守卫全绿才发版
- **规则有出处** —— 每条规则对回官方指南条款；指南有规定处从指南
- **测试先行** —— 每条规则都要有夹具咬得到；零咬合的规则要么补测试、要么删
- **简单优先** —— 能提示的不硬拦；机检只做结构下限，不判「写得好不好」
- **诚实边界** —— 未校准的就说未校准；「机检过 ≠ 成片好」

## 验证

改过规则或脚本后，跑这六条（CI 也会跑）：

```bash
python3 scripts/check_sites.py
python3 scripts/check_headers.py
python3 scripts/check_fixtures.py
python3 scripts/extract_official_examples.py --gate
python3 scripts/check_rules_doc.py
python3 scripts/rule_utility.py
```

当前基线：**56 条规则 ｜ 55 个夹具 ｜ 21 种段名写法（43 例） ｜ 9 个官方示例 0 硬失败 ｜ 六条守卫全绿**

## 诚实边界

> 一个不告诉你局限在哪的 Skill，不值得信任。

- **模型绑定**：针对 Agnes Video 2.5 / 2.5 Flash 的当前官方文档；官方改版、模型 ID 变更、计费调整时规则需复查
- **机检管结构不管质量**：「机检过 ≠ 成片好」
- **质量量表未校准**：`quality-rubric.md` 的 5 维锚点从官方条款推的，只能当同题材两稿的相对信号
- **B 级实测是小样本**：单模型、单题材、少量 seed 的结论，换题材未测
- **棱镜版 vs 官方三段式**：36 段盲评 T≈F（p=0.62），未检出显著差异——按需选用，不吹优势
- **语言**：文档以中文为主；技能本身支持中英双语提示词（语言跟随题材）
- **不是 Agnes 官方项目**：规则依据官方文档整理，与 Agnes 官方无关

## 贡献

- 改规则 / 脚本后请先跑上面六条守卫（CI 也会跑）
- 新增规则：先在 `scripts/lint_rules.py` 注册 → 补夹具 → 跑 `python3 scripts/gen_lint_rules.py` 重新生成规则表
- 提 PR 时说清：改了什么、为什么、守卫结果

## License

[MIT](LICENSE) © 2026 AgnesStudio

---

## English summary

**prism-agnes-video-prompt** is a Prism-rule Agent Skill for writing **Agnes Video 2.5 / 2.5 Flash** prompts.

It combines the official three-part shell (Reference Materials / Core Idea / Visual Process) with six-dimension coverage split into static and dynamic parts: static dimensions (subject & scene, visual style, consistency) go once into a `【全局设定】` (global settings) block, dynamic dimensions (action, camera language, sound) go into each time-axis segment. The skill ships an API-ready output format (`<Picture N>` placeholders + POST body), a 56-rule linter with 55 test fixtures, and six guard scripts.

Skills are folders of instructions, scripts, and resources that an agent loads dynamically. Evidence over claims: six guards must be green before release.

Not affiliated with Agnes. Prompts only — never calls the generation API. MIT licensed.
