#!/usr/bin/env python3
"""Assert every red/green fixture still produces its DOCUMENTED hard/warn count.

WHY THIS EXISTS
---------------
`evals/README.md` carries a table of what each fixture must produce. On
2026-11-26 that table said `bad_mode_keyframe → warn≥2`, but the second warning
only exists with `--mode keyframe`, which the documented run command never
passed — so the row described an outcome nobody had ever seen. A fixture whose
expected value is written by hand and never re-checked is not a test; it is a
rumour with a filename.

`check_sites.py` proves every check CAN fire. This script proves every fixture
still fires the check it was written for — a rule that gets loosened shows up
here as a count that drops, a rule that gets stricter as one that rises.

WHAT IT DOES
------------
Runs every `evals/lint-fixtures/*.txt` with the flags recorded in EXPECT below
and compares (hard, warn) exactly. It also checks the exit-code contract the
workbench relies on (0 clean / 1 warn only / 2 hard), that every fixture file
is registered, and that every registered name exists.

Usage:
    python3 scripts/check_fixtures.py            # report + exit status
    python3 scripts/check_fixtures.py --quiet    # only print failures

Changing a rule on purpose? Run this first, read which rows moved, confirm each
move is intended, THEN update EXPECT and the README table in the same commit.
"""

import argparse
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
FIXTURES = SKILL / "evals" / "lint-fixtures"

# name -> (hard, warn, extra args). Flags not listed take the CLI defaults
# (--seconds 12, --format agnes, no --mode, --model flash, --delivery api) — the
# same defaults the workbench gets.
# v0.40.0：14 个夹具写的是指南原文的网页端占位符（@图片N），它们判的是「指南内容层」，
# 不是交付通道，所以显式加 --delivery web；只有 bad_web_placeholder 走默认 api 通道，
# 专门钉 R055。API 语法（<Picture N>）的夹具不加任何 delivery 参数。
EXPECT = {
    # ---- green: must stay clean -------------------------------------------------
    "good_guide":            (0, 0, ["--delivery", "web"]),
    "good_agnes":            (0, 0, []),
    "good_oblique_cut":      (0, 0, []),   # 「斜切到」是物理动作，不是切镜（v0.39.6 误报修复）
    "good_oblique_cut2":     (0, 0, []),   # 「斜切至」同上
    "good_six":              (0, 0, ["--format", "six"]),
    "good_en":               (0, 0, ["--mode", "reference"]),
    "good_core_idea":        (0, 0, []),
    "good_visual_process":   (0, 0, ["--delivery", "web"]),
    "good_shot_cut":         (0, 0, []),
    "good_tags_flash":       (0, 0, []),
    "good_audio_repl":       (0, 0, []),
    "good_mode_text":        (0, 0, ["--mode", "text"]),
    "good_check_kf_en":      (0, 0, ["--mode", "keyframe"]),
    "good_check_kf_joint":   (0, 0, ["--mode", "keyframe", "--delivery", "web"]),
    "good_headers_bold":     (0, 0, ["--delivery", "web"]),
    "good_headers_md":       (0, 0, ["--delivery", "web"]),
    "good_headers_en_bold":  (0, 0, []),
    "good_lyrics_block":     (0, 0, ["--seconds", "3"]),
    "good_prism_global":       (0, 0, []),
    # ---- red: each row pins ONE check's behaviour -------------------------------
    "bad_guide":             (5, 3, ["--delivery", "web"]),
    "bad_six":               (2, 5, ["--format", "six"]),
    "bad_six_order":         (1, 2, ["--format", "six"]),
    "bad_h3":                (1, 4, ["--format", "h3"]),
    "bad_en":                (4, 5, ["--mode", "reference"]),   # v0.40.0：R020 升硬闸
    "bad_core_idea":         (2, 5, []),                        # v0.40.0：R020 + R034 升硬闸
    "bad_visual_process":    (2, 3, ["--delivery", "web"]),     # v0.40.0：R020 升硬闸
    "bad_shot_cut":          (3, 0, []),                        # v0.40.0：R016 升硬闸
    "bad_tags_video_flash":  (2, 1, ["--delivery", "web"]),     # v0.40.0：R020 升硬闸
    "bad_audio_repl":        (2, 3, []),                        # v0.40.0：R020 升硬闸
    "bad_mode_keyframe":     (0, 2, ["--mode", "keyframe", "--delivery", "web"]),   # 0/1 without --mode
    "bad_pitfalls":          (4, 0, ["--delivery", "web"]),     # v0.40.0：R016 升硬闸
    "bad_pitfalls_text":     (0, 5, []),
    "bad_principles":        (5, 3, ["--delivery", "web"]),     # v0.40.0：R016 升硬闸
    "bad_check_core_empty":  (0, 4, ["--delivery", "web"]),
    "bad_check_no_shot_size": (0, 1, []),
    "bad_check_voice_cut":   (0, 1, []),
    "bad_check_kf_frames_only": (0, 2, ["--mode", "keyframe", "--delivery", "web"]),  # 0/1 without --mode
    "bad_check_many_placeholders": (0, 2, ["--delivery", "web"]),
    "bad_check_cross_shot":  (0, 1, []),
    "bad_check_emotion_turn": (0, 1, []),
    "bad_check_vague_speaker": (0, 1, []),
    "bad_check_vague_lock":  (0, 1, ["--delivery", "web"]),
    "bad_check_negation_order": (1, 1, []),
    "bad_check_onetake_syn": (2, 2, []),
    "bad_check_flash_1080p": (1, 0, []),
    "bad_check_word_density": (0, 1, ["--seconds", "1"]),   # 0/1 but a different warning at 12s
    "bad_cut_verb":          (0, 2, []),   # 真「切到」仍要报：反例守住别把切镜词一起放过
    "bad_prism_global_hollow": (0, 1, []),   # 棱镜版【全局设定】三行全是空壳 → 只报 R053（官方 47 夹具不受影响）
    "bad_prism_seg_bare":      (0, 1, []),   # 棱镜版第 2 段正向无景别无运镜 → 只报 R054；<Audio 1> 节奏参考写法不触发 R008/R010
    # v0.40.0：API 交付通道下网页端占位符 → 只报 R055（同一份稿子 --delivery web 下 0/0）
    "bad_web_placeholder":   (1, 0, []),
    # v0.40.1：全篇正向排他（无任何「不要/避免/no」）必须放行——修前被 R008 判硬失败
    "good_positive_exclusive": (0, 0, []),
    # v0.40.1：1869 字长稿，其余全合规 → 只报 R056 长度提示
    "bad_prompt_too_long":   (0, 1, []),
    # v0.40.1：留一法发现 R036/R038/R044 三条模式规则零咬合（测试集无对应用例）。
    # 它们的失败模式是真的（text 带占位符=400；keyframe 不写首尾帧模型不知道从哪端开始；
    # §4.3 纯文字要求景别分层），所以补夹具而不是删规则。
    "bad_mode_text_placeholder":  (1, 1, ["--mode", "text"]),        # 只该报 R036（外加 R025）
    "bad_mode_keyframe_no_frame": (1, 1, ["--mode", "keyframe"]),    # 只该报 R038（外加 R025）
    "bad_mode_text_no_tiers":     (0, 5, ["--mode", "text"]),        # R044 在其中，另带 4 条真实缺项
}


