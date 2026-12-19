# 评测设计 ＋ B 级 51 段基线（指南最高指示 · 中英双语）

> 最高指示＝`references/template-guide.md`（指南全量逐字继承）。默认格式＝指南三段公式（agnes）；六段式（six）为工作台兼容/可选。
> 语言：跟随题材——中文题材全中文、英文题材全英文，不做中英混排（`references/language-strategy.md`）。夹具覆盖中英两侧。

## 一、现成基线：本机 51 段成片（不新烧配额）

来源：内部 51 段 B 级成片基线（本机实测汇总，不随仓库发布）。
构建与校验以这 51 段实测为基线，不提交新生成任务。B 级四条（B1 长度/B2 情绪词/B3 镜头预算/B4 语言无关）＋ B-2/B-3/B-5 作指南补充警告（指南有明确规定处从指南）。

> **B4「语言无关」只当弱证据用**：n=3 seed 单模型单题材，且 face_diff 不判方向。它是"没测出中文劣势"，不是"中文一样好"。见 `language-strategy.md` 第零节。

## 二、机检红绿夹具（结构验证，零配额）

`evals/lint-fixtures/`：

| 夹具 | 内容 | 实测（2026-11-26，hard/warn） |
|---|---|---|
| `good_guide.txt` | 指南三段公式＋@图片N＋正向反向＋▍约束＋台词原文 | 0 / 0 |
| `good_agnes.txt` | 三段＋占位符用途＋反向＋▍连续性 | 0 / 0 |
| `good_oblique_cut.txt` | 「剑光斜切到画面右下」= 物理动作，不该当切镜 | 0 / 0 |
| `good_oblique_cut2.txt` | 「刀锋斜切至右胯」同上（切至 变体） | 0 / 0 |
| `good_six.txt` ※ `--format six` | 六段齐全（工作台兼容） | 0 / 0 |
| `good_en.txt` ※ `--mode reference` | 全英文三段（`[Reference Materials]`/`[Core Idea]`/`[Visual Process]`） | 0 / 0（lang=en） |
| `good_core_idea.txt` | §2.2 官方式单段核心创意＋内嵌占位符（`<Picture 1>` 就近标注） | 0 / 0 |
| `good_visual_process.txt` | §2.3 官方完整画面过程示例原文＋补素材说明 | 0 / 0 |
| `good_shot_cut.txt` | §3 多分镜：切镜带景别＋点主体＋▍连续性 | 0 / 0 |
| `good_tags_flash.txt` | §2.1 四类标签齐用（人物/场景/风格/音色）＋音效＋连续性 | 0 / 0 |
| `good_audio_repl.txt` | §2.1 音频复刻三件套（歌词原文＋保留清单＋不重演约束） | 0 / 0 |
| `good_mode_text.txt` ※ `--mode text` | §4.3 纯文字：景别三层（大全景/中景/特写）＋▍连续性 | 0 / 0 |
| `bad_guide.txt` | 缺核心创意/画面过程/反向/素材用途 | 5 / 3 |
| `bad_six.txt` ※ `--format six` | 缺段＋参数行＋慢动作5s | **2 / 5**（不带 `--format six` 时按三段式判：4 / 4——所以这条必须带参数跑） |
| `bad_en.txt` ※ `--mode reference` | 全英文：无否定、无引号台词、一镜到底混切镜、空泛美学词 | 4 / 5 |
| `bad_core_idea.txt` | 核心创意分点写＋只有"12秒"＋缺风格运镜 | **2 / 5**（R020 无音效＋R034 无画幅已升硬闸；五要素仍只提示） |
| `bad_visual_process.txt` ※ `--delivery web` | 3 秒 35 字台词＋切镜无景别＋无音效 | 2 / 3 |
| `bad_shot_cut.txt` | 一镜到底＋「镜头1/镜头2」＋切镜未点主体 | 3 / 0 |
| `bad_tags_video_flash.txt` ※ `--delivery web` | Flash 下用 `@视频1`（必然 400） | 2 / 1 |
| `bad_audio_repl.txt` | 音频复刻三件全缺 | 2 / 3 |
| `bad_mode_keyframe.txt` ※ `--mode keyframe` | §4.2 keyframe 双图里写「切到中景」 | 0 / 2（不带 `--mode`：0 / 1，少的那条就是模式专属检查；切镜不生效，按设计只提示） |
| `bad_pitfalls.txt` ※ `--delivery web` | §5 九坑合集：裸占位符＋一镜到底混分镜 | 4 / 0 |
| `bad_pitfalls_text.txt` | §5 纯文字侧：音乐矛盾＋要脸一致无图＋3秒35字台词＋切镜无主体 | 0 / 5 |
| `bad_principles.txt` ※ `--delivery web` | §6 十条原则合集：空泛词＋素材无用＋无反向＋台词无引号＋一镜到底混分镜＋文字无原文 | 5 / 3 |
| `bad_web_placeholder.txt` | **v0.40.0 新增**：内容完全合规、只把占位符写成网页端 `@图片1` → 只报 R055（同一份稿子 `--delivery web` 下 0 / 0） | 1 / 0 |
| `good_positive_exclusive.txt` | **v0.40.1 新增**：全篇正向排他（「街上空无一人，她是画面里唯一的人」「全片只有环境声」），一个「不要/避免/no」都没有 → 必须放行。修前被 R008 判硬失败，与技能自己的语言策略 R3 自相矛盾 | 0 / 0 |
| `bad_prompt_too_long.txt` | **v0.40.1 新增**：1869 字长稿、其余全合规 → 只报 R056 长度提示 | 0 / 1 |
| `bad_mode_text_placeholder.txt` ※ `--mode text` | **v0.40.1 新增**（留一法补的零咬合用例）：text 模式却带 `<Picture 1>` → 必然 400，只该报 R036 | 1 / 1 |
| `bad_mode_keyframe_no_frame.txt` ※ `--mode keyframe` | **v0.40.1 新增**：keyframe 模式全文没写「首帧/尾帧」→ 模型不知道从哪端开始，只该报 R038 | 1 / 1 |
| `bad_mode_text_no_tiers.txt` ※ `--mode text` | **v0.40.1 新增**：纯文字模式没有景别分层（指南 §4.3「多用大全景＋中景＋特写」）→ R044 在 5 条警告里 | 0 / 5 |

