#!/usr/bin/env python3
"""Assert that section headers are BOTH detected and correctly sliced, in every
label style a real user can paste.

WHY THIS EXISTS
---------------
The format detector and the section slicer used to keep two separate alias lists,
and neither understood markdown decoration. Measured on 2026-11-26:

  * `## 核心创意`            → detected as present, sliced as EMPTY → every
                                core-scoped check silently fell back to whole-text
                                matching (no duration/aspect/five-slot warning).
  * `**【核心创意】**\\`      → the guide's OWN markdown rendering; body polluted
                                by `**` and `\\` → false「核心创意写成了 2 行」.
  * `**[Core Idea]**`,
    `## Core Idea`           → not detected at all → false HARD「缺【核心创意】」.
  * `` `【核心创意】` ``      → closing backtick left in the body → same false
                                "2 行" warning (found while finishing this guard).

A header that is "seen" but not sliced is the worst case: the prompt looks
structured, the lint prints pass, and the checks never ran.

WHAT IT DOES
------------
Builds the same clean prompt in 21 header styles × 2 label languages (42 cases),
plus the one-line appendix skeleton, a CRLF copy and the prism (棱镜版) layout.
Every case must lint to hard=0 warn=0 AND the sliced 核心创意 must start with the
body (no decoration residue). A negative control makes sure prose is NOT mistaken
for a header (an unbracketed English label must sit at line start).

Usage:
    python3 scripts/check_headers.py            # report + exit status
    python3 scripts/check_headers.py --quiet    # only print failures
"""

import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lint_prompt as L  # noqa: E402

LABELS = {
    "zh": {"material": "参考素材说明", "core": "核心创意", "process": "画面过程描述"},
    "en": {"material": "Reference Materials", "core": "Core Idea", "process": "Visual Process"},
}
BODY = {
    "material": "@图片1 作为人物参考，锁定女子的浅蓝色长卷发与冷感妆容。",
    "core": "12秒，16:9横版。女子在雨夜巷口停下回头，写实电影质感，固定机位。",
    "process": "0-6秒：中景，女子撑伞走入巷口，雨丝可见，雨声铺满画面。反向：不要切镜。\n"
               "6-12秒：近景，女子停下脚步回头看向镜头，雨声渐弱。反向：不要换脸。\n"
               "▍连续性约束：她的外貌、服装与巷口光线前后一致。",
}
CORE_FIRST = "12秒"  # the sliced core body must start with this

# (name, zh header format, en header format or None to skip). {L} = the label.
# A format that ends with a newline puts the body on the next line; otherwise the
# body continues on the same line.
STYLES = [
    ("【】 / 裸英文",       "【{L}】\n",        "{L}\n"),
    ("**【】** + 硬换行",    "**【{L}】**\\\n",  None),
    ("## 标题",             "## {L}\n",         "## {L}\n"),
    ("### **加粗**",        "### **{L}**\n",    "### **{L}**\n"),
    ("**加粗**",            "**{L}**\n",        "**{L}**\n"),
    ("[方括号]:",           "[{L}]：\n",        "[{L}]:\n"),
    ("**[方括号]**",        "**[{L}]**\n",      "**[{L}]**\n"),
    ("# 一级标题",          "# 【{L}】\n",       "# {L}\n"),
    ("> **引用加粗**",       "> **【{L}】**\n",  "> **{L}**\n"),
    ("- 列表 标签：",        "- 【{L}】：",       "- {L}："),
    ("标签：同行正文",       "【{L}】：",         "{L}: "),
    ("标签: 换行正文",       "【{L}】:\n",        "{L}:\n"),
    ("[方括号]",            "[{L}]\n",         "[{L}]\n"),
    ("`【】`",              "`【{L}】`\n",      None),
    ("__下划线__",          "__【{L}】__\n",     "__{L}__\n"),
    ("`裸标签`",            "`{L}`\n",         "`{L}`\n"),
    ("**`【】`**",          "**`【{L}】`**\n",  "**`{L}`**\n"),
    ("`【】`：同行",         "`【{L}】`：",       "`{L}`: "),
    ("【】 : 空格冒号",      "【{L}】 : ",        "{L} : "),
    ("【】** 残余星号",      "【{L}】**\n",      "{L}**\n"),
    ("### 【】",            "### 【{L}】\n",    None),
]