def expected_exit(hard, warn):
    return 2 if hard else (1 if warn else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    files = {p.stem: p for p in FIXTURES.glob("*.txt")}
    unregistered = sorted(set(files) - set(EXPECT))
    missing = sorted(set(EXPECT) - set(files))
    failures = []
    for name in unregistered:
        failures.append((name, "夹具未登记期望值（新夹具必须同时写进 EXPECT 和 evals/README.md 的表）"))
    for name in missing:
        failures.append((name, "EXPECT 里有但文件不存在"))

    for name, (eh, ew, extra) in sorted(EXPECT.items()):
        if name not in files:
            continue
        seconds = "12"
        for i, a in enumerate(extra):
            if a == "--seconds":
                seconds = extra[i + 1]
        cmd = [sys.executable, str(HERE / "lint_prompt.py"), str(files[name]),
               "--seconds", seconds, *extra, "--json"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        try:
            j = json.loads(r.stdout)
        except json.JSONDecodeError:
            failures.append((name, "输出不是合法 JSON: %r" % r.stdout[:80] + r.stderr[-200:]))
            continue
        h, w = len(j["hard_failures"]), len(j["warnings"])
        if (h, w) != (eh, ew):
            detail = ""
            if name == "bad_mode_keyframe" and "--mode" not in extra:
                detail = "（少的那条是 keyframe 模式专属检查——这个夹具必须带 --mode keyframe 跑）"
            failures.append((name, f"实测 hard={h} warn={w}，文档/EXPECT 记录的是 hard={eh} warn={ew}{detail}"))
        want = expected_exit(h, w)
        if r.returncode != want:
            failures.append((name, f"退出码 {r.returncode} 与契约不符（应为 {want}：0 干净 / 1 仅警告 / 2 有硬闸）"))

    if not args.quiet:
        print(f"fixtures: {len(EXPECT)} | mismatches: {len(failures)}")
    for name, msg in failures:
        print(f"  ✗ {name}: {msg}")
    if failures:
        print("\n→ a fixture whose count moved means a rule changed. Confirm it was on purpose, then update EXPECT and the README table together.")
        return 1
    if not args.quiet:
        print("OK: every fixture produces its documented hard/warn count and exit code.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