> 表里原来的写法是阈值（`hard≥3` 之类），改成实测的确定值并交给 `scripts/check_fixtures.py` 机检。原因：阈值写法掩盖了两处"表与跑法对不上"——`bad_six` 按文档的 `--format six` 跑只有 hard=2（够不上写的 ≥3），`bad_mode_keyframe` 不带 `--mode` 只有 warn=1（够不上 ≥2）。

> **`bad_core_idea` 的五要素仍是提示级，这是刻意的。** 指南 §2.2 说五要素"必须"，但靠关键词探针判"有没有写主体"本身不精确（官方 8 个示例里就有 1 个判不出地点）。规则基于关键词，就不该拿它拦人——**这类只能提示**。v0.40.0 起它的 hard=2 来自另外两条：R020（全文无音效，官方 9/9 都有）与 R034（核心创意无画幅，官方 8/8 完整示例都写）。

> **v0.40.0 交付通道**：默认 `--delivery api`，`@图片N/@音频N/@视频N` 判硬失败（R055）——API 只绑定 `<Picture N>`。写网页端/指南原文语法的夹具（16 个）必须显式加 `--delivery web`，否则测的是另一条检查；官方示例守门脚本也用 `--delivery web` 判。

### 机检有效性夹具（T2 审计新增 22 个，每条对应一个曾经"在跑但从没生效"的检查）

此前的问题不是规则少，而是**部分检查站点在任何输入下都不会触发**（条件写死、边界太窄、被相邻逻辑喂饱），却一直显示"检查通过"。下表每条夹具都是先证明"能触发"才留下的；默认跑法 `--seconds 12 --format agnes`，**带※的必须加注明的参数，否则测的是另一条检查**。上面那张表里每个数也都登记在 `scripts/check_fixtures.py` 里机检。

