#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""留一法规则效用评估（机检层）。

WHY THIS EXISTS
---------------
规则越堆越多，但「每条规则到底有没有用」从没被量过。RACE（arXiv 2612.03366）的两个
观察是：playbook 膨胀会稀释相关指导；显式的好/坏反馈不能可靠反映真实效用。它给的
解法是把每条规则当个体，用留一法（leave-out）估效用，只保留有益的。

这里在机检层做同一件事：逐条关掉某个规则（R0xx），重跑全部夹具＋官方示例，统计
有多少条判定发生变化（hard/warn 的规则编号集合不同）。

怎么读结果
----------
- **变化数 = 0**：现有测试集里没有任何证据表明这条规则起作用。要么补一个能触发它的
  夹具，要么删掉它——「没被任何测试证明有用」和「有用」是两回事。
- **变化数 > 0**：这条规则在测试集上有咬合力；但它咬住的是不是真实缺陷，取决于夹具
  写的是不是真问题（那由 check_fixtures.py 的期望值和人工判断负责）。

本脚本只报告，不自动删规则。

用法
----
    python3 scripts/rule_utility.py            # 表格
    python3 scripts/rule_utility.py --json     # 机器可读
退出码：0 全部规则都有咬合；1 存在零咬合规则（供人工决策）。
"""

import argparse
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))

import lint_prompt as L            # noqa: E402
from lint_rules import RULES       # noqa: E402
import check_fixtures as CF        # noqa: E402
import extract_official_examples as E  # noqa: E402

CODE = re.compile(r"\[(R\d{3})\]")


def parse_extra(extra):
    """check_fixtures.EXPECT 的 extra args → lint() 的关键字。"""
    kw = {"seconds": 12.0, "fmt": "agnes", "mode": None, "model": "flash", "delivery": "api"}
    i = 0
    while i < len(extra):
        a = extra[i]
        if a == "--seconds" and i + 1 < len(extra):
            kw["seconds"] = float(extra[i + 1]); i += 2
        elif a == "--format" and i + 1 < len(extra):
            kw["fmt"] = extra[i + 1]; i += 2
        elif a == "--mode" and i + 1 < len(extra):
            kw["mode"] = extra[i + 1]; i += 2
        elif a == "--model" and i + 1 < len(extra):
            kw["model"] = extra[i + 1]; i += 2
        elif a == "--delivery" and i + 1 < len(extra):
            kw["delivery"] = extra[i + 1]; i += 2
        else:
            i += 1
    return kw


def build_cases():
    cases = []
    for name, (_h, _w, extra) in sorted(CF.EXPECT.items()):
        path = CF.FIXTURES / (name + ".txt")
        if not path.is_file():
            continue
        kw = parse_extra(extra)
        cases.append(dict(name="fixture:" + name, text=path.read_text(encoding="utf-8"), **kw))

    guide = E.GUIDE.read_text(encoding="utf-8")
    for label, text in E.extract(guide):
        uses_video = bool(re.search(r"@\s*视频\s*\d+|<\s*video\s*\d+\s*>", text, re.IGNORECASE))
        mode = E.OFFICIAL_MODE.get(label) or ("reference" if L.PLACEHOLDER.search(text) else "text")
        cases.append(dict(name="official:" + label, text=text, seconds=12.0, fmt="agnes",
                          mode=mode, model="main" if uses_video else "flash", delivery="web"))
    return cases


def signature(case):
    r = L.lint(case["text"], case["seconds"], case["fmt"], case["mode"], case["model"], case["delivery"])
    hard = tuple(sorted(CODE.findall(" ".join(r["hard_failures"]))))
    warn = tuple(sorted(CODE.findall(" ".join(r["warnings"]))))
    return hard, warn


def main():
    ap = argparse.ArgumentParser(description="留一法规则效用评估（机检层）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    cases = build_cases()
    L.DISABLED.clear()
    base = {c["name"]: signature(c) for c in cases}

    report = {}
    for rid in sorted(RULES):
        L.DISABLED.clear()
        L.DISABLED.add(rid)
        changed = []
        for c in cases:
            if signature(c) != base[c["name"]]:
                changed.append(c["name"])
        report[rid] = {"changed": len(changed), "cases": changed}
    L.DISABLED.clear()

    zero = [r for r, v in report.items() if v["changed"] == 0]
    if args.json:
        print(json.dumps({"cases": len(cases), "rules": report, "zero_bite": zero},
                         ensure_ascii=False, indent=2))
    else:
        print(f"cases: {len(cases)}（夹具 {sum(1 for c in cases if c['name'].startswith('fixture:'))}"
              f" ＋ 官方示例 {sum(1 for c in cases if c['name'].startswith('official:'))}）"
              f" | rules: {len(report)}")
        print()
        print(f"{'规则':<7}{'咬合数':<7}被它改变的用例")
        print("-" * 100)
        for rid, v in sorted(report.items(), key=lambda kv: (-kv[1]["changed"], kv[0])):
            sample = ", ".join(v["cases"][:4]) + (" …" if len(v["cases"]) > 4 else "")
            print(f"{rid:<7}{v['changed']:<7}{sample}")
        print()
        if zero:
            print(f"零咬合（{len(zero)} 条）：现有测试集里没有任何证据表明它们起作用——"
                  f"要么补夹具，要么删。")
            print("  " + ", ".join(zero))
        else:
            print("每条规则都至少改变了一条判定。")

    return 1 if zero else 0


if __name__ == "__main__":
    sys.exit(main())
