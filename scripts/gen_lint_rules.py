#!/usr/bin/env python3
"""由 scripts/lint_rules.py 生成 references/lint-rules.md（自动生成，勿手改）。

用法：python3 scripts/gen_lint_rules.py [--out PATH]
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lint_rules import RULES  # noqa: E402

SKILL = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_OUT = SKILL / "references" / "lint-rules.md"

HEAD = """# 机检规则清单（%s–%s）

> 自动生成，别手改：`python3 scripts/gen_lint_rules.py` 重新生成，`python3 scripts/check_rules_doc.py` 校验。
> 机检结果每条都带 `[Rxxx]`；查这张表就知道判据和改法，**不需要读 `lint_prompt.py` 源码**。
> 判定逻辑在 `scripts/lint_prompt.py`，规则解释在 `scripts/lint_rules.py`，两边编号由 `check_rules_doc.py` 对齐。

| 编号 | 判据 | 改法 |
|---|---|---|
"""

TAIL = """
编号固定、不复用：新增检查点往后排，删掉的编号留空号。
"""


def render():
    codes = list(RULES)
    rows = ["| %s | %s | %s |" % (code, judge, fix) for code, (judge, fix) in RULES.items()]
    return (HEAD % (codes[0], codes[-1])) + "\n".join(rows) + "\n" + TAIL


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(), encoding="utf-8")
    print("wrote %s (%d rules)" % (out, len(RULES)))


if __name__ == "__main__":
    main()
