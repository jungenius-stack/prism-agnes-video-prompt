#!/usr/bin/env python3
"""Extract the official complete examples from the guide into a gate set.

WHY THIS EXISTS
---------------
The single most important regression for this skill is: **a rule must never be
stricter than the official reference.** The guide ships 9 full prompts as "> 📝"
quote blocks — one in §2.3 (完整画面过程示例, a fragment without section labels),
three in §4.1–4.3 (one per mode) and the five complete cases of section 七. If a
new machine check marks any of the 8 complete ones as a hard failure, the check
is wrong by definition, not the prompt.

Keeping hand-copied fixtures inevitably drifts from the guide. So instead of
transcribing, this script rebuilds the gate set straight out of
references/template-guide.md every time it runs. If the guide is updated, the gate
set updates with it, and any rule that suddenly fails an official example shows
up immediately.

Usage:
    python3 scripts/extract_official_examples.py                # -> /tmp/official_examples
    python3 scripts/extract_official_examples.py --out DIR
    python3 scripts/extract_official_examples.py --gate          # run lint on each, print table

Exit (with --gate):
    0  no official COMPLETE example is hard-failed AND the warning set of every
       example equals the recorded baseline (evals/official-gate-baseline.json);
       — judged under the mode each example was written for (OFFICIAL_MODE below),
       so the --mode gated checks are held to the official reference too;
    1  otherwise.

Why the baseline matters: "GATE PASS" used to mean only "no hard failure". A
regression that added a false WARNING to four official examples still printed
GATE PASS (measured on 2026-11-26: a line-anchored timecode regex made the guide's
bold "**0–3 秒**" lines look unsegmented). A warning that DISAPPEARS is just as
suspicious: it means a check silently stopped firing. Both directions are drift.
Run with --update-baseline only after confirming each change is intended.
"""

import argparse
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
GUIDE = SKILL / "references" / "template-guide.md"

# A quote block in the guide starts with "> 📝" and its body lines start with "> ".
BLOCK_START = re.compile(r"^> 📝", re.MULTILINE)

# The mode each official example was written for. Read off the guide's own section
# labels (§4.1 多模态融合 = reference, §4.2 图生视频 = keyframe, §4.3 纯文字 = text)
# and the §7 case headers — NOT guessed from keywords: example_8 says「视频首帧及
# 人物形象参考」 yet is a reference-mode prompt (it also uses @音频1), so a keyword
# guess would judge it under the wrong mode.
# Why this matters (2026-11-26): the gate used to run every example with no --mode,
# so the 7 mode-gated checks (keyframe 首尾帧 / text 占位符 / reference 占位符 /
# §4.2 切镜 / §4.3 景别分层 …) were never held against the official reference —
# the one thing this gate exists to do.
OFFICIAL_MODE = {
    "example_2": "reference",   # §4.1
    "example_3": "keyframe",    # §4.2
    "example_4": "text",        # §4.3
    "example_5": "text",        # §7 案例一 第一视角
    "example_6": "reference",   # §7 案例二
    "example_7": "reference",   # §7 案例三
    "example_8": "reference",   # §7 案例四
    "example_9": "reference",   # §7 案例五
}


def extract(guide_text):
    """Return [(label, prompt_text)] for every 📝 block."""
    starts = [m.start() for m in BLOCK_START.finditer(guide_text)]
    out = []
    for i, s in enumerate(starts, 1):
        end = starts[i] if i < len(starts) else len(guide_text)
        chunk = guide_text[s:end]
        lines = []
        for line in chunk.split("\n"):
            if line.startswith("> "):
                lines.append(line[2:])
            elif line.startswith(">"):
                lines.append(line[1:])
            elif line.strip() == "":
                lines.append("")
            else:
                break  # left the quote block
        text = "\n".join(lines)
        # The guide escapes line breaks with a trailing backslash inside quotes.
        text = text.replace("\\\n", "\n").replace("\\", "")
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        # Drop the 📝 marker itself; it is not part of the prompt.
        text = re.sub(r"^📝\s*", "", text)
        out.append((f"example_{i}", text))
    return out


def is_complete(text, sections):
    """A 'complete prompt' has both 核心创意 and 画面过程; fragments do not."""
    return bool(sections.get("core", "").strip()) and bool(sections.get("process", "").strip())