def build(labels, fmt):
    return "\n".join(fmt.format(L=labels[k]) + BODY[k] for k in ("material", "core", "process"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    failures, total = [], 0
    for name, zh_fmt, en_fmt in STYLES:
        for lang, fmt in (("zh", zh_fmt), ("en", en_fmt)):
            if fmt is None:
                continue
            text = build(LABELS[lang], fmt)
            total += 1
            # 本守卫只测「段名识别＋切片」，BODY 用的是指南原文的 @图片N 写法，
            # 所以固定走 web 通道——否则 R055（API 交付不得用 @图片N）会盖住段名问题。
            r = L.lint(text, 12, "agnes", None, "flash", "web")
            core = L.split_sections(text)["core"].strip()
            problems = list(r["hard_failures"]) + list(r["warnings"])
            if not core.startswith(CORE_FIRST):
                problems.append("核心创意切片不以正文开头: %r" % core[:30])
            if problems:
                failures.append((name, lang, problems[:2]))

    zh = LABELS["zh"]
    # one-line appendix skeleton: all three labels on ONE line
    sk = "【%s】%s（无素材时跳过本段）【%s】%s【%s】\n%s" % (
        zh["material"], BODY["material"], zh["core"], BODY["core"], zh["process"], BODY["process"])
    total += 1
    r = L.lint(sk, 12, "agnes", None, "flash", "web")
    if r["hard_failures"] or r["warnings"] or not L.split_sections(sk)["core"].strip().startswith(CORE_FIRST):
        failures.append(("单行骨架", "zh", (r["hard_failures"] + r["warnings"])[:2]))

    # CRLF copy of the markdown-heading style
    crlf = build(zh, "## 【{L}】\n").replace("\n", "\r\n")
    total += 1
    r = L.lint(crlf, 12, "agnes", None, "flash", "web")
    if r["hard_failures"] or r["warnings"] or not L.split_sections(crlf)["core"].strip().startswith(CORE_FIRST):
        failures.append(("## 标题 CRLF", "zh", (r["hard_failures"] + r["warnings"])[:2]))

    # prism (棱镜版): 【全局设定】 is its own block — its camera wording must NOT
    # vouch for a 核心创意 that lacks 运镜.
    prism = "【%s】12秒，16:9横版。雨夜巷口发生一个事件。\n【全局设定】\n主体与场景：女子，巷口。\n一致性要求：外貌不变。镜头稳定，固定机位。\n【%s】\n%s" % (
        zh["core"], zh["process"], BODY["process"])
    total += 1
    sec = L.split_sections(prism)
    r = L.lint(prism, 12, "agnes", None, "flash", "web")
    slot_warns = [w for w in r["warnings"] if "缺要素" in w]
    if "全局设定" in sec["core"] or "镜头稳定" in sec["core"] or not any("运镜" in w for w in slot_warns):
        failures.append(("棱镜版全局设定独立", "zh", ["全局设定并入核心创意，或核心创意检查被全局设定喂饱"]))

    # negative control: an unbracketed English label inside prose is NOT a header
    prose = "Some prose that mentions the core idea and the visual process."
    total += 1
    if L.find_headers(prose):
        failures.append(("散文里的英文标签不应成段", "en",
                         ["误判为段名: %r" % [prose[a:b] for a, b, _ in L.find_headers(prose)]]))

    if not args.quiet:
        print(f"header styles: {len(STYLES)} | cases: {total} | failed: {len(failures)}")
    for name, lang, probs in failures:
        print(f"  ✗ {name} [{lang}]: " + " | ".join(str(p)[:70] for p in probs))
    if failures:
        print("\n→ a header that is detected but not sliced makes its checks silently skip. Fix the header regex, not the fixture.")
        return 1
    if not args.quiet:
        print("OK: every header style is detected, sliced clean, and produces no false finding.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