| 夹具 | 证明什么 | 实测（2026-11-26） |
|---|---|---|
| `bad_check_core_empty` | 【核心创意】有段名但正文为空 → 核心创意专属检查必须照常运行 | hard=0 warn=4 |
| `bad_check_no_shot_size` | 切镜句没有任何景别词（两段都没写中景/近景） | hard=0 warn=1 |
| `bad_cut_verb` | 真「切到画面右下」必须仍当切镜报（守「斜切到」负向断言不过度） | hard=0 warn=2 |
| `bad_check_voice_cut` | 「画外音」后紧跟「切到近景」→ 指南 §2.3 画外音段不要切到说话人 | hard=0 warn=1 |
| `bad_check_kf_frames_only` ※ `--mode keyframe` | keyframe 双图里 @图片2 只写了「场景参考」、没说首帧/尾帧 | hard=0 warn=2（不带 --mode 时 warn=1，少的那条就是模式专属检查） |
| `bad_check_many_placeholders` | 6 个素材全部写了用途 → **不得**误报"多图只标一帧" | hard=0 warn=2（两条都是别的真实缺项，无占位符误报） |
| `bad_check_cross_shot` | 同一句台词跨两个时间段、第二段没写「接着上个shot继续说」 | hard=0 warn=1 |
| `bad_check_emotion_turn` | 「情绪由紧绷转为松弛」没有可拍的动作 | hard=0 warn=1 |
| `bad_check_vague_speaker` | 「一个声音说」没说谁 | hard=0 warn=1 |
| `bad_check_vague_lock` | 素材用途写「锁定她的样子」＝没锁 | hard=0 warn=1 |
| `bad_check_negation_order` | 否定放在动作前（"不要切镜，他说了几句话"）→ 台词无引号原文必须仍被拦 | hard=1 warn=1 |
| `bad_check_onetake_syn` | 「一镜到底」用同义写法＋过程里「切换到近景」 | hard=2 warn=2 |
| `bad_check_flash_1080p` | Flash 下正文写 1080P | hard=1 |
| `bad_check_word_density` ※ `--seconds 1` | 1 秒塞 330 词 | hard=0 warn=1（词密度）；不带 --seconds 1 时只报"只有 1 个时间段" |
| `bad_h3` ※ `--format h3` | H3 三字段全缺 | hard=1 warn=4 |
| `bad_six_order` ※ `--format six` | 六段顺序 1→3→2 | hard=1 warn=2 |
| `good_check_kf_en` ※ `--mode keyframe` | 英文写全 first frame / last frame（旧版只认中文"首帧/尾帧"，英文反被误报） | hard=0 warn=0 |
| `good_check_kf_joint` ※ `--mode keyframe` | 「@图片1 与 @图片2 分别为首帧与尾帧」合并声明 | hard=0 warn=0 |
| `good_headers_bold` | 指南自己的 markdown 渲染：`**【核心创意】**\` | hard=0 warn=0 |
| `good_headers_md` | `## 核心创意` 标题式 | hard=0 warn=0 |
| `good_headers_en_bold` | `**[Core Idea]**` 英文加粗 | hard=0 warn=0 |
| `good_lyrics_block` ※ `--seconds 3` | 歌词写在 ▍声音 块里（不在时间段正文） | hard=0 warn=0 |
| `good_prism_global` | 棱镜版【全局设定】独立成块，不被算进核心创意 | hard=0 warn=0 |

### 棱镜版六要素覆盖夹具（T2 审计 2026-11-27 新增 2 个）

此前棱镜版 SKILL.md 写「六维零遗漏」，但机检里唯一对应物是 `OFFICIAL_SIX_PROBES` 的全文关键词匹配：把 `good_prism_global` 的「视觉风格：」整行删掉、甚至把【全局设定】三行全写成空壳，照样 `hard 0 warn 0` 且 `official_six_missing=[]`，没有任何站点消费它。新增两条棱镜版专属提示（只在含【全局设定】时触发，原技能 47 个夹具输出逐字不变）：

| 夹具 | 证明什么 | 实测（2026-11-27） |
|---|---|---|
| `bad_prism_global_hollow` | 【全局设定】三行分别写成「（略）」、冒号后留空、「同上」→ R053 必须报；全文六维关键词仍在（`official_six_covered` 不为空），证明 R053 判的是位置＋空壳而不是关键词 | hard=0 warn=1（只有 R053） |
| `bad_prism_seg_bare` | 第 2 段正向删掉景别/运镜（「女子停下脚步，缓缓回头」）→ R054 必须报；同时 `<Audio 1> 作为节奏参考，跟随其节拍` 这种官方节奏跟随写法不得触发 R008/R010 | hard=0 warn=1（只有 R054） |

