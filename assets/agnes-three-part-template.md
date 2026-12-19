# 指南三段公式填空模板（内容骨架）

> **最高指示＝`references/template-guide.md`（指南全量逐字继承）。本模板＝指南附录骨架，照填即可。**
> **用户走 API：默认交付 API 就绪格式——素材编号一律 `<Picture N>/<Audio N>`，并附请求体（见 `assets/api-request-template.md`）。** 下方附录骨架里的 `@图片N` 是**网页端**写法，API 不绑定（机检 R055 在默认 `--delivery api` 下硬拦）——照骨架填完必须改成 `<Picture N>`。核心创意写时长＋画幅。每段正向＋反向。
> **语言（v0.40.0）：跟随题材，不设默认语言。** 中文题材→正文与标签全中文（官方 9 个示例全是纯中文）；英文题材或用户明示→全英文；**不做中英混排**。依据见 `references/language-strategy.md`。台词/画面文字/歌词一律原文照抄不翻译。

## 附录骨架（指南原文，复制填充）

```text
【参考素材说明】@图片1 作为 XX 参考，锁定……（具体特征）@图片2 作为 XX 参考，锁定……（具体特征）@视频1 作为 XX 参考，锁定……（具体特征）@音频1 作为 XX 参考，保留……（音色/旋律/歌词原文）（无素材时跳过本段）【核心创意】XX秒，XX:XX 版本。[主体]（@图片X）在[地点]（@图片X）[事件]（@图片X）。[风格]，[运镜方式]。【画面过程描述】0–X秒：正向：[景别]，[主体] [动作]，[环境/光线]，[音效]。反向：不要[……]；不要[……]。X–X秒：正向：[切到XX景别]，[主体] [动作]，说："[台词原文]"。[运镜]。反向：不要[……]。（按需增加更多时间段）▍[视角/连续性/风格]约束：[……]▍声音：[音乐/音效描述]。不要人声、对白、歌词和旁白。（或按需保留）
```

## API 就绪默认写法（用户走 API · 英文正文）

```
[Reference Materials] <Picture 1> serves as the character reference, locking <features>; <Audio 1> provides <rhythm/ambience>. (skip in text mode)
[Core Idea] XX seconds, XX:XX landscape. [Subject] (<Picture X>) does [event] in [location]; [style], [camera move].
[Visual Process]
0–Xs: [Shot size], [subject][action], [lighting/ambience], [sound]. Do not [exclusion].
X–Xs: [Cut to XX shot], [subject][action], says: "[verbatim line]". [Camera]. Do not [exclusion].
▍Continuity: [persisting appearance / props / composition]
▍Sound: [music/SFX]. No voice, no dialogue, no lyrics, no narration.
```

英文题材用上面这份（标签也用英文，须放在行首，机检同样识别）。
中文题材照指南原骨架填，标签与正文都用中文：`【参考素材说明】<Picture 1> 作为 XX 参考，锁定……`。**不要中文标签配英文正文。**

## 三类模式（指南第四节，照对应案例写）

| 模式 | 参考素材说明要点 | 对应完整案例 |
|---|---|---|
| 纯文字 | 跳过或写「无参考素材（纯文字生成视频）」；文字更具体，大全景+中景+特写分层 | 案例一（咖啡微缩城市，一镜到底） |
| 图生视频 | @图片1 作为首帧/尾帧参考图；双图不自动切镜只补中间 | 案例二（荒漠时尚，参考图） |
| 多模态参考 | 人物图+动作视频+场景图+音乐，每个素材写清角色 | 案例三（图+视频）/案例四（图+音频MV）/案例五（图+视频+音频） |

## 必守规则（指南第六节 10 原则，详见 template-guide.md）

1. 具体>抽象（写看得见的画面）
2. 台词＝原文＋与镜头时长对齐（3秒shot不塞大段台词；跨shot写「接着上个shot继续说」）
3. 素材＝标注用途＋锁定特征
4. 反向＝必须写（不要BGM/切镜/多余手指等）
5. 景别＝切镜锚点（切到什么景别＋主体是之前哪个角色）
6. 一镜到底≠多分镜（择一，一镜到底不出现「镜头N」）
7. 文字＝原文（画面文字/Logo/标题写原文；不要文字时反向写「不要生成可读文字」）
8. 跨shot台词＝明确标注
9. 画外音＝写清身份（画内/画外/切镜转化写明）
10. 音频复刻＝附歌词原文

## 机检

```
python3 scripts/lint_prompt.py prompt.txt --seconds 12 --format agnes --mode reference --delivery api --json
```
硬闸源自指南（三段齐全/反向必写/台词原文/素材用途/一镜到底不混/音频歌词/**画面过程须按时间轴或故事线分段 R016**/**全文须有音效 R020**/**核心创意须写时长与画幅 R033/R034**）＋API 传输（无参数行/模式互斥·需传 `--mode`/Flash 仅 720P/Flash 不支持视频素材/**API 交付不得用 `@图片N` R055**）。文字原文、核心创意五要素、景别运镜等为**提示**（不拦）；B 级作警告。