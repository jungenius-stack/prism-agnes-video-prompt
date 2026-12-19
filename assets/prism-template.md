# 棱镜版填空模板（变体 F 默认）

> 本变体写作规则＝棱镜版：三段壳 × 六维覆盖（静态/动态分层）。继承指南全部约束。
> **占位符一律 `<Picture N>/<Audio N>`**：API 只绑定这种写法；指南正文的 `@图片1/@音频1` 是网页端语法，**传了图也不会绑定**（机检 R055 在默认 `--delivery api` 下硬拦）。
> **语言（v0.40.0）：跟随题材，不设默认语言。** 中文题材（台词/画面文字为中文，或用户用中文提需求）→ 正文与标签**全中文**（官方 9 个示例全是纯中文）；英文题材或用户明示 → **全英文**（标签也用英文）。**不做中英混排。** 依据见 `references/language-strategy.md`；台词/画面文字/歌词原文照抄不翻译。

## 骨架（复制填充）

```text
【参考素材说明】<Picture 1> 作为 XX 参考，锁定……（具体特征）；<Audio 1> 作为 XX 参考，保留……（音色/旋律/歌词原文）。音频只借节拍时写：<Audio 1> 作为节奏参考，跟随其节拍设计动作与运镜。（无素材时跳过）
【核心创意】XX秒，XX:XX 版本。[主体]（<Picture X>）在[地点]（<Picture X>）[事件]。[风格]，[运镜方式]。
【全局设定】
主体与场景：[人物/物体/环境/时间]。
视觉风格：[光线/色彩/材质/写实程度/氛围]。
一致性要求：[保持不变的主体外观/产品细节/构图；不出现换脸/漂移/多余手指/字幕等]。
【画面过程描述】
0–X秒：正向：[景别·镜头语言]，[主体动作与变化]，[环境/光线]，[声音与节奏]。反向：不要[……]。
X–X秒：正向：[切到XX景别·运镜]，[主体动作]，说："[台词原文]"。[声音]。反向：不要[……]。
（按需增加更多时间段）
▍[视角/连续性/风格]约束：[……]。
▍声音：[音乐/音效描述]。不要人声、对白、歌词和旁白。（或按需保留）
```

## 英文正文写法（英文题材或用户明示时用；标签同用英文，不混排）

```text
[Reference Materials] <Picture 1> serves as the character reference, locking <features>; <Audio 1> provides <rhythm/ambience> — or, when only the beat is borrowed: <Audio 1> serves as the rhythm reference; follow its beat for motion and camera.
[Core Idea] XX seconds, XX:XX landscape. [Subject] (<Picture X>) does [event] in [location]; [style], [camera move].
[Global Settings]
Subject & scene: [who / what / where / when].
Visual style: [lighting / palette / texture / realism / mood].
Consistency: [persisting appearance, product detail, composition]; no face swap, no drift, no extra fingers, no on-screen text.
[Visual Process]
0–Xs: [Shot size · camera], [subject action & change], [environment/lighting], [sound & pacing]. Do not [exclusion].
X–Xs: [Cut to XX shot · camera], [subject action], says: "[verbatim line]". [Sound]. Do not [exclusion].
▍Continuity: [persisting composition / screen direction]
▍Sound: [music/SFX]. No voice, no dialogue, no lyrics, no narration.
```

## 六维覆盖（必须全到；括号内是机检站点）

①主体与场景→全局设定（R053）｜②动作与变化→过程正向（R021）｜③镜头语言→过程正向（R018/R019 全文＋R054 按段）｜④视觉风格→全局设定（R053）｜⑤声音与节奏→过程正向＋▍声音（**R020 全文硬闸**；按段不设闸，官方对声音是「需要时」）｜⑥一致性要求→全局设定（R053）。
六要素在此按静态/动态重排（①④⑥→②③⑤），不按官方 1→6 线性；官方原文是「建议顺序」，非强制。

## 棱镜专属规则
1. 静态三维（①④⑥）集中写一次（全局设定），不每段重复。冒号后必须写具体内容——「（略）」「同上」、留空都会被 R053 提示。
2. 动态三维（②③⑤）进时间轴每段正向。每段开头先给景别或运镜（R054 按段提示，段数≥2 时判）。
3. 每段反向＋▍声音收口（保留 T 的反向约束）。
4. 台词原文＋时长对齐＋跨shot「接着上个shot继续说」＋画内画外；文字/Logo原文；音频复刻附歌词；切镜写明景别＋主体；一镜到底不出现「镜头N」。

## 机检
```
python3 scripts/lint_prompt.py prompt.txt --seconds 12 --format agnes --mode reference --delivery api --json
```
硬闸（拦）：三段缺段 / 素材未标用途 / 全文无反向句 / 有台词无引号原文 / 一镜到底混分镜 / 音频复刻无歌词 / **画面过程既无时间轴分段也无 ≥2 个故事线节拍（R016）** / **全文无音效（R020）** / **核心创意未写时长或画幅（R033/R034）** / **API 交付出现 `@图片N`（R055）** ＋ API 传输（参数行 / 模式互斥·需传 `--mode` / Flash 仅 720P / Flash 不支持视频素材）。
提示（不拦）：核心创意五要素·单段、景别·运镜·动作、台词密度、切镜景别与主体、画外音来源、**文字原文（是提示不是硬闸）**、音频复刻三件套、锁定太虚、一行占位符过多、空泛词、B 级补充；棱镜版专属两条：**【全局设定】静态三维缺失或空壳（R053）**、**某段正向没有景别/运镜（R054）**。
机检把【全局设定】当作独立块：核心创意的几项检查只看【核心创意】本身，不会因为全局设定里写了「镜头稳定」就算核心创意写了运镜。