R054 只按段把关镜头语言（景别或运镜），**不按段把关声音**：官方 8 个完整示例 23 个时间段实测，景别或运镜 21/23＝91%，声音只有 9/23＝39%（wiki 第 5 条原文是「需要时描述环境声」），按段判声音会把官方写法判错。声音仍由 R020 在全文层面把关。

### 四条守卫（改 lint_prompt.py 之后必须全跑，任一失败不许发版）

```
python3 scripts/check_sites.py          # 56 个检查站点逐个是否执行到；从未触发的站点 = 空转
python3 scripts/check_headers.py        # 21 种段名写法 × 中英 = 43 例：段名既被识别、切片又干净、无误报
python3 scripts/check_fixtures.py       # 55 个夹具的 hard/warn 数与退出码 = 本文件三张夹具表里写的值
python3 scripts/extract_official_examples.py --gate   # 规则不能比官方更严：8 个官方完整示例 hard=0，警告集与基线一致
python3 scripts/check_rules_doc.py      # references/lint-rules.md 必须等于 lint_rules.py 现生成内容，编号一一对应
python3 scripts/rule_utility.py         # 留一法：逐条关掉规则，看它改变了多少条判定（零咬合的规则要么补夹具要么删）
```

- `check_sites.py` 用全部夹具 × `--format` × `--mode` × `--model` 跑一遍，记录每个检查站点所在的源码行有没有执行到。**夹具存在不等于检查被执行**——一个 `if False` 的检查照样"通过"。
- `check_headers.py` 针对最坏的一类空转：段名"被看见"但切片为空，于是核心创意专属检查全部退回全文匹配，提示词看着有结构、机检显示通过、检查却没跑。
- `check_fixtures.py` 针对另一类：**表里的期望值是手抄的**。上面两张表每一行的 hard/warn 数都登记在它的 `EXPECT` 里并带各自必需的参数（※ 那几条）；某条规则的松紧变了，对应的数就会动。它还顺带验证退出码契约。**新加夹具必须同时登记进去**，否则不算有测试。
- `extract_official_examples.py --gate` 按**各示例真实模式**判（显式映射表：example_3 是 keyframe，example_4/5 是 text，其余 reference；example_1 是片段不判），结果与 `evals/official-gate-baseline.json` 比对，警告集多一条少一条都算失败。

### 官方示例守门轨（最重要的一条）

**规则不能比官方更严。** `references/template-guide.md` 全文有 9 个 "> 📝" 示例块——§2.3 完整画面过程示例 1 个（纯片段，无段名）、§4.1/4.2/4.3 三种模式写法各 1 个、第七节完整案例 5 个——全部抽出来当守门集：

```
# 一条命令：抽取 → 逐个按真实模式判 → 与 evals/official-gate-baseline.json 比对
python3 scripts/extract_official_examples.py --gate
# 只想看单个示例的完整警告：
python3 scripts/lint_prompt.py /tmp/official_examples/example_3.txt --seconds 12 --format agnes --mode keyframe --json
```

**验收标准（三条都要满足）**

| 项 | 门槛 | 现状（2026-11-26 实测） |
|---|---|---|
| 官方完整示例判 hard | **0 个** | example_2/3/4/5/6/7/8/9 全 hard=0 |
| example_1（纯片段，只有画面过程无段名） | 允许 hard>0，不计入基线 | hard=4（它本来就不是完整提示词） |
| 官方示例 warn 数 | ≤2 个/示例，警告集与基线**逐条一致** | example_2 缺光线连贯表述（1）、example_3 无景别词＋缺地点（2）、example_4 缺光线连贯表述（1）；example_5–9 为 0 |

**任何新规则如果让 example_2/5/6/7 出现 hard，或让警告集相对基线增删，规则就该删或降级。** 早先就是这样砍掉了「逐段必须写景别」（官方 2/8 全无）和「逐段必须写反向」（官方 2/9）。基线里留着的 4 条警告都是真实可改进项，不是规则 bug；想让它们消失只能改官方示例，不能改基线。