def main():
    ap = argparse.ArgumentParser(description="Extract official guide examples as a lint gate set")
    ap.add_argument("--out", default="/tmp/official_examples")
    ap.add_argument("--gate", action="store_true", help="also run lint on each and report")
    ap.add_argument("--seconds", default="12")
    ap.add_argument("--update-baseline", action="store_true",
                    help="rewrite evals/official-gate-baseline.json from this run")
    args = ap.parse_args()

    if not GUIDE.exists():
        print(f"guide not found: {GUIDE}", file=sys.stderr)
        return 2

    sys.path.insert(0, str(HERE))
    from lint_prompt import PLACEHOLDER, split_sections  # noqa: E402  (local module, path set above)

    examples = extract(GUIDE.read_text(encoding="utf-8"))
    outdir = pathlib.Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    complete = []
    for label, text in examples:
        (outdir / f"{label}.txt").write_text(text, encoding="utf-8")
        if is_complete(text, split_sections(text)):
            complete.append(label)

    print(f"extracted {len(examples)} blocks -> {outdir}")
    print(f"complete prompts (核心创意 + 画面过程): {len(complete)} -> {', '.join(complete)}")
    fragments = [l for l, _ in examples if l not in complete]
    if fragments:
        print(f"fragments (excluded from the gate): {', '.join(fragments)}")

    if not args.gate:
        return 0

    print()
    lint = HERE / "lint_prompt.py"
    bad = []
    noisy = []
    all_warns = {}
    print(f"{'example':<12} {'kind':<10} {'mode':<10} {'model':<7} {'hard':<6} {'warn':<6} warnings")
    print("-" * 106)
    for label, _ in examples:
        path = outdir / f"{label}.txt"
        # Model selection is per-example, not global: the guide's reference examples
        # that use @视频N are written for the main model. Judging them under Flash
        # would hard-fail on "videos is not supported" — a true fact about Flash but
        # a false flag against the official example.
        text = path.read_text(encoding="utf-8")
        uses_video = bool(re.search(r"@\s*视频\s*\d+|<\s*video\s*\d+\s*>", text, re.IGNORECASE))
        model = "main" if uses_video else "flash"
        # Mode comes from the table above. An example not listed there (new guide
        # version) falls back to a visible guess: "*" marks it so nobody mistakes
        # an inferred mode for a labelled one.
        if label in OFFICIAL_MODE:
            mode, shown = OFFICIAL_MODE[label], OFFICIAL_MODE[label]
        else:
            mode = "reference" if PLACEHOLDER.search(text) else "text"
            shown = mode + "*"
        r = subprocess.run([sys.executable, str(lint), str(path),
                            "--seconds", args.seconds, "--format", "agnes",
                            "--mode", mode, "--model", model,
                            # 官方示例通篇是网页端 @图片N 写法；判它们必须走 web 通道，
                            # 否则 R055（API 交付不得用 @图片N）会把 8 个官方示例全判硬失败。
                            "--delivery", "web", "--json"],
                           capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
        except Exception:
            print(f"{label:<12} PARSE FAIL {r.stderr[:40]}")
            bad.append(label)
            continue
        kind = "complete" if label in complete else "fragment"
        n_h, n_w = len(d["hard_failures"]), len(d["warnings"])
        brief = " / ".join(w.split("；")[0][:34] for w in d["warnings"])
        print(f"{label:<12} {kind:<10} {shown:<10} {model:<7} {n_h:<6} {n_w:<6} {brief}")
        all_warns[label] = list(d["warnings"])
        if kind == "complete" and n_h > 0:
            bad.append(label)
        # v0.39.4: 完整示例带 warning 也记下来。硬失败是"规则错了"，
        # 警告是"官方范例本身有可改进处" —— 后者要人工确认，不能静默放过。
        if kind == "complete" and n_w > 0:
            noisy.append((label, n_w))

    print()
    # ---- warning baseline drift -------------------------------------------
    base_path = SKILL / "evals" / "official-gate-baseline.json"
    # P1: 结果前缀 [Rxxx] 是展示用的，基线只比规则本身；比对前两边都剥掉编号。
    current = {label: sorted(re.sub(r"^\[R\d{3}\]\s*", "", w).split("；")[0] for w in all_warns[label]) for label in all_warns}
    baseline = {}
    if base_path.exists():
        try:
            baseline = json.loads(base_path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"baseline unreadable ({e}); treating as empty")
    drift = []
    if args.update_baseline:
        base_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"baseline written: {base_path} ({len(current)} examples)")
    else:
        for label in sorted(set(current) | set(baseline)):
            now, was = set(current.get(label, [])), set(re.sub(r"^\[R\d{3}\]\s*", "", w) for w in baseline.get(label, []))
            for w in sorted(now - was):
                drift.append((label, "NEW", w))
            for w in sorted(was - now):
                drift.append((label, "GONE", w))
        if not baseline:
            print("NOTE: no baseline file yet — run once with --update-baseline to record it.")
        elif drift:
            print("DRIFT: the warning set on official examples changed since the baseline was recorded:")
            for label, kind, w in drift:
                print(f"  {label:<12} {kind:<5} {w[:80]}")
            print("  NEW  = a rule now fires on an official example (rule bug, or a real flaw — confirm)")
            print("  GONE = a rule stopped firing on an official example (a check may have gone dead)")
        else:
            print(f"baseline OK: warning sets identical for {len(current)} examples "
                  f"({sum(len(v) for v in current.values())} warnings recorded).")
    if noisy:
        print("NOTE: complete example(s) with warnings (confirm each is a real flaw, not a rule bug):")
        for label, n_w in noisy:
            print(f"  {label}: {n_w} warning(s)")
        print()
    if bad:
        print(f"GATE FAIL: official complete example(s) hard-failed: {', '.join(bad)}")
        print("A rule that fails the official reference is the rule that is wrong.")
        return 1
    if drift:
        print(f"GATE FAIL: warning drift on {len({d[0] for d in drift})} official example(s) — see DRIFT above.")
        return 1
    print("GATE PASS: no official complete example is hard-failed, warning sets match the baseline.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
