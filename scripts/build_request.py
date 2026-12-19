#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_request.py — 从已定稿的分段 prompt 文本生成并校验 API 请求体。

替代「临时写一段 python 生成／再写一段校验」的来回。字段取值以
references/api-reference.md 与 assets/api-request-template.md 为准。

用法：
  python3 scripts/build_request.py \
      --seg 段1_起手缠斗_12s.txt --seg 段2_逆转终击_12s.txt \
      --mode text --seconds 12 --ratio 16:9 --out api_requests.json

  # reference 模式：
  python3 scripts/build_request.py --seg p.txt --mode reference \
      --images https://.../1.png --images https://.../2.png \
      --audios https://.../1.mp3

  # keyframe 模式：
  python3 scripts/build_request.py --seg p.txt --mode keyframe \
      --first-frame https://.../first.png --last-frame https://.../last.png

校验不通过：打印原因并以退出码 2 退出，不写文件。
"""

import argparse
import json
import sys
from pathlib import Path

MODELS = ("agnes-video-2.5-flash", "agnes-video-2.5")
MODES = ("text", "keyframe", "reference")
RATIOS = ("21:9", "16:9", "4:3", "1:1", "3:4", "9:16")
SIZES = ("720P", "1080P")
PLACEHOLDER_HINTS = ("<Picture", "<Audio")


def fail(errors):
    print("请求体校验失败：", file=sys.stderr)
    for e in errors:
        print("  - " + e, file=sys.stderr)
    sys.exit(2)


def parse_seconds(raw):
    try:
        v = int(str(raw).strip())
    except ValueError:
        fail(["seconds 必须是 4–12 的整数（字符串形式写进请求体）：%r" % raw])
    if not 4 <= v <= 12:
        fail(["seconds 超出 4–12：%s" % raw])
    return str(v)


def read_prompt(path):
    p = Path(path)
    if not p.is_file():
        fail(["找不到分段文件：%s" % path])
    text = p.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        fail(["分段文件是空的：%s" % path])
    return text


def check_media(prompt, mode, images, audios, first_frame, last_frame):
    errors = []
    has_placeholder = any(h in prompt for h in PLACEHOLDER_HINTS)

    if mode == "text":
        if images or audios or first_frame or last_frame:
            errors.append("text 模式不能带媒体字段（images/audios/first_frame/last_frame）")
        if has_placeholder:
            errors.append("text 模式的 prompt 里出现了 <Picture N>/<Audio N> 占位符（应为纯文字）")

    elif mode == "keyframe":
        if not (first_frame or last_frame):
            errors.append("keyframe 模式至少要给 --first-frame 或 --last-frame 之一")
        if images or audios:
            errors.append("keyframe 模式禁用 images/audios（与首尾帧互斥）")
        if has_placeholder:
            errors.append("keyframe 模式不该用 <Picture N>/<Audio N> 指代素材（应直接描述首尾帧）")

    else:  # reference
        if not (images or audios):
            errors.append("reference 模式至少要给 --images 或 --audios 之一")
        if first_frame or last_frame:
            errors.append("reference 模式禁用 first_frame/last_frame（与 images/audios 互斥）")
        if not has_placeholder:
            errors.append("reference 模式的 prompt 里没有 <Picture N>/<Audio N> 占位符")
        for i, _ in enumerate(images, 1):
            if "<Picture %d>" % i not in prompt:
                errors.append("prompt 里没有引用 <Picture %d>（素材未写明用途会被机检判硬失败）" % i)
        for i, _ in enumerate(audios, 1):
            if "<Audio %d>" % i not in prompt:
                errors.append("prompt 里没有引用 <Audio %d>（素材未写明用途会被机检判硬失败）" % i)
    return errors


def main():
    ap = argparse.ArgumentParser(description="生成并校验 api_requests.json")
    ap.add_argument("--seg", action="append", required=True, help="分段 prompt 文件，可重复")
    ap.add_argument("--mode", required=True, choices=MODES)
    ap.add_argument("--seconds", default="5", help="4–12，默认 5")
    ap.add_argument("--ratio", default="16:9", choices=RATIOS)
    ap.add_argument("--size", default="720P", choices=SIZES)
    ap.add_argument("--model", default="agnes-video-2.5-flash", choices=MODELS)
    ap.add_argument("--images", action="append", default=[], help="图片 URL，可重复，≤5")
    ap.add_argument("--audios", action="append", default=[], help="音频 URL，可重复，≤3")
    ap.add_argument("--first-frame", default=None)
    ap.add_argument("--last-frame", default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", default="api_requests.json")
    args = ap.parse_args()

    errors = []
    if args.model == "agnes-video-2.5-flash" and args.size != "720P":
        errors.append("Flash 只支持 size=720P（写 1080P 会 400）")
    if len(args.images) > 5:
        errors.append("images 最多 5 张，当前 %d" % len(args.images))
    if len(args.audios) > 3:
        errors.append("audios 最多 3 段，当前 %d" % len(args.audios))

    prompts = []
    for i, path in enumerate(args.seg, 1):
        try:
            prompts.append((path, read_prompt(path)))
        except SystemExit:
            raise
        except Exception as exc:  # pragma: no cover
            errors.append("第 %d 段读取失败：%s（%s）" % (i, path, exc))

    seconds = parse_seconds(args.seconds)
    for path, prompt in prompts:
        errors.extend("%s：%s" % (path, e) for e in check_media(
            prompt, args.mode, args.images, args.audios,
            args.first_frame, args.last_frame))

    if errors:
        fail(errors)

    requests = []
    for path, prompt in prompts:
        body = {
            "model": args.model,
            "prompt": prompt,
            "mode": args.mode,
            "seconds": seconds,
            "size": args.size,
            "aspect_ratio": args.ratio,
        }
        # n 只有 1 可选、即默认值，按集成文档不需要写进请求体
        if args.mode == "keyframe":
            if args.first_frame:
                body["first_frame"] = args.first_frame
            if args.last_frame:
                body["last_frame"] = args.last_frame
        else:
            if args.images:
                body["images"] = list(args.images)
            if args.audios:
                body["audios"] = list(args.audios)
        if args.seed is not None:
            body["seed"] = args.seed
        requests.append(body)

    out = Path(args.out)
    out.write_text(json.dumps(requests, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("OK: %d 个请求体 -> %s" % (len(requests), out))
    for i, (path, _) in enumerate(prompts, 1):
        print("  段%d: %s" % (i, path))
    print("\n下一步机检（一次跑完所有段）：")
    print('  for f in %s; do python3 scripts/lint_prompt.py "$f" --seconds %s '
          '--format agnes --mode %s --json; done' % (
              " ".join(args.seg), seconds, args.mode))


if __name__ == "__main__":
    main()
