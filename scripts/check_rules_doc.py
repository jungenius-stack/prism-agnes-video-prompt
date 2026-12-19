#!/usr/bin/env python3
"""校验 references/lint-rules.md 与 scripts/lint_rules.py / lint_prompt.py 对齐。

三件事：
1) 文档内容 == 现生成内容（手改过就 exit 1）
2) lint_prompt.py 里每个 append("Rxxx") 都能在注册表里查到（不漏号）
3) 注册表里每条规则在源码里恰出现一次（不多号、不重号）
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lint_rules import RULES  # noqa: E402
from gen_lint_rules import render  # noqa: E402

SKILL = pathlib.Path(__file__).resolve().parent.parent
DOC = SKILL / "references" / "lint-rules.md"
LINT = SKILL / "scripts" / "lint_prompt.py"


def main():
    failures = []
    doc = DOC.read_text(encoding="utf-8") if DOC.exists() else ""
    if doc != render():
        failures.append("lint-rules.md 与 lint_rules.py 不一致（手改过？跑 gen_lint_rules.py 重生成）")

    src = LINT.read_text(encoding="utf-8")
    # 只统计 .append("Rxxx" 站点
    used = re.findall(r'\.append\("(R\d{3})"', src)
    unknown = sorted(set(used) - set(RULES))
    if unknown:
        failures.append("源码用了未注册编号：%s" % ", ".join(unknown))
    missing = sorted(set(RULES) - set(used))
    if missing:
        failures.append("注册了但源码没站点：%s（判定生死规则，必须删或补实现）" % ", ".join(missing))
    dup = sorted(c for c in set(used) if used.count(c) > 1)
    if dup:
        failures.append("同一编号挂了多个站点：%s" % ", ".join(dup))

    if failures:
        for f in failures:
            print("✗ " + f)
        sys.exit(1)
    print("OK: %d 条规则与源码一一对应，文档与代码一致。" % len(RULES))


if __name__ == "__main__":
    main()
