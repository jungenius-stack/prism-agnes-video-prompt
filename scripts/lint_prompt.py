#!/usr/bin/env python3
"""Lint for Agnes Video 2.5 / 2.5 Flash prompts (v0.39.5 · guide-supreme).

SUPREME AUTHORITY = references/template-guide.md (official 《Agnes Video 2.5
提示词模板指南》 v1.0, inherited verbatim). Hard checks below are derived from
that guide (G) plus wiki API transport facts (A). B-level local measurements
are WARNINGS only (the guide outranks them). Cross-model borrowings are dropped.

Default format = agnes (the guide three-part formula). If a guide three-part
prompt is passed with --format six, it is auto-detected as agnes, so guide-format
prompts still pass where a six-section container is expected.

Bilingual (v0.33.0): the default prompt BODY is English (see
references/language-strategy.md) while the three-part section labels stay the
guide's Chinese ones. Both Chinese and English labels are recognised, and
English negation ("no dialogue", "Do not cut to") is stripped before the
dialogue / one-take checks, so a compliant all-English prompt is not
false-flagged. The JSON gains one additive key, "language".

Workbench contract (host plugin runLint) — DO NOT BREAK:
    python3 lint_prompt.py /dev/stdin --seconds <N> --json
    The workbench passes no --format / --mode / --model: the format auto-detects,
    model defaults to flash, and the --mode gated checks simply do not run there.
stdout JSON keys (12): format, sections_found, events, criteria_blocks,
    official_six_covered[], official_six_missing[], hard_failures[], warnings[],
    word_count, seconds, language, note
Exit: 0 pass / 1 warnings only / 2 hard fail. JSON always printed with --json.

Every finding carries [Rxxx]. The rule table (判据 + 改法) is scripts/lint_rules.py,
rendered for humans in references/lint-rules.md — read THAT to understand a rule,
never reverse-engineer this file. Human output prints 判据/改法 inline; --brief drops it.

After changing this file, run BOTH guards (they exist because checks here have
sat in the code looking alive while never firing — see check_sites.py):
    python3 scripts/check_sites.py                        # every check must be reachable
    python3 scripts/extract_official_examples.py --gate   # no rule stricter than the guide

Material numbering follows the GUIDE: @图片1/@音频2/@视频3 (upload order).
<Picture N>/<Audio N>/<Video N> are accepted as API-transport variants.
Delivery channel (v0.40.0): the guide's own text is web-platform syntax (@图片N);
POST /v1/videos only binds <Picture N>/<Audio N>/<Video N>. Default --delivery api
therefore hard-fails @图片N (R055) — a prompt copied from the guide's cases would
otherwise upload images that never bind. Pass --delivery web to judge guide-syntax
drafts (the official-example gate does exactly that).
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lint_rules import RULES  # noqa: E402


class RuleList(list):
    """机检结果列表：append(code, msg) 自动加 [Rxxx] 前缀。

    JSON 里仍是字符串数组（hard_failures / warnings），键数与类型都没变；
    只是每个字符串开头多了编号，workbench 照旧能解析。

    DISABLED（v0.40.1）：仅供 scripts/rule_utility.py 的留一法效用评估使用——
    被关掉的规则不产生任何结果条目，用来量「这条规则到底改变了多少条判定」。
    正常跑机检时它恒为空。
    """

    def append(self, code, msg=""):
        if code not in RULES:
            raise KeyError("unknown rule id: %s" % code)
        if code in DISABLED:
            return
        list.append(self, "[%s] %s" % (code, msg))


# 留一法效用评估用的开关集合；正常机检恒为空。
DISABLED = set()

# --- guide three-part formula (G, supreme) ----------------------------------
# ONE source of truth for section labels (v0.39.5).
# Until now the format DETECTOR and the section SLICER kept two hand-maintained
# alias lists that had already drifted (the detector knew "[Materials Reference]"
# and "visual progression", the slicer did not), and neither understood markdown
# decoration. Measured consequences before the fix:
#   * "## 核心创意"  → detected as present, sliced as EMPTY → every core-scoped
#     check silently fell back to whole-text matching (the v0.34.0 bug came back)
#   * "**【核心创意】**\" (the guide's OWN markdown rendering) → body polluted by
#     "**" and "\" → false "核心创意写成了 2 行"
#   * "**[Core Idea]**" / "## Core Idea" → not detected at all → false hard fails
#   * 棱镜版's 【全局设定】 block was absorbed into the core section.
SECTION_LABELS = {
    "material": (r"参考素材说明|素材说明",
                 r"reference[ \t]+materials?|materials?[ \t]+reference|reference[ \t]+notes|references"),
    "core": (r"核心创意",
             r"core[ \t]+idea|core[ \t]+concept|core[ \t]+creative[ \t]+concept|concept"),
    "process": (r"画面过程(?:说明|描述)|画面过程",
                r"visual[ \t]+process|shot[ \t]+description|visual[ \t]+description"
                r"|visual[ \t]+progression|process[ \t]+description"),
    # 棱镜版 (prism-agnes-video-prompt) 专属块。只参与切片，不参与三段识别。
    "global": (r"全局设定",
               r"global[ \t]+settings|global[ \t]+constraints|global[ \t]+setup"),
}
AGNES_KEYS = ("material", "core", "process")
# Decoration a header may carry: ATX '#', quote '>', bullets, emphasis, backticks.
# A bare label must end the line or be followed by ':'; a bracketed label may be
# followed by content, and may sit anywhere (the appendix skeleton puts all three
# labels on ONE line).
# CLOSING decoration (v0.39.5): the opening run alone is not enough — for
# "`【核心创意】`" the closing backtick used to stay in the body as a lone "`" line
# and produced a false「核心创意写成了 2 行」. Closing **, __, *, _, ` (in any
# order, with spaces) are consumed too, for bracketed AND bare labels.
_DECO_CLOSE = r"(?:[ \t]*(?:\*\*|__|\*|_|`))*[ \t]*"


def _label(key):
    cjk, en = SECTION_LABELS[key]
    return "(?:" + cjk + "|" + en + ")"


def _header_pattern(key):
    lab = _label(key)
    bracketed = r"[\[【][ \t]*" + lab + r"[ \t]*[\]】]" + _DECO_CLOSE + r"(?:[:：][ \t]*)?\\?[ \t]*"
    bare_eol = lab + _DECO_CLOSE + r"\\?[ \t]*(?=\r?$)"
    bare_colon = lab + _DECO_CLOSE + r"[:：][ \t]*"
    return (r"(?:(?m:^[ \t>#*_`~+•·\-]*(?:\*\*|__|\*|_)?[ \t]*(?:" + bracketed + r"|" + bare_eol + r"|" + bare_colon + r"))"
            r"|" + bracketed + r")")


HEADER_RE = {k: re.compile(_header_pattern(k), re.IGNORECASE) for k in SECTION_LABELS}

# Chinese labels are the guide's own and match anywhere. English labels must sit
# at line start (or be bracketed / decorated) to avoid false hits on the words
# "reference"/"concept" inside ordinary prose. Derived from SECTION_LABELS so the
# detector and the slicer can never drift apart again.
_LOOSE_EN = {k: SECTION_LABELS[k][1] for k in AGNES_KEYS}
AGNES_RE = []
for _k in AGNES_KEYS:
    _pat = (r"(?:" + SECTION_LABELS[_k][0] + r")"
            r"|(?m:^[ \t>#*_`~+•·\-]*[\[【]?[ \t]*(?:" + _LOOSE_EN[_k] + r")[ \t]*[\]】]?(?:\*\*|__|\*|_)?[ \t]*[:：]?[ \t]*\\?(?=[ \t:：\\]|$))"
            r"|" + _header_pattern(_k))
    AGNES_RE.append((_k, re.compile(_pat, re.IGNORECASE)))
# Every header token of every key — used to strip headers out of probe windows.
ANY_HEADER = re.compile("|".join(_header_pattern(k) for k in SECTION_LABELS), re.IGNORECASE)


def find_headers(text):
    """All section headers as [(start, end, key)], left to right, overlaps resolved."""
    marks = []
    for key, rx in HEADER_RE.items():
        for m in rx.finditer(text):
            marks.append((m.start(), m.end(), key))
    marks.sort(key=lambda t: (t[0], -t[1]))
    out = []
    for st, en, key in marks:
        if out and st < out[-1][1]:
            continue  # inside the previous header token
        out.append((st, en, key))
    return out


def split_sections(text):
    """Return {section_key: body_text}. A section runs to the next header.

    Absent sections are "" (never None). The header token itself — including
    markdown decoration, trailing ':' and a hard line break — is NOT part of the
    body, so a bold header cannot inflate the core line count.
    """
    out = {k: "" for k in SECTION_LABELS}
    marks = find_headers(text)
    for i, (st, en, key) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        body = text[en:end]
        out[key] = (out[key] + "\n" + body) if out[key] else body
    return out


def has_section(text, key):
    """True when the header for `key` is actually present (absent ≠ empty body)."""
    return bool(HEADER_RE[key].search(text))


# --- per-segment helpers -----------------------------------------------------
# A time segment is "0–4秒 / 0-4s / 3 to 8 seconds". Segment-level checks need to
# know how many segments exist and whether each one carries a 反向 clause.
SEGMENT = re.compile(r"\d+(?:\.\d+)?\s*(?:[–—\-~至到]|to)\s*\d+(?:\.\d+)?\s*(?:秒|s\b|seconds?)", re.IGNORECASE)
# 指南 §2.3 允许「按时间轴**或故事线**分段」：没有时间码时，按先后节拍分段同样合规。
# R016（硬闸）只拦「既无时间码、又不足 2 个先后节拍」的稿子，避免比指南更严。
# 节拍词必须落在句首/行首，且后面跟 ≥4 字，避免把「再次抬头」这类句中词算成节拍。
STORY_BEATS = re.compile(
    r"(?:^|[。；;\n])\s*(?:首先|随后|然后|接着|紧接着|之后|最后|最终)\s*[^。；;\n]{4,}"
    r"|(?:^|[。；;\n])\s*(?:first|then|next|afterwards?|finally)\b[^.;;\n]{4,}",
    re.IGNORECASE)
# --- time segments vs tail (v0.39.5) -----------------------------------------
# The last time segment used to run to the END of the 画面过程 section, so it
# swallowed every ▍ block after it. Two measured consequences: lyrics quoted in
# ▍声音 were counted as the last segment's dialogue ("3 秒塞了 21 字台词" on a
# segment that has no dialogue), and a per-segment 反向 check could never fire
# for the very case it described. ▍ blocks and an unlabeled negation line are
# TAIL: they are constraints on the whole prompt, not segment content.
_BLOCK_LINE = re.compile(r"^[ \t]*▍")
# A timecode line may carry markdown emphasis — the guide's own cases render it as
# "**0–3 秒**". Line-anchored matching that ignored the decoration made cases
# 一/三/四/五 look unsegmented (caught by the segment-count unit check).
_SEG_LINE = re.compile(r"^[ \t>*_`~#]*(?:正向[:：][ \t]*)?" + SEGMENT.pattern + r"[ \t*_]*", SEGMENT.flags)
_GLOBAL_NEG_LINE = re.compile(
    r"^[ \t]*(?:不要|不得|禁止|非叙事性音乐|不添加|不出现|不生成|不额外|"
    r"no\s|do\s+not|without|never)", re.IGNORECASE)


def split_process_segments(proc):
    """Return (segments, tail). A timecode line starts a segment; ▍ blocks are
    sticky tail; an unlabeled negation line is tail but not sticky (a later
    timecode opens a new segment again). Labeled 「反向：」 lines stay in their
    segment — that is the official case-1 layout."""
    segs, tail, cur, in_tail = [], [], None, False
    for line in proc.split("\n"):
        if _BLOCK_LINE.match(line):
            in_tail = True
        if not in_tail and _SEG_LINE.match(line):
            cur = [line]
            segs.append(cur)
            continue
        if in_tail or cur is None:
            tail.append(line)
            continue
        lab = line.lstrip()
        if _GLOBAL_NEG_LINE.match(lab) and not re.match(r"(?:正向|反向)[:：]", lab):
            tail.append(line)
            continue
        cur.append(line)
    return ["\n".join(x) for x in segs], "\n".join(tail)


# --- negation-aware clause stripping -----------------------------------------
# Chinese exclusion lists are ENUMERATIONS: the negation is written once, then the
# forbidden items are joined with 、 — "不要人声、对白、歌词、犬吠和旁白". Judging
# fragment by fragment reads 旁白 as a dialogue cue and hard-fails the official
# example_6.
#
# SCOPE RULE (v0.39.5 — the first cut over-reached and could bypass a HARD gate):
#   * a negation governs the rest of ITS OWN fragment and every 、-joined item;
#   * a ，/, opens a NEW clause — the negation does NOT carry into it (Chinese);
#   * for an English list ("no dialogue, lyrics or narration") the comma does
#     carry, unless the next fragment opens a new clause ("…, the boy walks on");
#   * text BEFORE the negation cue inside one fragment stays affirmative.
# Before this, "不要切镜，他说了几句话" dropped the dialogue verb and the
# "台词必须写原文" gate never fired, while the same sentence with the clauses
# swapped did fire.
_NEG_CUE = re.compile(
    r"不要|不得|不能|禁止|避免|不出现|不添加|不生成|不额外|不保留|不继承|不增加|不加入|"
    r"不用于|不再|无需|没有|不放|不写|不用|禁(?=[\u4e00-\u9fff])|"
    r"无(?:台词|对白|人声|旁白|字幕|文字|可读文字|歌词|音乐|背景音乐|BGM|标志|水印)|"
    r"\bno\b|\bnot\b|\bnever\b|\bwithout\b|\bavoid\b|\bdo\s+not\b|\bdon't\b|\bmust\s+not\b|\bshould\s+not\b",
    re.IGNORECASE)
_SENT_SPLIT = re.compile(r"(?<=[。；;！!？?])|\n")
_FRAG_SPLIT = re.compile(r"([，,、])")
_CJK_CHAR = re.compile(r"[\u4e00-\u9fff]")
# English words that open a NEW clause: what follows is no longer under the
# negation that came before the comma.
_NEW_CLAUSE_EN = re.compile(
    r"^(?:the|a|an|this|that|these|those|there|it|its|he|she|they|we|i|you|"
    r"then|but|while|as|so|and\s+then|after|before|when|if)\b", re.IGNORECASE)


def _inherits_neg(delim, frag):
    """Does `frag` (which follows `delim`) stay under an earlier negation?"""
    if delim == "、":
        return True
    if delim in ("，", ","):
        if not _CJK_CHAR.search(frag) and not _NEW_CLAUSE_EN.match(frag.strip()):
            return True
    return False


def strip_negated(text):
    """Remove text that sits under a negation, keeping affirmative clauses.

    Used only by probes that ask "was a forbidden thing mentioned?" (dialogue,
    slow-motion, on-screen text). Positive-presence probes must NOT use this:
    over-stripping there would hide a real mention and make the warning miss.
    """
    kept = []
    for sent in _SENT_SPLIT.split(text):
        if not sent.strip():
            continue
        neg = False
        delim = None
        parts = []
        for tok in _FRAG_SPLIT.split(sent):
            if tok in ("，", ",", "、"):
                delim = tok
                continue
            if neg:
                if _inherits_neg(delim, tok):
                    continue          # still excluded
                neg = False           # a new clause begins: the negation ends here
            m = _NEG_CUE.search(tok)
            if m:
                prefix = tok[:m.start()]
                if prefix.strip():
                    parts.append(prefix)
                neg = True
                continue
            parts.append(tok)
        if parts:
            kept.append("，".join(parts))
    return "。".join(kept)


# --- content-slot probes (WARNING-only, calibrated against the official set) --
# These exist because the machine check used to verify only that a section was
# PRESENT, never that it said anything. The thresholds are deliberately loose:
# every probe is calibrated so that at least ~85% of the official complete
# examples pass, because a check that fails the official reference is wrong by
# definition. Anything below is a nudge, never a gate.
SHOT_SIZE = re.compile(
    r"远景|全景|中景|近景|特写|大特写|微距|广角|长焦|"
    r"wide\s+shot|close[- ]?up|medium\s+shot|extreme\s+close|wide[- ]angle|macro", re.IGNORECASE)
CAMERA_MOVE = re.compile(
    r"镜头|运镜|机位|固定机位|一镜到底|推进|推近|拉远|横移|环绕|跟拍|摇镜|摇|俯|仰|"
    r"camera|push\s+in|pull\s+out|tracking|pan|tilt|zoom|static|dolly|orbit", re.IGNORECASE)
# Core-idea five slots. Person/place probes are intentionally broad: the official
# examples use 女子/少年/拍摄者/贵宾犬 and 街道/厨房/杯/荒漠/影棚 — a narrow noun
# list would flag the reference set.
# Deliberately broad. The probe only needs to answer "is there a subject at all",
# not "is the subject well described" — a narrow noun list flagged the official
# 白鹤 example as having no subject, which is exactly the false positive this
# probe must never produce.
CORE_PERSON = re.compile(
    r"女|男|少年|少女|孩童|人|角色|主角|手|狗|猫|犬|马|鹤|鸟|兽|鱼|动物|产品|物体|"
    r"车|船|花|树|拍摄者|我|他|她|"
    r"woman|man|girl|boy|person|character|subject|hand|bird|animal|product|object",
    re.IGNORECASE)
CORE_PLACE = re.compile(
    r"街|巷|海|山|城|房间|厨房|杯|栈道|灯塔|店|窗|桥|森林|河|广场|荒漠|影棚|道路|"
    r"湿地|芦苇|水面|湖|谷|崖|港|村|室内|室外|天空|地面|"
    r"studio|desert|road|alley|street|sea|canyon|city|harbor|room|kitchen|sky|wetland|lake",
    re.IGNORECASE)
# 风格 slot in the core line: 质感/色调/MV/写实/电影… The official examples put it
# here ("写实电影质感" / "日系夏日青春MV" / "实拍魔幻现实主义风格").
STYLE_IN_CORE = re.compile(
    r"风格|写实|电影|质感|色调|冷调|暖调|冷色|暖色|魔幻|现实主义|日系|青春|MV|纪实|"
    r"动画|插画|3D|实拍|"
    r"realis|cinematic|style|tone|palette|documentary|anime|illustrat", re.IGNORECASE)
ACTION = re.compile(
    r"走|跑|停|回头|转身|抬|落|放|按|取|倒|敲|升|亮|驶|看|撑|打开|形成|汇聚|穿过|到达|"
    r"站在|置身|眨眼|呼吸|抬头|低头|坐下|起身|伸|握|举|说|讲|喊|问|答|念|唱|"
    r"转为|变成|由.{0,8}变|情绪|表情|震惊|愤怒|恐惧|喜悦|悲伤|"
    r"walk|run|turn|stop|lift|press|pour|open|rise|glance|stand|sit|hold|reach|"
    r"turns?\s+(?:to|into)|becomes?|shifts?\s+to|expression",
    re.IGNORECASE)
# --- §2.3 画面过程：音效 / 台词密度 / 切镜 / 画外音 -------------------------
# 每条都在官方 8 个完整示例上校准过，注释里写明覆盖分母。
SFX_PROBE = re.compile(
    r"声|音效|环境音|雨声|脚步声|风声|海浪|铃声|卡点声|BGM|配乐|音乐|"
    r"sound|sfx|ambien|music|silence|beat|footstep|rain\s+sound",
    re.IGNORECASE)
QUOTED_TEXT = re.compile(r'[“"「]([^”"」]{2,})[”"」]')
# --- ONE cut vocabulary (v0.39.5) --------------------------------------------
# "Cut" used to be spelled three different ways in three regexes (CUT_TO, CUT_SENT,
# SHOTMARK). Measured result: the one-take hard gate — the guide's「最常见的矛盾」
# — was bypassed by 7 of 14 ordinary phrasings: 切换到 / 切换近景 / 转场到 / 跳切 /
# cut away to / 分镜2 / shot 2. Every check that asks "is there a cut?" now reads
# this one list. 切换 alone is ambiguous (灯光切换), so it only counts when it
# points at a shot/scene/framing.
_CJK_NUM = r"[一二三四五六七八九十\d]+"
CUT_MARK = re.compile(
    # 「剑光斜切到右下」「刀锋划切至肩甲」是物理动作，不是切镜；紧邻 斜/划/割 时不算。
    r"(?<![斜划割])切到|(?<![斜划割])切至|(?<![斜划割])切向|(?<![斜划割])切入"
    r"|硬切|跳切|直切|分切"
    r"|切换(?=[到至成]|镜头|画面|景别|场景|构图|[远中近全]景|特写)"
    r"|(?:镜头|画面|景别)切换"
    r"|转场(?=[到至]|镜头|画面)|硬转场"
    r"|镜头\s*" + _CJK_NUM + r"(?!\s*镜到底)"
    r"|分镜\s*" + _CJK_NUM +
    r"|(?:下一个|下一)(?:镜头|shot)"
    r"|\[Shot\s*\d+\]"
    r"|\bshots?\s*\d+\b"
    r"|\bcuts?\s+(?:to|away|back|in)\b"
    r"|\b(?:cross[- ]?cut|jump[- ]?cut|hard[- ]?cut)\b"
    r"|\bnext\s+shot\b",
    re.IGNORECASE)
CUT_TO = CUT_MARK
# 三层景别（指南 §4.3 的分层建议：大全景交代空间 / 中景承载动作 / 特写强调细节）
SHOT_TIERS = [
    re.compile(r"大全景|远景|全景|wide\s+shot|extreme\s+wide|full\s+shot", re.IGNORECASE),
    re.compile(r"中景|medium\s+shot", re.IGNORECASE),
    re.compile(r"近景|特写|close[- ]?up", re.IGNORECASE),
]
# 画外音：官方 9 个示例一个都没有，所以只做窄规则——出现"声音说/有人说话"这类
# 未指明画内画外的写法时才提示。判"必须写画外"会把正常对白判错。
VAGUE_SPEAKER = re.compile(
    r"(?:一个|有个|某)?声音(?:说|响起|传来)[:：]|有人(?:说|开口)[:：]|"
    r"a\s+voice\s+(?:says|said)",
    re.IGNORECASE)
VO_MARK = re.compile(r"画外音|画外说话人|画外|voice[- ]?over|\bVO\b|off[- ]?screen",
                     re.IGNORECASE)
# --- §3 镜头拆解：切镜主体 / 连贯性 / 跨 shot 台词 ---------------------------
# 校准分母：官方 8 个完整示例里，真实切镜句 1/1 点了主体，连贯性表述 6/8 有。
# 跨 shot 台词：官方 2 段台词都不以省略号结尾，所以"省略号断句"这条对官方 0 误命中。
CUT_SENT = CUT_MARK  # same list as CUT_TO / SHOTMARK — see "ONE cut vocabulary"
SUBJECT_WORD = re.compile(
    r"男|女|人|角色|少年|少女|主角|他|她|手|狗|猫|鹤|贵宾犬|人物|身影|"
    r"man|woman|girl|boy|person|character|subject|figure",
    re.IGNORECASE)
CONTINUITY = re.compile(
    r"连贯|一致|不变|保持|延续|统一|沿用|前后|"
    r"continuity|consistent|unchanged|same\s+(?:light|palette|framing)",
    re.IGNORECASE)
# 一句台词被切开时的视觉信号：省略号/破折号/悬空引号
TRUNCATED_LINE = re.compile(r'[“"「][^”"」]{1,}(?:……|\.\.\.|——|--)[”"」]?')
BRIDGE = re.compile(r"接(?:着)?上个\s*shot|承上|紧接上(?:个)?(?:shot)?|继续(?:说|道)|接着(?:说|往下)",
                    re.IGNORECASE)
# Measurable anchors for the 核心原则 probe. The word list itself is EMPTY_WORDS
# further down (unchanged since v0.31) — only the anchor set is new, because the
# old DETECTABLE probe was narrower (missed 占画面/三分之/景深) and made the
# warning fire on shots that were already filmable.
MEASURABLE = re.compile(
    r"\d+\s*mm|f/\d|色温|\d{3,4}\s*k\b|kelvin|光比|颗粒|焦段|光圈|逆光|轮廓光|侧光|"
    r"占画面|三分之|留白|景深|"
    r"aperture|focal\s+length|grain|depth\s+of\s+field|rule\s+of\s+thirds", re.IGNORECASE)


# --- six-section headers (wiki suggestion, optional / workbench compat) ------
SIX = [
    ("subject_scene", r"1\.?\s*SUBJECT\s*&\s*SCENE|主体与场景"),
    ("action_change", r"2\.?\s*ACTION\s*&\s*CHANGE|动作与变化"),
    ("camera_language", r"3\.?\s*CAMERA\s*LANGUAGE|镜头语言"),
    ("visual_style", r"4\.?\s*VISUAL\s*STYLE|视觉风格"),
    ("sound_rhythm", r"5\.?\s*SOUND\s*&\s*PACING|声音与节奏"),
    ("consistency", r"6\.?\s*CONSISTENCY|一致性要求"),
]
SIX_RE = [(k, re.compile(p, re.IGNORECASE)) for k, p in SIX]

# --- placeholders: GUIDE @图片N primary; API <Picture N> transport variant ---
PLACEHOLDER = re.compile(r"@\s*(图片|音频|视频)\s*(\d+)|<\s*(picture|audio|video)\s*(\d+)\s*>", re.IGNORECASE)
# 交付通道（v0.40.0）：API 只认 <Picture N>/<Audio N>/<Video N>；@图片N/@音频N/@视频N 是
# 网页端写法，POST /v1/videos 不会把素材绑定到这些编号上——上传了图也等于没传。
# 官方指南正文（最高指示）通篇用 @图片N，所以模型照案例写会静默失效；R055 在
# delivery=api 下硬拦。官方示例本身是网页端写法，守门脚本用 --delivery web 判它们。
WEB_PLACEHOLDER = re.compile(r"@\s*(?:图片|音频|视频)\s*\d+")
USAGE = re.compile(r"参考|用途|作为|饰演|扮演|场景|风格|构图|音色|节奏|动作|运镜|首帧|尾帧|关键帧|故事版|复用|锁定|锁脸|形象|提供|reference|is the|as the|for the|appearance|location|rhythm|style", re.IGNORECASE)

# --- asset-tag probes (v0.35.0) ----------------------------------------------
# references/asset-tags.md maps the guide's 13 usage tags onto API fields. Three
# of them (动作参考/运镜参考/视频编辑) need videos[], which Flash rejects with 400
# "videos is not supported" — so a video placeholder in a Flash prompt is a HARD
# failure, not a style issue. Everything else below is a hint.
VIDEO_PH = re.compile(r"@\s*视频\s*\d+|<\s*video\s*\d+\s*>", re.IGNORECASE)
# The guide's 13 tags, plus the loose phrasings the official examples actually use
# (形象/场景/动作与运镜/雨声和环境氛围 …), because the guide itself accepts free
# description — only an obviously-invented tag is worth flagging.
KNOWN_TAGS = re.compile(
    r"人物参考|物体参考|场景参考|关键帧|音色参考|故事版|风格参考|构图参考|"
    r"音频复用|音频部分复用|动作参考|运镜参考|视频编辑|"
    r"形象参考|外观参考|人物形象|场景|风格|构图|动作与运镜|音频|音色|"
    r"首帧|尾帧|环境氛围|"
    r"character|object|scene|style|composition|keyframe|voice|storyboard|"
    r"audio|motion|camera|appearance|ambience|reference",
    re.IGNORECASE)
# "作为 XXX 参考" where XXX looks like an invented tag (2-8 chars, not a known one).
TAG_CLAIM = re.compile(r"(?:作为|用作|充当)\s*([^，。；,;\n]{2,12}?)\s*(?:参考|素材|依据)")
# 首帧/尾帧 wording is mandatory for keyframe mode (guide §2.1 关键帧 row).
KEYFRAME_WORD = re.compile(r"首帧|尾帧|关键帧|first\s+frame|last\s+frame", re.IGNORECASE)

# --- parsing probes ----------------------------------------------------------
EVENT = re.compile(r"\b(?:event|beat)\s+(?:one|two|three|four|five|six|seven|eight|nine|ten|\d+)\b|事件\s*[一二三四五六七八九十\d]+", re.IGNORECASE)
CRITERIA = re.compile(r"what must be visible|visible evidence|must be visible|必须可见|可见判据|画面必须|正向", re.IGNORECASE)
# [A] transport: API parameters must not be written into the prompt body.
PARAM_LINE = re.compile(r"(?m)^\s*(model|mode|seconds|size|aspect_ratio|seed|first_frame|last_frame|images|audios|videos|n|width|height|fps|num_frames|negative_prompt|enhance|enhanced_prompt|rewrite)\s*[=:]", re.IGNORECASE)
# [G] principle 2: dialogue must quote the original line.
# v0.39.3: 原来只认「说：」带冒号的写法，于是「他说了几句话」「她低声道」这类
# **正是"没写原文"的典型**反而漏检。补上不带冒号的动词变体。
# 对官方 9 示例校准：误判 0/9。
DIALOGUE_VERB = re.compile(
    r"说道|说：|说:|台词|对白|喊道|问道|答道|继续说|旁白|"
    r"说(?:了|着|出)|讲了?(?:一段|几句|一句|一些)|念(?:出|了|着)|"
    r"开口(?:说|道)?|低声道|小声说|轻声道|喃喃|嘀咕|"
    r"says|speaks|dialogue|voice[- ]?over|saying|whispers|mutters",
    re.IGNORECASE)
# 否定前缀：中文「不要人声/对白…」＋英文 "no dialogue / without voice-over / no narration"。
# 英文分支必须在「否定词 + 名词」的紧邻位置，否则 "There is no wind and no dialogue" 之外的
# 普通 "no" 也会吞掉后文，导致漏检真台词。
DIALOGUE_NEG = re.compile(
    r"(?:无|没有|不|禁|无需|不要|不添加|不出现|不保留)\s*(?:(?:人声|对白|台词|旁白|说话|歌词|演唱|says|dialogue|voice[- ]?over)\s*[、，,和与及]?\s*)+"
    r"|(?:no|without|zero|never\s+any)\s+(?:(?:spoken\s+)?(?:dialogue|dialog|speech|voice[- ]?over|voiceover|narration|lyrics?|singing|talking)\b[\s,、/&-]*)+",
    re.IGNORECASE)
QUOTED = re.compile(r"[\"“]([^\"”]{1,160})[\"”]")
# [G] principle 6 / §3.3: one-take vs multi-shot must not be combined.
ONESHOT = re.compile(r"一镜到底|one\s*continuous\s*take|single\s*unbroken\s*shot", re.IGNORECASE)
# 负向先行排除「镜头一镜到底」：否则「一镜到底」里的「镜头一」被误读成分镜标记「镜头1」。
# CUT_MARK already excludes 「镜头一(镜到底)」 via the (?!\s*镜到底) lookahead.
SHOTMARK = CUT_MARK
# [G] principle 4: reverse clause is mandatory.
REVERSE = re.compile(r"反向|不要|不得|不能|禁止|避免|不添加|不出现|不生成|不额外|不保留|不继承|N/A|non_diegetic_music|no\s|without|never|do not", re.IGNORECASE)
# v0.40.1：正向排他写法同样算「排除约束」。行业实证是视频模型普遍读不懂否定——
# Amazon Nova Reel 官方文档明写「请勿使用否定词…模型无法理解否定，会得到相反结果」；
# 本技能 language-strategy 的 R3 也早就要「把排他写成正向短句」。指南原则4 要求
# 「不想要的元素必须明确排除」，「街上空无一人，她是画面里唯一的人」同样满足。
# 修前实测：一份全篇正向排他的合规稿被 R008 判硬失败（与自己的语言策略自相矛盾）。
POSITIVE_EXCLUSIVE = re.compile(
    r"空无一人|空荡荡|四下无人|别无他人|唯一|只有一[个位人]|仅有|独自一人|独自"
    r"|the\s+only\b|only\s+one\b|exactly\s+one\b|no\s+one\s+else|alone\s+in\b",
    re.IGNORECASE)
# [G] principle 7: on-screen text must be quoted verbatim.
# 英文分支先剥离否定短语（"no on-screen text" 不该要求写原文）。
TEXT_AFFIRM = re.compile(r"显示标题|出现英文|出现文字|海报上|招牌|字幕显示|标题为|写着|显示：“|出现可读文字", re.IGNORECASE)
TEXT_AFFIRM_EN = re.compile(
    r"\b(?:on[- ]screen\s+(?:text|title|copy)|title\s+card|the\s+sign\s+(?:says|reads)|"
    r"(?:sign|poster|screen|banner)\s+(?:says|reads)|displays?\s+the\s+(?:title|text))\b",
    re.IGNORECASE)
# [G] principle 10: audio replication / lip-sync must attach lyrics.
AUDIO_REPL = re.compile(r"音频复刻|对口型|嘴型与歌词|演唱|歌词同步|复刻素材|音色与旋律", re.IGNORECASE)
LYRICS = re.compile(r"歌词[为是：:]|具体歌词|歌词原文|歌词[“\"]", re.IGNORECASE)
# 指南 §2.1「音频复刻」的三件套：歌词原文 + 保留清单 + 不重演的约束。
# 官方 2 个含"音频复刻/对口型"的示例（example_8/9）保留清单 2/2 都写了 → 有统计依据，
# 但仍设成警告：指南措辞是"强烈建议"，不是"必须"。
# 指南 §2.1「关键特征强调」：官方示例的「锁定…」后面都跟 29–54 字的具体特征清单。
# 只跟「她的样子」这类空词的，等于没说。阈值取"锁定后 ≤6 字就遇到标点"＋几个空词，
# 是对 9 个官方示例校准过的（0 误命中）。
# BUGFIX (v0.36.1): the first cut also flagged "锁定[≤5字][标点]", which condemned
# "锁定海边木栈道。" — a legitimate 5-char concrete anchor. Narrowed to two cases
# that are actually unactionable: a pure vague noun, or a single-character object
# ("锁定脸。"). Calibrated so all 9 official 锁定 lists (29–54 chars) pass.
VAGUE_LOCK = re.compile(
    r"锁定(?:她的|他的|其|这个|那个)?(?:样子|模样|感觉|气质|氛围|效果)(?=[，。；,;\n]|$)|"
    r"锁定(?:她的|他的|其)?[^，。；,;\n]{0,2}[，。；,;]",
    re.IGNORECASE)
KEEP_LIST = re.compile(
    r"保留[^。；\n]{0,40}(?:人声|音色|歌词|旋律|伴奏|节奏|时间点)|"
    r"保留原音频|keep[^.;\n]{0,40}(?:vocal|timbre|melody|rhythm|tempo)",
    re.IGNORECASE)
NO_RERENDER = re.compile(
    r"不重新演唱|不重新录制|不改变速度|不增删内容|不重新生成|"
    r"do\s+not\s+re-?sing|no\s+re-?rendering|keep\s+the\s+original\s+audio",
    re.IGNORECASE)
# [G] pitfall: wanting music yet saying "no BGM" is a contradiction.
WANT_MUSIC = re.compile(r"使用.{0,12}音乐|背景音乐[：:]|配乐[：:]|BGM[：:]|电子音乐|爵士节拍|时尚电子"
                        r"|(?:background\s+music|soundtrack|\bBGM\b|score)\s*(?:plays|starts|swells|rises|cuts\s+in)|(\bwith|to)\s+(?:an?\s+)?(?:upbeat|driving|somber|tense|gentle|electronic)\s+(?:score|soundtrack|music)",
                        re.IGNORECASE)
NO_BGM = re.compile(r"不要.{0,6}背景音乐|不要额外添加背景音乐|不要\s*BGM|非叙事性音乐[：:]\s*N/A"
                    r"|\b(?:no|without|zero)\s+(?:any\s+)?(?:extra\s+)?(?:background\s+music|\bBGM\b|non[- ]diegetic\s+music|music\s+bed)\b",
                    re.IGNORECASE)
# [G] core idea: duration + aspect are written into 核心创意 (official examples).
DURATION_IN_TEXT = re.compile(r"\d+\s*秒|\d+\s*s\b|\d+\s*seconds", re.IGNORECASE)
ASPECT_IN_TEXT = re.compile(r"\d+\s*:\s*\d+|横版|竖版|横屏|竖屏", re.IGNORECASE)
# [A] transport: Flash only 720P.
NON720 = re.compile(r"\b1080P\b|\b2K\b|\b1K\b|\b4K\b", re.IGNORECASE)
# [长度] v0.40.1：正文非空白字符上限（只提示）。官方 8 个完整示例最长 1422。
PROMPT_TOO_LONG = 1500
SLOWMO = re.compile(r"慢动作|slow[- ]?motion|升格", re.IGNORECASE)
# [B] supplements (warnings only).
# 英文侧只认「情绪/表情/语气 + turns|shifts」与「turns|shifts to|into 情绪词」，
# 不含裸 turns —— 否则 "turns her head toward the camera" 会被误判成情绪转折。
# BUGFIX (v0.39.4): 原来裸匹配「情绪」「变得」，于是官方案例四的「唱到情绪上扬处」
# 与案例五的「人物从小幅远景逐渐变得清晰」都被当成情绪转折（误判 2/2）。
# 现在要求"主体词 + 转变动词"的完整结构，或「转为/变成 + 情绪词」。
TURN = re.compile(
    r"(?:情绪|表情|神情|神色)\s*(?:由|从)[^，。；]{0,12}?(?:转为|变成|变为|变到|转成)"
    r"|(?:表情|神情|神色)\s*(?:变得|转为|转成)"
    r"|(?:转为|变成|变为)\s*(?:震惊|惊讶|愤怒|恐惧|喜悦|悲伤|绝望|错愕|欣喜|悲痛|惊恐|平静)"
    r"|(?:expression|mood|emotion)\s+(?:turns?|shifts?|changes?)\b"
    r"|(?:turns?|shifts?|changes?)\s+(?:to|into)\s+(?:shock|anger|fear|joy|sadness|despair|surprise|disgust|calm)",
    re.IGNORECASE)
EMOTION = re.compile(r"震惊|惊讶|愤怒|恐惧|喜悦|悲伤|绝望|温柔|厌恶|焦虑|释然|错愕|欣喜|悲痛|惊恐|平静|shock|angry|fear|joy|sad|despair|gentle|surprised", re.IGNORECASE)
EMPTY_WORDS = re.compile(r"电影感|高级感|氛围感|史诗感|大片感|\bcinematic\b|\bepic\b|\bmasterpiece\b|\bbest quality\b|\b8k\b", re.IGNORECASE)
DETECTABLE = re.compile(r"\d+\s*mm|f/\d|film stock|kodak|grain|kelvin|\d{4}\s*k\b|色温|光比|颗粒|焦段|逆光|轮廓光|胶片", re.IGNORECASE)
CJK = re.compile(r"[一-鿿]")
KEYFRAME = re.compile(r"首帧|尾帧|first frame|last frame|held exactly|supplied", re.IGNORECASE)

OFFICIAL_SIX_PROBES = [
    ("subject_scene", r"少年|女子|男子|人物|角色|猫|船|巷|街|房间|桥|店|森林|窗|woman|man|girl|boy|cat|alley|street|room|character|subject"),
    ("action_change", r"回头|转身|抬|落|推|拉|走|跑|开|步|滑|放|击|moves?|turns?|lifts?|walks?|rises?|opens?|steps?|then|finally"),
    ("camera_language", r"固定|推近|拉远|横移|环绕|跟拍|景别|特写|全景|中景|远景|static|push in|tracking|pan|tilt|zoom|close[- ]up|wide shot"),
    ("visual_style", r"冷调|暖调|光|色|颗粒|质感|写实|light|kelvin|colour|color|palette|texture|grain|warm|cold|shadow|photoreal"),
    ("sound_rhythm", r"雨声|脚步|环境声|台词|配乐|节奏|音效|sound|rain|footstep|voice|says|audio|music|silence|beat|tempo"),
    ("consistency", r"不变|保持|同一|一致|锁定|stays?|remains?|unchanged|same|consistent|constant|exactly one"),
]
# 棱镜版【全局设定】静态三维（wiki 六要素①④⑥）的子标签，中英都认（英文正文是默认）。
# OFFICIAL_SIX_PROBES 只对全文做关键词命中：把「视觉风格：」整行删掉照样 covered=6/6，
# 所以 R053 按位置（只在【全局设定】块内）＋按空壳（冒号后无实际内容）判。
PRISM_STATIC_SLOTS = [
    ("主体与场景", r"主体与场景|subject\s*(?:&|and)\s*scene"),
    ("视觉风格", r"视觉风格|visual\s*style"),
    ("一致性要求", r"一致性要求|consistency"),
]
_SLOT_FILLER = re.compile(r"[\[【(（][^\]】)）]*[\]】)）]|[*_`~>#\s]|[，。；、：:,.!?！？；]")


def _slot_chars(body):
    return len(_SLOT_FILLER.sub("", body))


def DATACOUNT(text):
    """Character count ignoring whitespace and markdown noise.

    The Chinese official examples are 300+ characters; a word count would be
    meaningless for CJK, so "too short" is judged by characters.
    """
    return len(re.sub(r"\s+|[*#`>\-]{1,}", "", text))


def word_count(text):
    return len(CJK.findall(text)) + len(re.findall(r"[A-Za-z0-9]+", text))


def detect_language(text):
    """Report the language the prompt BODY is written in (additive, no gating).

    Counts CJK chars vs latin words; body language is advisory only — the guide
    sets no language requirement, and B4 measured language-neutral results.
    """
    cjk = len(CJK.findall(text))
    latin = len(re.findall(r"[A-Za-z]{2,}", text))
    if cjk == 0 and latin == 0:
        return "empty"
    if latin >= cjk * 4:
        return "en"
    if cjk >= latin * 2:
        return "zh"
    return "mixed"


def has_six(text):
    return sum(1 for _, r in SIX_RE if r.search(text))


def has_agnes(text):
    return sum(1 for _, r in AGNES_RE if r.search(text))


def resolve_format(text, fmt):
    """Guide supreme: a three-part prompt is agnes even if --format six was passed."""
    s, a = has_six(text), has_agnes(text)
    if fmt == "auto":
        return "agnes" if a >= 2 else ("six" if s >= 4 else "agnes")
    if fmt == "six":
        return "six" if s >= 4 else ("agnes" if a >= 2 else "six")
    if fmt == "agnes":
        return "agnes" if a >= 2 else ("six" if s >= 4 else "agnes")
    return fmt  # h3 legacy


def lint(text, seconds, fmt, mode, model, delivery="api"):
    fmt = resolve_format(text, fmt)
    hard, warn = RuleList(), RuleList()
    covered, missing = [], []
    sections_found = 0
    events = len(EVENT.findall(text))
    criteria = len(CRITERIA.findall(text))
    has_ph = bool(PLACEHOLDER.search(text))
    sections = split_sections(text)

    # ---- structure ----------------------------------------------------------
    if fmt == "agnes":
        for key, rx in AGNES_RE:
            if rx.search(text):
                covered.append(key); sections_found += 1
            else:
                missing.append(key)
        # [G] §一: 核心创意 + 画面过程必须；参考素材说明有素材时必须。
        if "core" in missing:
            hard.append("R001", "[G] 缺【核心创意】；指南三段公式必须含核心创意（主体/地点/事件/风格/运镜＋时长画幅）")
        if "process" in missing:
            hard.append("R002", "[G] 缺【画面过程描述】；指南要求按时间轴分段写正向＋反向")
        if has_ph and "material" in missing:
            hard.append("R003", "[G] 有素材但缺【参考素材说明】；指南：有素材时必须写明每个素材用途")
        for key, probe in OFFICIAL_SIX_PROBES:
            (covered if re.search(probe, text, re.IGNORECASE) else missing).append(key)
    elif fmt == "six":
        positions = []
        for key, rx in SIX_RE:
            m = rx.search(text)
            if m:
                covered.append(key); sections_found += 1; positions.append((m.start(), key))
            else:
                missing.append(key)
        if missing:
            hard.append("R004", "[wiki] 六段标题缺失：" + ", ".join(missing) + "（可选自检容器；默认请用指南三段公式）")
        ordered = [k for _, k in sorted(positions)]
        expect = [k for k, _ in SIX if k in ordered]
        if ordered != expect:
            hard.append("R005", "[wiki] 六段顺序错乱，须按 1→6")
        if events > criteria:
            warn.append("R006", "[G] 有 %d 事件但 %d 处可见判据；每事件宜配正向判据" % (events, criteria))
    else:  # h3 legacy
        for f in ["integrated_multimodal_description", "overall_soundscape", "non_diegetic_music"]:
            (covered if f in text else missing).append(f)
            sections_found += f in text
        if missing:
            hard.append("R007", "[D] H3 三字段缺失（跨模型借用，仅兼容）：" + ", ".join(missing))

    # ---- [G] guide content gates: hard for agnes(T/F); advisory for six(S) ----
    # 公平性：官方六段式(S)不强制反向块/台词原文/一镜到底/歌词，这些是 T/F 特征，
    # 对 six 仅作建议，避免把 T 的规则强加给 S 污染对比。素材用途 S 官方也要求，保持硬。
    gsink = hard if fmt == "agnes" else warn
    gtag = "" if fmt == "agnes" else "（六段式非强制，指南补充建议）"

    # principle 4: reverse clause（正向排他同样算，见 POSITIVE_EXCLUSIVE）
    if not REVERSE.search(text) and not POSITIVE_EXCLUSIVE.search(text):
        gsink.append("R008", "[G] 全文没有任何排除约束（既无反向句，也无正向排他）；指南原则4：不想要的元素"
                    "（BGM/切镜/多余手指等）必须明确排除——写成「街上空无一人，她是画面里唯一的人」"
                    "这种正向排他同样算" + gtag)

    # principle 2: dialogue must quote original
    # 用 strip_negated 而不是老的单句否定前缀：中文排除项是枚举式的（「不要人声、对白、
    # 歌词、犬吠和旁白」只在句首否定一次），逐片段判会把「旁白」当成台词线索，误杀官方示例。
    dialogue_text = strip_negated(text)
    if DIALOGUE_VERB.search(dialogue_text) and not QUOTED.search(text):
        gsink.append("R009", "[G] 有说话/台词但无引号原文；指南原则2：台词必须写具体内容并与镜头时长对齐" + gtag)

    # principle 3: every material needs a stated usage (hard for ALL formats).
    # 按素材身份(类型+编号)分组，任一处声明用途即通过：核心创意/画面过程行内重提占位符时，
    # 用途已在【参考素材说明】声明，不应因当前行向后窗口无用途词而误判「未标注用途」。
    if has_ph:
        declared, token_of = {}, {}
        for m in PLACEHOLDER.finditer(text):
            key = ((m.group(1) or m.group(3) or "").lower(), m.group(2) or m.group(4) or "")
            token_of.setdefault(key, m.group(0))
            if declared.get(key):
                continue
            window = text[max(0, m.start() - 60): m.end() + 160]
            # BUGFIX (v0.39.1): USAGE contains 参考, and the section header itself is
            # 「参考素材说明」 — so every placeholder inside that section matched the
            # header and no-usage prompts passed silently. Strip section headers from
            # the window before probing.
            window = ANY_HEADER.sub("", window)
            declared[key] = bool(USAGE.search(window))
        undeclared = [k for k, v in declared.items() if not v]
        if undeclared:
            hard.append("R010", "[G] 素材 %s 未标注用途；指南原则3：每个上传素材都要写清角色和锁定特征" % token_of[undeclared[0]])

    # principle 6: one-take vs multi-shot. 只在视觉正向文本上判分镜标记：剥离反向句、
    # ▍声音/六段式「声音与节奏」音频行与否定短语——否则音频「切入城市」、反向「不要切到/不要镜头N」被误判为分镜。
    visual = re.sub(r"反向[:：][^\n]*", "", text)
    visual = re.sub(r"▍声音[:：][^\n]*", "", visual)
    visual = re.sub(r"声音与节奏[:：][^\n]*", "", visual)
    visual = re.sub(r"(?:不要|不得|不能|禁止|避免|不出现|不添加|不生成|不额外|不保留|不继承)[^，。；\n]*", "", visual)
    # 英文否定子句同样要剥离：「Do not cut to another angle」不能算分镜。
    # 以逗号/句号/分号/换行/▍ 或中文字符为界，避免吞掉后文的合法切镜描述。
    visual = re.sub(r"(?i)\b(?:do\s+not|don't|never|without|no|avoid|must\s+not|should\s+not)\b[^,.;\n▍一-鿿]*", "", visual)
    if ONESHOT.search(text) and SHOTMARK.search(visual):
        gsink.append("R011", "[G] 一镜到底与分镜混用；指南原则6/§3.3：择一，一镜到底不出现「镜头N」结构" + gtag)

    # principle 10: audio replication attaches lyrics
    # 「不用于人物对口型」是否定，不是复刻要求；example_9 就这句话曾被误判为硬失败。
    if AUDIO_REPL.search(strip_negated(text)) and not LYRICS.search(text):
        gsink.append("R012", "[G] 音频复刻/对口型但未附歌词原文；指南原则10：对人声/歌词保持要求高时补充完整歌词" + gtag)
    # 指南 §2.1「音频复刻 / 部分复刻」三件套：缺保留清单或不做"不重演"约束时，
    # 模型倾向重新演绎（会换人声/改节奏）。官方 2 个相关示例都写了，故给警告。
    if AUDIO_REPL.search(strip_negated(text)):
        if not KEEP_LIST.search(text):
            warn.append("R013", "[G/§2.1] 音频复刻但没写「保留清单」；官方写法是"
                        "「保留原音频中的人声、音色、歌词、旋律、伴奏、节奏和时间点」，"
                        "不写模型会只抓大致风格")
        if not NO_RERENDER.search(text):
            warn.append("R014", "[G/§2.1] 音频复刻但没约束「不重新演唱 / 不改变速度 / 不增删内容」；"
                        "模型默认会重新演绎，这是它被训练出来的行为")

    # ---- [G] principle 7: on-screen text verbatim (warning) -----------------
    # 先剥离否定短语：「Do not add any on-screen text」是排除，不该要求写原文。
    text_affirm_probe = strip_negated(text)
    if (TEXT_AFFIRM.search(text_affirm_probe) or TEXT_AFFIRM_EN.search(text_affirm_probe)) and not QUOTED.search(text):
        warn.append("R015", "[G] 提到画面文字/标题但未写原文；指南原则7：文字/Logo/标题必须写出原文")

    # ---- [G] §2.3 content-slot nudges (WARNING only) ------------------------
    # Everything below verifies that a section actually SAYS something, which the
    # presence-only check never did. Calibrated against the official complete
    # examples (7 usable): each probe passes >= 5/7 of them. Where the official
    # set itself is split — per-segment 反向 is 2/9, per-segment 景別 is 4/8 — the
    # check stays a hint and says so in the message, rather than pretending the
    # guide mandates it.
    proc_scope = sections.get("process") or ""
    if fmt == "agnes" and proc_scope.strip():
        seg_texts, _proc_tail = split_process_segments(proc_scope)

        if len(seg_texts) == 0:
            # 指南 §2.3 原文是「按时间轴**或故事线**分段写」：没有时间码、但按先后顺序
            # 分成 ≥2 拍（首先/随后/然后/最后…）同样合规，不硬拦——规则不能比指南严。
            if len(STORY_BEATS.findall(proc_scope)) < 2:
                hard.append("R016", "[G] 画面过程既没有时间轴分段，也没有按故事线分拍（≥2 个先后节拍）；"
                            "指南 §2.3「按时间轴或故事线分段写」（官方 9/9 示例都有分段）")
        elif len(seg_texts) == 1 and seconds and seconds >= 8:
            warn.append("R017", "[G] 画面过程只有 1 个时间段，但时长 %g 秒；指南 §2.3 建议按时间轴分段，"
                        "长镜头单段容易丢动作细节（官方长示例多为 2–4 段）" % seconds)

        if seg_texts:
            # Whole-prompt scope, not per-segment: the official set splits on the
            # per-segment reading (2/8 examples write 景别 in NO segment; example_5
            # and _6 name it in only 1 of 3-4 segments), so per-segment would fail
            # the reference. At whole-prompt scope it is 8/9 — usable as a nudge.
            if not SHOT_SIZE.search(text):
                warn.append("R018", "[G] 全文没有任何景别词；指南 §2.3 正向首项＝「画面景别 + 内容」"
                            "（官方 9 个示例中 8 个在全文层面写了景别）")
            if not CAMERA_MOVE.search(text):
                warn.append("R019", "[G] 全文没有任何运镜/机位描述；指南 §2.3 正向第二项＝「运镜方式」"
                            "（官方 9 个示例中 8 个写了运镜）")
            if not SFX_PROBE.search(text):
                hard.append("R020", "[G] 全文没有任何音效/环境声描述；指南 §2.3 正向第五项＝「音效」"
                            "（官方 9 个示例全文层面 9/9 都写了）")
            # 动作只看画面过程段：核心创意本身就有"走进/回头"这类动词，
            # 拿全文判会让画面过程写成静止描述也照过。段内判在官方 8 例上全过。
            if not ACTION.search(proc_scope):
                warn.append("R021", "[G/§2.3] 画面过程里没有任何动作动词；指南正向第三项＝「动作描述」"
                            "（具体、可视化）——「他很难过」不行，「他低头、肩部轻颤」行"
                            "（官方 8 个完整示例的段内全部有动作）")

            # 台词密度：官方只有 2 个数据点（2.25、3.0 字/秒），阈值放到 6 才安全。
            # 逐段算，超过就说明这段塞不下。
            for seg in seg_texts:
                m0 = re.match(r"\s*(\d+(?:\.\d+)?)\s*(?:[–—\-~至到]|to)\s*(\d+(?:\.\d+)?)", seg)
                if not m0:
                    continue
                span = float(m0.group(2)) - float(m0.group(1))
                lines = sum(len(x) for x in QUOTED_TEXT.findall(seg))
                if span > 0 and lines > 0:
                    rate = lines / span
                    if rate > 6:
                        warn.append("R022", "[G/§2.3] 有一段 %g 秒塞了 %d 字台词（%.1f 字/秒）；"
                                    "官方示例是 2.25–3.0 字/秒，口型问题多来自这里——"
                                    "拆成两个 shot 或砍台词" % (span, lines, rate))
                        break

            # 切镜必须写景别：官方真实切镜句 2/2 都写了。先剥否定句，
            # 否则「结尾不要切换场景」会被当成切镜。
            cut_probe = strip_negated(proc_scope)
            for sent in re.split(r"[。；\n]", cut_probe):
                if CUT_TO.search(sent) and not SHOT_SIZE.search(sent):
                    warn.append("R023", "[G/§2.3] 切镜句没写景别：「%s」；官方写法是"
                                "「切到[景别]，[主体][动作]」（官方 example_7 的切镜 2/2 都带景别）"
                                % sent.strip()[:30])
                    break

            # §3.1 切镜一致性三条：景别（上面已判）＋主体＋连贯性
            cut_probe2 = strip_negated(proc_scope)
            for sent in re.split(r"[。；\n]", cut_probe2):
                if not CUT_SENT.search(sent):
                    continue
                if not SUBJECT_WORD.search(sent):
                    warn.append("R024", "[G/§3.1] 切镜句没点明主体是哪个角色：「%s」；"
                                "指南要求写清「主体是之前的哪个角色」，否则跨镜头一致性会掉"
                                % sent.strip()[:30])
                    break
            # 连贯性：官方 6/8 写了光线/色调/构图的前后连贯表述。
            if not CONTINUITY.search(text):
                warn.append("R025", "[G/§3.1] 全文没有光线/色调/构图的前后连贯表述；"
                            "指南 §3.1 第三条要求保持前后连贯（官方 8 个完整示例中 6 个写了，"
                            "通常放在 ▍连续性约束 块里）")

            # §3.2 台词跨 shot：一段的台词以省略号/破折号悬空收尾，下一段却没有衔接标记。
            # 判据只在"台词被切开"时成立——官方 2 段台词都不以省略号结尾，故 0 误命中。
            for i, seg in enumerate(seg_texts[:-1]):
                if TRUNCATED_LINE.search(seg) and not BRIDGE.search(seg_texts[i + 1]):
                    warn.append("R026", "[G/§3.2] 第 %d 段台词以省略号/破折号断开，但下一段没写"
                                "「（接上个 shot 继续说）」；指南 §3.2 要求显式标注，"
                                "否则模型会把后半句当成新的一句" % (i + 1))
                    break

            # 画外音：官方 9 个示例都没有画外音，所以只在"说话人身份不明"时提示。
            if VAGUE_SPEAKER.search(text) and not VO_MARK.search(text):
                warn.append("R027", "[G/§2.3] 出现了没说清来源的说话声（「一个声音说…」）；"
                            "指南「画内/画外说话人」要求写明是画内角色还是「画外音」，"
                            "否则模型可能给一个张嘴的陌生人")
            # 原则9 第三行「切镜导致画内外转化」：前段有画外音、后段切到人物，
            # 却没说明画内的人是不是刚才那个画外说话人。官方复杂示例明确写了
            # 「他是画外音的主人」——这一句是必须的。
            if VO_MARK.search(proc_scope) and CUT_TO.search(proc_scope):
                owner = re.compile(
                    r"画外音的主人|就是刚才那个(?:说话)?人|同一人|画外说话人(?:出现|入画)|"
                    r"reveals?\s+the\s+speaker|the\s+voice\s+(?:belongs|owner)",
                    re.IGNORECASE)
                if not owner.search(proc_scope):
                    warn.append("R028", "[G/原则9] 前段有画外音、后段切到了人物，但没说明画内的人"
                                "是不是刚才那个画外说话人；官方复杂示例写的是"
                                "「他是画外音的主人」——不写模型会当成两个不同的人")

            # NOTE: a "每段都必须写反向" check was written here and then removed.
            # It could never fire (the last segment swallowed the tail line), and
            # once made alive it warned on 3 of the 5 official full cases (二/四/五
            # put every reverse in ▍ blocks). 2/9 official examples write 反向 per
            # segment — a rule that fails the reference is the rule that is wrong.

    # ---- [G] §2.2 核心创意必须是单段 --------------------------------------
    # The guide says "用一句话锁定全片信息"; taken literally that would mean one
    # full stop, but all 8 official examples use 3–5 sentences. What they DO share
    # is being a single paragraph (8/8). So the checkable part is "don't break it
    # into lines or bullets", not "use one sentence".
    if fmt == "agnes" and has_section(text, "core"):
        core_raw = re.sub(r"\*+", "", sections.get("core") or "")
        core_lines = [ln.strip() for ln in core_raw.split("\n") if ln.strip()]
        has_bullet = any(re.match(r"^(?:[-*•·]|\d+[.、)]|[（(]\d+[）)])\s", ln) for ln in core_lines)
        if len(core_lines) >= 2 or has_bullet:
            warn.append("R029", "[G/§2.2] 核心创意写成了 %d 行%s；指南要求「用一句话锁定全片信息」，"
                        "官方 8 个示例全是单段自然语言（3–5 句、不分行不分点）"
                        % (len(core_lines), "（含分点符号）" if has_bullet else ""))

    # ---- [G] core-idea five slots (WARNING only) ----------------------------
    # 核心创意 used to be checked for existence only: "12秒，16:9横版。一个很美的
    # 画面。" passed clean. The guide says it must lock 主体/地点/事件/风格/运镜, so
    # probe those — but as hints, because the official examples themselves miss a
    # slot in 1/7 cases (example_3 has neither 主体 nor 地点 in its core line).
    core_txt = sections.get("core") or ""
    if fmt == "agnes" and core_txt.strip():
        missing_slots = []
        if not CORE_PERSON.search(core_txt):
            missing_slots.append("主体")
        if not CORE_PLACE.search(core_txt):
            missing_slots.append("地点")
        if not ACTION.search(core_txt):
            missing_slots.append("事件")
        if not STYLE_IN_CORE.search(core_txt):
            missing_slots.append("风格")
        if not CAMERA_MOVE.search(core_txt):
            missing_slots.append("运镜")
        if missing_slots:
            warn.append("R030", "[G] 核心创意缺要素：%s；指南要求「一句话锁定全片信息（主体/地点/事件/风格/运镜）」"
                        "（官方 8 个完整示例中 7 个写全，1 个只缺地点，故此项只提示不拦）"
                        % "、".join(missing_slots))

    # ---- [G] pitfall: music contradiction (warning) -------------------------
    if WANT_MUSIC.search(text) and NO_BGM.search(text):
        warn.append("R031", "[G] 既想用音乐又说不要BGM，矛盾；指南踩坑：删一个或分场景写（前段BGM后段环境音）")

    # ---- [G] core idea duration + aspect (warning) --------------------------
    # BUGFIX: these two used to probe the WHOLE text. 画面过程 necessarily carries
    # a timecode ("0–4秒"), so DURATION always matched and ASPECT matched whenever
    # any ratio appeared anywhere — both warnings were effectively dead, while the
    # message claimed the 核心创意 was missing them. Scope them to the 核心创意
    # section (falling back to whole text when the section is absent, so a
    # section-less six-part prompt is still judged fairly).
    core_scope = sections.get("core") or text
    if fmt == "agnes" and has_section(text, "core") and not core_scope.strip():
        warn.append("R032", "[G] 【核心创意】是空的；指南要求它一句话锁定全片信息"
                    "（主体/地点/事件/风格/运镜）")
    # v0.40.0：官方 8/8 完整示例都把「X秒，Y:Z 横/竖版」写进核心创意 → 指南三段格式下升硬闸。
    # 只在核心创意确有正文时升；六段式没有核心创意段、片段示例也没有，仍按全文提示，
    # 不把 T 的规则强加给 S（与 gsink 同一原则）。
    core_has_text = fmt == "agnes" and bool((sections.get("core") or "").strip())
    _dur_sink = hard if core_has_text else warn
    if not DURATION_IN_TEXT.search(core_scope):
        _dur_sink.append("R033", "[G] 核心创意未写时长；指南 8/8 完整示例都把「X秒」写进核心创意")
    if not ASPECT_IN_TEXT.search(core_scope):
        _dur_sink.append("R034", "[G] 核心创意未写画幅；指南 8/8 完整示例都把「X:X 横/竖版」写进核心创意")

    # ---- [A] transport: no API parameter line in body -----------------------
    pm = PARAM_LINE.search(text)
    if pm:
        hard.append("R035", "[A] 正文混入 API 参数行『%s』；参数走请求体（wiki，不存在重写层）" % pm.group(0).strip())

    # ---- [A] transport: mode mutual exclusion -------------------------------
    if mode == "text" and has_ph:
        hard.append("R036", "[A] text 模式不得带素材占位符（wiki 模式互斥）")
    if mode == "reference" and not has_ph:
        hard.append("R037", "[A] reference 模式须用 @图片N/<Picture N> 占位符并写用途")
    if mode == "keyframe" and not KEYFRAME.search(text):
        hard.append("R038", "[G] keyframe 须写明首/尾帧（指南4.2：单图说清首帧或尾帧）")

    # ---- [A] transport: Flash only 720P -------------------------------------
    if model == "flash" and NON720.search(text):
        hard.append("R039", "[A] Flash 仅 720P；正文出现 1080P/2K/1K/4K（wiki，写错 400）")

    # ---- [A] transport: API delivery must use <Picture N>, not @图片N ---------
    # 指南正文（最高指示）通篇是网页端 @图片N 写法；走 API 时必须改写成 <Picture N>，
    # 否则素材不会绑定——参考图等于没传，而机检其余项全绿。默认 delivery=api。
    if delivery == "api":
        wm = WEB_PLACEHOLDER.search(text)
        if wm:
            hard.append("R055", "[A] API 交付不得用网页端占位符『%s』：POST /v1/videos 只认 "
                        "<Picture N>/<Audio N>/<Video N>，@图片N 不会绑定素材（参考图等于没传）；"
                        "按指南案例写完记得改成 <Picture N>，或用 --delivery web 判网页端稿"
                        % wm.group(0))

    # ---- [G/§2.1] 关键特征强调：锁定得太虚 --------------------------------
    if VAGUE_LOCK.search(text):
        warn.append("R040", "[G/§2.1] 「锁定…」后面没有可验收的具体特征（如「锁定她的样子」）；"
                    "官方示例的锁定清单是 29–54 字的具体项（面部特征/发型/服装/材质），"
                    "不写这些模型只会给一个泛化的相似脸")

    # ---- [G/§2.1] 多素材挤一句的提醒 -------------------------------------
    # 官方「写法示例」把 4 个素材写成一条长句，但那是排版紧凑的示范。实际写作时
    # 一句话里超过 4 个占位符，用途容易串味（模型会把后一个素材的特征套到前一个上）。
    # 官方 9 个示例里没有一条超过 4 个占位符/句，所以 4 是保守阈值。
    if has_ph:
        for line in text.split("\n"):
            n_ph = len(PLACEHOLDER.findall(line))
            if n_ph >= 5:
                warn.append("R041", "[G/§2.1] 同一行有 %d 个素材占位符；建议一个素材一行、"
                            "各写各的用途，否则模型会把特征串味（官方示例没有超过 4 个/行的）"
                            % n_ph)
                break

    # ---- [G/§4] 模式专属写法（v0.39.0）--------------------------------------
    # 校准分母：keyframe 模式官方 2 个示例（example_3/8）都不写切镜；
    # text 模式官方只有 1 个示例（example_4），用了大全景→中景→特写 3 层。
    # 两者分母都很小，所以只做警告。
    if mode == "keyframe" and has_ph:
        kf_cut = strip_negated(text)
        if CUT_TO.search(kf_cut):
            warn.append("R042", "[G/§4.2] keyframe 模式里写了切镜；指南 §4.2 明说双图「Agnes 不会"
                        "自动加切镜，只补两帧之间的动作、光影、声音」——切镜描述在这里不会生效，"
                        "删掉或改用 reference 模式")
        # 双图要说明是首帧＋尾帧，且不写"自动切镜"
        n_frames = len(re.findall(r"首帧|尾帧|first\s+frame|last\s+frame", text, re.IGNORECASE))
        # BUGFIX (v0.39.5): 「both」原来只认中文，英文写全 first frame ＋ last frame 的
        # 双图稿反被提示「只写了首帧或只写了尾帧」——而英文正文是本技能的默认语言。
        both = (bool(re.search(r"首帧|first\s+frame", text, re.IGNORECASE))
                and bool(re.search(r"尾帧|last\s+frame", text, re.IGNORECASE)))
        if n_frames >= 1 and not both and len(PLACEHOLDER.findall(text)) >= 2:
            warn.append("R043", "[G/§4.2] 传了多张图但只写了首帧或只写了尾帧；指南 §4.2 要求"
                        "单图说清「首帧」还是「尾帧」，双图要分别标明首帧与尾帧")

    if mode == "text":
        # BUGFIX (v0.39.4): 官方案例一（第一视角做咖啡）被这条判过 —— 但 POV 是
        # "摄影机=角色的眼睛"，结构上不可能做大全景→中景→特写分层。指南 §4.3 的
        # 措辞是「多用」，不是「必须」。所以 POV 豁免，且计数先剥反向句
        # （案例一唯一的「全景」来自「不要生成真实城市全景」）。
        is_pov = bool(re.search(r"第一视角|主观镜头|POV|first[- ]person", text, re.IGNORECASE))
        tiers = [r for r in SHOT_TIERS if r.search(strip_negated(text))]
        if not is_pov and len(tiers) < 2:
            warn.append("R044", "[G/§4.3] 纯文字模式没用景别分层；指南 §4.3 要求"
                        "「大全景交代空间 + 中景承载动作 + 特写强调细节」——文字没有素材兜底，"
                        "不给景别模型就只能猜景别（官方 text 示例用了 3 层）")

    # ---- [G/§5] 踩坑⑤：要求面部一致但一个素材都没传 ------------------------
    # 指南 §5：「想要主角脸一致但没传图 → 一定要上传人物参考图，并标注人物参考锁定面部特征」。
    # 只在"明确要求面部/形象一致"且全文无任何占位符时提示——纯文字模式本来就无法锁脸，
    # 这是提醒而不是错误。
    # BUGFIX (v0.39.2): 换脸 was in this probe, so a normal reverse clause
    # 「反向：不要换脸」or 六段式「禁换脸」triggered it. Those are prohibitions,
    # not requests for cross-shot identity. Probe affirmative claims only, and
    # strip negated fragments first.
    FACE_LOCK = re.compile(
        r"面部一致|脸一致|同一张脸|形象一致|长相一致|"
        r"保持.{0,6}(?:面部|脸部|五官).{0,4}(?:一致|不变)|"
        r"consistent\s+face|same\s+face|face\s+consistency",
        re.IGNORECASE)
    if FACE_LOCK.search(strip_negated(text)) and not has_ph:
        warn.append("R045", "[G/§5] 要求了面部/形象一致，但全文没有任何素材占位符；"
                    "指南踩坑⑤：一定要上传人物参考图并标注「人物参考」锁定面部特征，"
                    "纯文字模式无法锁脸")

    # ---- [G/§5] 踩坑⑥：无素材时提示词过短 --------------------------------
    # 指南 §5 给了无素材时的最低内容清单：主体外观+场景细节+动作+风格+运镜。
    # 阈值按官方 8 个完整示例校准：最短的是 example_2 的 60 字（核心创意）／
    # 全文约 300 字；取 120 字作为"明显偏短"的下限，官方示例无一触发。
    if not has_ph and DATACOUNT(text) < 120:
        warn.append("R046", "[G/§5] 无素材且全文仅 %d 字，明显偏短；指南踩坑⑥：无素材时至少要写出"
                    "「主体外观 + 场景细节 + 动作 + 风格 + 运镜」五项" % DATACOUNT(text))

    # ---- [A] asset-tag / capability (v0.35.0) ------------------------------
    # Flash rejects videos[] outright, so a <Video N> placeholder means the user is
    # writing for the main model while submitting to Flash: certain 400.
    if model == "flash" and VIDEO_PH.search(text):
        hard.append("R047", "[A] Flash 不支持视频素材（400 videos is not supported）；"
                    "提示词里出现 %s。动作参考/运镜参考/视频编辑 三个标签必须换主模型 "
                    "agnes-video-2.5，或改用图片/音频替代（见 references/asset-tags.md）"
                    % VIDEO_PH.search(text).group(0))

    # NOTE: a "usage tag must be one of the 13" check was written and then deleted.
    # The official examples write "@图片2作为贵宾犬形象参考" and "@图片1中人物一的形象参考" —
    # free description, not enum members. The guide calls the table 用途分类 (examples),
    # never a whitelist. Enforcing it failed example_6/7/9, so the rule was wrong.

    # 关键帧：提到首帧/尾帧时，不能同时把同一张图当普通参考用（keyframe 与
    # images/audios/videos 互斥）。这里只在"既有首尾帧字样、又有非首尾帧用途的
    # 占位符"时提醒，因为单图 keyframe 完全合法。
    if mode == "keyframe" and KEYFRAME_WORD.search(text) and has_ph:
        kf_ok = re.compile(r"(?:作为|用作)?\s*(?:首帧|尾帧)|(?:first|last)\s+frame", re.IGNORECASE)
        # BUGFIX (v0.39.5): 原来对每个占位符取「前 30 字＋后 60 字」的固定窗口，三处失真：
        # ① 相邻素材的「首帧」会漏进后一个占位符的前窗 → 该报的不报（实测：@图片1 作为
        #    首帧…。@图片2 作为场景参考 被放过）；
        # ② 核心创意里重提的同一占位符（模板写法「[主体](<Picture 1>)」）被当成另一张
        #    没声明用途的图 → 误报；
        # ③ 窗口越过句读，把上一句／后文正文的声明算到这个占位符头上。
        # 现在：窗口只取本句（遇 。；，、换行 截断）、不越过相邻占位符（两者之间只有
        # 连接词时视为合并声明，如「A 与 B 分别为首帧与尾帧」），并按素材身份（类型＋
        # 编号）归并——任一处声明过用途即通过，与原则 3 的判法一致。
        frame_ok, token_of = {}, {}
        phs = list(PLACEHOLDER.finditer(text))
        for i, m in enumerate(phs):
            key = ((m.group(1) or m.group(3) or "").lower(), m.group(2) or m.group(4) or "")
            token_of.setdefault(key, m.group(0))
            prev_end = phs[i - 1].end() if i else 0
            nxt_start = phs[i + 1].start() if i + 1 < len(phs) else len(text)
            back = re.split(r"[。；;，、\n]", text[max(prev_end, m.start() - 30):m.start()])[-1]
            if i and not re.search(r"[。；;，、\n]", text[prev_end:m.start()]):
                back = ""  # 与上一个占位符之间没有句读：那段文字是它的用途，不是本素材的
            own = text[m.end():nxt_start]
            if re.fullmatch(r"[\s与和、及以及跟到至~\-–—]*", own):
                fwd_end = min(len(text), phs[i + 1].end() + 60)  # 合并声明：带上下一个占位符
            else:
                fwd_end = min(nxt_start, m.end() + 60)
            fwd = re.split(r"[。；;\n]", text[m.end():fwd_end])[0]
            window = back + m.group(0) + fwd
            frame_ok[key] = frame_ok.get(key, False) or bool(kf_ok.search(window))
        stray = sorted({token_of[k] for k, ok in frame_ok.items() if not ok})
        if stray:
            warn.append("R048", "[A] 提到首帧/尾帧，但 %s 的用途不像首尾帧；keyframe 模式的 "
                        "first_frame/last_frame 与 images/audios/videos 互斥，"
                        "同一素材不能既当关键帧又当普通参考" % "、".join(stray[:3]))

    # ---- [B] supplements (warnings only; guide outranks) --------------------
    if TURN.search(text) and not EMOTION.search(text):
        warn.append("R049", "[B] 情绪转折无明确情绪词；B2 补充：加「转为震惊」类情绪词（指南未覆盖处适用）")
    if SLOWMO.search(strip_negated(text)):
        durs = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*秒", text)]
        if durs and max(durs) > 3.5:
            warn.append("R050", "[B] 慢动作镜 >3.5s；B-2 实测 0/12，建议 ≤3.5s（指南允许慢动作，此为实测补充警告）")
    wc = word_count(text)
    if seconds > 0 and wc / seconds > 200:
        warn.append("R051", "[B] 词密度约 %d 词/秒 >200；B-3 软指南，挪词而非加秒，不删可见判据（B-5）" % round(wc / seconds))
    # ---- [长度] v0.40.1：正文过长只提示 -------------------------------------
    # 官方 8 个完整示例实测 929–1422 非空白字符；主流视频模型的官方口径更短——
    # 即梦 3.0 Pro 接口文档「建议 400 字以内，不超过 800 字，过长有概率出现效果异常
    # 或不生效」、Amazon Nova Reel「通常不得超过 512 字符」、通义万相 ≤800 字符；
    # T2V 质量评测（arXiv 2309.08009）也测得「几乎总是提示词越短、视频质量越好」。
    # 本机 B1「1500–3000 字」是单题材小样本、未复验，不作默认口径。
    n_chars = len(re.sub(r"\s", "", text))
    if n_chars > PROMPT_TOO_LONG:
        warn.append("R056", "[长度] 正文约 %d 字（不含空白），超过官方 8 个完整示例的 929–1422 字区间；"
                    "主流视频模型官方口径更短（即梦 ≤800 字、Nova Reel ≤512 字符），过长可能稀释主体。"
                    "确认是有意为之，否则压到 %d 字内" % (n_chars, PROMPT_TOO_LONG))
    # ---- [G] principle 1 / 核心原则：看得见的画面 > 需要意会的句子 (WARNING) --
    # 这一条替代了原来那条重复的空词检查。指南把"具体>抽象"同时写成速查表原则1
    # 和第一节的核心原则，但从未给出判定标准，所以只提示、不拦。
    # 一个可测锚点就够，因为"能不能拍出来"是二值问题，不看形容词占多少比例。
    if EMPTY_WORDS.search(strip_negated(text)) and not MEASURABLE.search(text):
        warn.append("R052", "[G] 只有空泛美学词（电影感/高级感/8K…），全文没有一个可测锚点；"
                    "指南核心原则「具体>抽象」：补焦距/色温/光比/材质/占画面比例任一即可")

    # ---- 棱镜版专属（只在含【全局设定】时触发；官方三段提示词天然不受影响）--------
    # 级别＝warn：棱镜版相对官方三段未检出优势（T≈F，p=0.62，n=36），不该比官方版更严。
    # R053 静态三维按块判、R054 动态三维按段判；两者都是 SKILL.md「六维覆盖」承诺的消费者。
    if has_section(text, "global"):
        gscope = sections.get("global") or ""
        hollow = []
        for slot, lab in PRISM_STATIC_SLOTS:
            bodies = re.findall(r"^[ \t>*_`~#]*(?:" + lab + r")[ \t]*[:：][ \t]*(.*)$",
                                gscope, re.IGNORECASE | re.MULTILINE)
            if not bodies or max(_slot_chars(b) for b in bodies) < 4:
                hollow.append(slot)
        if hollow:
            warn.append("R053", "[wiki 六要素①④⑥] 棱镜版【全局设定】缺静态三维或只写了空壳：%s；"
                        "棱镜版承诺静态三维在此块写一次——主体与场景/视觉风格/一致性要求 各一行，"
                        "冒号后写具体内容（别写「略」「同上」或留空）" % "、".join(hollow))
        # 按段只把关镜头语言（景别或运镜——wiki 第 3 条把景别列在镜头语言里）。官方 8 例 23 段
        # 实测：景别或运镜 21/23＝91%，可按段提示；声音只有 9/23＝39%（wiki 对声音是「需要时」），
        # 按段判声音会把官方写法判错，所以声音按段不设闸、全文至少一处由 R020 把关。
        if fmt == "agnes" and proc_scope.strip():
            gsegs, _ = split_process_segments(proc_scope)
            if len(gsegs) >= 2:
                bare = [i + 1 for i, seg in enumerate(gsegs)
                        if not (CAMERA_MOVE.search(re.sub(r"反向[:：][^\n]*", "", seg))
                                or SHOT_SIZE.search(re.sub(r"反向[:：][^\n]*", "", seg)))]
                if bare:
                    warn.append("R054", "[wiki 六要素③] 棱镜版第 %s 段正向没有任何镜头语言（景别或运镜）；"
                                "棱镜版承诺动态三维进每段正向——给该段开头补景别（远景/中景/近景/特写）"
                                "或运镜（固定机位/跟拍/推近）任一（官方示例 91%% 的段都做到）"
                                % "、".join(str(i) for i in bare[:4]))

    return {
        "format": fmt, "sections_found": sections_found, "events": events,
        "criteria_blocks": criteria, "official_six_covered": covered,
        "official_six_missing": missing, "hard_failures": hard, "warnings": warn,
        "word_count": wc, "seconds": seconds, "language": detect_language(text),
        "delivery": delivery,
        "note": "最高指示＝template-guide.md（指南全量继承）。机检只是下限，过≠成片好。B 级为单模型同题材小样本补充。",
    }


def read_input(path):
    """Read the prompt from a file, or from stdin for '-', '/dev/stdin' (POSIX) and
    'NUL'/'nul' (Windows).

    Decoding is deliberately explicit rather than inherited from the console code
    page: on a cp936 Windows console `sys.stdin.read()` would decode a UTF-8 piped
    prompt as GBK and mangle every Chinese character. We read bytes and try
    utf-8-sig (BOM-tolerant, since Notepad and VS Code "UTF-8 with BOM" both add
    one, which would otherwise break the line-start section-label match on line 1),
    then fall back to the platform encoding, then to a lossy replacement decode.
    """
    if path in ("-", "/dev/stdin", "NUL", "nul"):
        raw = sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer") else sys.stdin.read().encode("utf-8")
    else:
        with open(path, "rb") as fh:
            raw = fh.read()
    # Normalise newlines: Windows editors write CRLF, and the English section
    # labels are anchored with `$` / `[ \t]`, which a trailing '\r' defeates —
    # a CRLF-saved all-English prompt silently lost all three sections. CRLF and
    # lone-CR are folded to LF so the regex pipeline is line-ending agnostic.
    raw = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    for enc in ("utf-8-sig", sys.getfilesystemencoding() or "utf-8", "latin-1"):
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", errors="replace")


def _print_rule(line, brief):
    """人读模式：在结果下面补两行「判据 / 改法」，--brief 关掉。"""
    if brief:
        return
    m = re.match(r"\[(R\d{3})\]", line)
    if not m:
        return
    judge, fix = RULES.get(m.group(1), (None, None))
    if judge:
        print("      ↳ 判据：" + judge)
    if fix:
        print("      ↳ 改法：" + fix)


def main():
    # Windows notes. (1) --json is consumed by machines (the workbench parses
    # stdout), so force UTF-8 there regardless of the console code page; a cp936
    # default would emit GBK bytes that break JSON.parse. (2) Human mode keeps the
    # platform encoding (Chinese still renders on a cp936 console) but relaxes the
    # error handler so the ✗ glyph degrades to an escape instead of crashing.
    ap = argparse.ArgumentParser(description="Agnes prompt lint (v0.39.5, guide-supreme, bilingual)")
    ap.add_argument("file", help="prompt 文件路径；'-' / '/dev/stdin' (POSIX) / 'NUL' (Windows) 表示从标准输入读")
    ap.add_argument("--seconds", type=float, default=12)
    ap.add_argument("--format", choices=["agnes", "six", "h3", "auto"], default="agnes")
    ap.add_argument("--mode", choices=["text", "keyframe", "reference"], default=None)
    ap.add_argument("--model", choices=["flash", "main"], default="flash")
    ap.add_argument("--delivery", choices=["api", "web"], default="api",
                    help="交付通道：api（默认）下 @图片N/@音频N/@视频N 判硬失败（R055）；"
                         "web 用于判指南原文/网页端写法的稿子")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--brief", action="store_true", help="人读模式不打印判据/改法")
    ap.add_argument("--explain", action="store_true")
    ap.add_argument("--disable", default="",
                    help="逗号分隔的规则编号（如 R008,R056）：关掉这些规则，只用于 "
                         "scripts/rule_utility.py 的留一法效用评估，正常机检不要用")
    args = ap.parse_args()
    if args.disable:
        DISABLED.update(c.strip().upper() for c in args.disable.split(",") if c.strip())
    try:
        if args.json:
            sys.stdout.reconfigure(encoding="utf-8")
        else:
            sys.stdout.reconfigure(errors="backslashreplace")
    except (AttributeError, ValueError, OSError):
        pass  # Python < 3.7 or a wrapped stream: keep the platform default
    text = read_input(args.file)
    sec = args.seconds if args.seconds > 0 else 12
    r = lint(text, sec, args.format, args.mode, args.model, args.delivery)
    if args.json:
        print(json.dumps(r, ensure_ascii=False))
    else:
        print("format=%s sections=%d events=%d criteria=%d words=%d lang=%s" % (r["format"], r["sections_found"], r["events"], r["criteria_blocks"], r["word_count"], r["language"]))
        if r["hard_failures"]:
            print("阻断 %d：" % len(r["hard_failures"]))
            for h in r["hard_failures"]:
                print("  ✗ " + h)
                _print_rule(h, args.brief)
        if r["warnings"]:
            print("警告 %d：" % len(r["warnings"]))
            for w in r["warnings"]:
                print("  ! " + w)
                _print_rule(w, args.brief)
        if not r["hard_failures"] and not r["warnings"]:
            print("全过（机检只是下限）")
        if args.explain:
            print(r["note"])
    sys.exit(2 if r["hard_failures"] else (1 if r["warnings"] else 0))


if __name__ == "__main__":
    main()