跑法：
```
python3 scripts/lint_prompt.py evals/lint-fixtures/good_guide.txt --seconds 12 --format agnes --json
python3 scripts/lint_prompt.py evals/lint-fixtures/good_guide.txt --seconds 12 --format six --json   # 工作台自动识别 agnes
python3 scripts/lint_prompt.py evals/lint-fixtures/good_en.txt    --seconds 12 --format agnes --mode reference --json
python3 scripts/lint_prompt.py evals/lint-fixtures/bad_en.txt     --seconds 12 --format agnes --json
python3 scripts/lint_prompt.py evals/lint-fixtures/bad_guide.txt  --seconds 12 --format agnes --json
python3 scripts/lint_prompt.py evals/lint-fixtures/good_six.txt   --seconds 12 --format six --json
```

### 英文支持的三处改动（回归必看）

1. **三段标题中英双认**：`[Reference Materials]`/`[Core Idea]`/`[Visual Process]` 等。标签必须位于**行首**，行首允许 markdown 装饰（`##`/`###`/`#`/`>`/`-`/`**`/`__`/反引号）与 `[`/`【`，闭合装饰（`**`/`\\`/反引号）会被一并吸收、不残留进正文；正文中间出现的 "reference"/"concept"/"core idea" 不成段。中文别名与英文宽松写法都从同一张 `SECTION_LABELS` 表派生，不再各维护一份。
2. **英文否定子句先剥离再判分镜**：`Do not cut to another angle` 不再被当成切镜证据；边界为 `, . ; 换行 ▍ 或中文字符`，避免吞掉后文合法切镜。
3. **英文对话否定前缀**：`no dialogue / no narration / no lyrics / without voice-over` 归入「无台词」，不再误报「有说话但无引号原文」。另收紧 `TURN`（不含裸 `turns`，否则 "turns her head" 误判情绪转折）与文字告警（"no on-screen text" 不再要求写原文）。

**新增 JSON 键 `language`（en/zh/mixed/empty）**：只报告，不参与任何闸门；工作台既有键与退出码不变。

## 三、工作台契约验证（零配额）

`dsh-plugin-agnes-drama` smoke（281 项）：挂载本权威后 authority.mounted=true、writing.ran=true、夹具 writing.status=pass。指南三段格式经 --format six 传入时自动识别放行。

> **工作台只跑机检的一个子集**：插件调用 `lint_prompt.py /dev/stdin --seconds N --json`，不传 `--format/--mode/--model`，镜头数据也没有 mode 字段。因此在工作台里：格式按自动识别走（agnes/six 互认，h3 遗留格式认不出、会被当成 agnes 判「缺【核心创意】」）；**3 条模式专属硬闸与 4 条模式专属提示从不运行**（keyframe 切镜/双图首尾帧/占位符用途、reference 占位符、text 素材互斥与景别分层）；模型一律按默认 `flash` 判——Flash 的 1080P/视频素材两条硬闸会跑，但给主模型写的 1080P 提示词会在工作台被误拦。要在这些场景拿到完整结论，用命令行带上 `--mode`/`--model` 再跑一遍。
（工作台 smoke 在本机的外部插件仓运行，不随本仓库发布。）

## 四、可选真生成验证（须用户跑批授权）

路径 API Flash 限时免费 $0/秒；3 场景×1 seed（S1 仙侠固定机位/S2 漫剧情绪转折/S3 i2v 首帧接续）；须用户明确授权后提交（三重门：授权＋预算＋金丝雀）。判定人工盲评关键帧，AI 不打分、face_diff 不判情绪。熔断：503 独立重试不扣额度；500 超时重新投递。

## 五、语言 A/B（待授权，见 `language-strategy.md` 第五节）

同 seed、同 5s、逐句对应翻译，跑中英各 1 条，人工数「出现额外行人的帧数」。n=1 只能看有没有明显崩；要下"英文遵守率更高"的结论需 3 seed × 2 语言。

## 六、评测纪律

机检过≠成片好；B 级单模型同题材小样本换题材须复验；单变量三 seed 对照；检查都在文字阶段做（分镜改一镜近乎免费，成片后数十倍成本）。
