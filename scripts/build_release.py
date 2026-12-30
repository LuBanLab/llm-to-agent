#!/usr/bin/env python3
"""
《从大模型到智能体》发布成品固定化构建流水线：
1. 将缺失或过期的 SVG（正文配图 + 双比例封面）通过 macOS qlmanage + sips 转为精确 2x PNG；
2. 调用 .agents/skills/tech-explainer/scripts/render_wechat.py 渲染缺失或过期的微信 HTML 并验证 leaked_**=0。

用法示例：
  python3 scripts/build_release.py                  # 增量构建全库缺失/过期的 PNG 与 HTML
  python3 scripts/build_release.py --chapter 04     # 仅构建第 04 章
  python3 scripts/build_release.py --section 4.2    # 仅构建 4.2 节
  python3 scripts/build_release.py --force          # 强制全量重渲
  python3 scripts/build_release.py --svg-only       # 仅渲染 SVG -> 2x PNG
  python3 scripts/build_release.py --html-only      # 仅渲染 MD -> HTML
  python3 scripts/build_release.py --dry-run        # 仅预览待构建文件，不写入
"""
import argparse
import glob
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parents[1]
PUB_ROOT = REPO_ROOT / "发布成品"
RENDER_WECHAT = REPO_ROOT / ".agents" / "skills" / "tech-explainer" / "scripts" / "render_wechat.py"


def match_scope(path: Path, chapter: str | None, section: str | None) -> bool:
    rel_parts = path.relative_to(PUB_ROOT).parts
    if len(rel_parts) < 3:
        return False
    chap_dir = rel_parts[1]
    sec_dir = rel_parts[2]
    if chapter:
        prefix = chapter.strip()
        if not (chap_dir.startswith(prefix + " ") or chap_dir.startswith(prefix + "·") or chap_dir.split()[0] == prefix):
            return False
    if section:
        sp = section.strip()
        if not (sec_dir.startswith(sp + " ") or sec_dir.split()[0] == sp):
            return False
    return True


def rasterize_svg(svg_path: Path, scale: int = 2) -> tuple[int, int]:
    png_path = svg_path.with_suffix(".png")
    svg_txt = svg_path.read_text(encoding="utf-8")
    m = re.search(r'viewBox="0 0 (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)"', svg_txt)
    if not m:
        raise ValueError(f"缺少标准 viewBox=\"0 0 W H\"：{svg_path}")
    vw, vh = int(round(float(m.group(1)))), int(round(float(m.group(2))))
    tw, th = vw * scale, vh * scale

    tmp_dir = tempfile.mkdtemp(prefix="svg2png_", dir="/tmp")
    try:
        clean_svg = re.sub(r'(<svg\b[^>]*?)\s+width="[^"]*"', r"\1", svg_txt, count=1)
        clean_svg = re.sub(r'(<svg\b[^>]*?)\s+height="[^"]*"', r"\1", clean_svg, count=1)
        tmp_svg = Path(tmp_dir) / "in.svg"
        tmp_svg.write_text(clean_svg, encoding="utf-8")

        max_dim = max(tw, th)
        subprocess.run(
            ["qlmanage", "-t", "-s", str(max_dim), "-o", tmp_dir, str(tmp_svg)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        out_png = Path(tmp_dir) / "in.svg.png"
        if not out_png.is_file():
            raise RuntimeError(f"qlmanage 未生成输出文件：{svg_path}")

        subprocess.run(
            ["sips", "-c", str(th), str(tw), str(out_png), "--out", str(png_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        info = subprocess.check_output(
            ["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(png_path)],
            text=True,
        )
        pw = int(re.search(r"pixelWidth:\s*(\d+)", info).group(1))
        ph = int(re.search(r"pixelHeight:\s*(\d+)", info).group(1))
        if (pw, ph) != (tw, th):
            raise RuntimeError(f"尺寸不匹配 {svg_path.name}: got {pw}x{ph}, expected {tw}x{th}")
        return pw, ph
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def needs_svg_render(svg_path: Path, force: bool) -> bool:
    if force:
        return True
    png_path = svg_path.with_suffix(".png")
    return (not png_path.exists()) or (png_path.stat().st_mtime < svg_path.stat().st_mtime)


def needs_html_render(md_path: Path, force: bool) -> bool:
    if force:
        return True
    html_path = md_path.with_suffix(".html")
    if not html_path.exists():
        return True
    html_mtime = html_path.stat().st_mtime
    if html_mtime < md_path.stat().st_mtime:
        return True
    # Also rebuild HTML if any sibling diagram PNG is newer than HTML
    fig_dir = md_path.parent / "配图"
    if fig_dir.is_dir():
        for png in fig_dir.glob("*.png"):
            if png.stat().st_mtime > html_mtime:
                return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--chapter", help="按章号前缀筛选（如 04、15、S01）")
    parser.add_argument("--section", help="按小节前缀筛选（如 4.2、15.1、S1.1）")
    parser.add_argument("--svg-only", action="store_true", help="仅执行 SVG -> 2x PNG 栅格化")
    parser.add_argument("--html-only", action="store_true", help="仅执行 MD -> 微信 HTML 渲染")
    parser.add_argument("--force", action="store_true", help="忽略时间戳，强制全量重建")
    parser.add_argument("--dry-run", action="store_true", help="仅列出待构建文件，不写入磁盘")
    parser.add_argument("--scale", type=int, default=2, help="PNG 渲染倍率（默认 2）")
    args = parser.parse_args()

    if args.svg_only and args.html_only:
        parser.error("--svg-only 与 --html-only 不能同时指定")

    errors: list[str] = []

    # Step 1: SVG -> 2x PNG
    svg_built = 0
    svg_skipped = 0
    if not args.html_only:
        svgs = sorted(Path(p) for p in glob.glob(str(PUB_ROOT / "*" / "*" / "*" / "**" / "*.svg"), recursive=True))
        svgs = [p for p in svgs if match_scope(p, args.chapter, args.section)]
        todo_svgs = [p for p in svgs if needs_svg_render(p, args.force)]
        svg_skipped = len(svgs) - len(todo_svgs)
        if todo_svgs and not args.dry_run:
            for tool in ("qlmanage", "sips"):
                if not shutil.which(tool):
                    print(f"[ERROR] 缺少系统命令 {tool}（仅支持 macOS）", file=sys.stderr)
                    return 2
        for svg in todo_svgs:
            rel = svg.relative_to(REPO_ROOT)
            if args.dry_run:
                print(f"[DRY-RUN SVG] {rel}")
                svg_built += 1
                continue
            try:
                pw, ph = rasterize_svg(svg, scale=args.scale)
                print(f"[OK SVG] {rel} -> {pw}x{ph}")
                svg_built += 1
            except Exception as exc:
                errors.append(f"SVG {rel}: {exc}")
                print(f"[FAIL SVG] {rel}: {exc}", file=sys.stderr)

    # Step 2: MD -> WeChat HTML
    html_built = 0
    html_skipped = 0
    if not args.svg_only:
        if not RENDER_WECHAT.is_file():
            print(f"[ERROR] 找不到渲染脚本：{RENDER_WECHAT}", file=sys.stderr)
            return 2
        mds = sorted(Path(p) for p in glob.glob(str(PUB_ROOT / "*" / "*" / "*" / "*.md")))
        mds = [p for p in mds if "发布清单" not in p.name and match_scope(p, args.chapter, args.section)]
        todo_mds = [p for p in mds if needs_html_render(p, args.force)]
        html_skipped = len(mds) - len(todo_mds)
        for md in todo_mds:
            rel = md.relative_to(REPO_ROOT)
            out_html = md.with_suffix(".html")
            if args.dry_run:
                print(f"[DRY-RUN HTML] {rel}")
                html_built += 1
                continue
            res = subprocess.run(
                [sys.executable, str(RENDER_WECHAT), str(md), "-o", str(out_html)],
                capture_output=True,
                text=True,
            )
            if res.returncode == 0 and "leaked_**=0" in res.stdout:
                print(f"[OK HTML] {rel} ({res.stdout.strip().split('(')[-1]}")
                html_built += 1
            else:
                msg = (res.stderr or res.stdout).strip()
                errors.append(f"HTML {rel}: {msg}")
                print(f"[FAIL HTML] {rel}: {msg}", file=sys.stderr)

    print(
        f"\n构建汇总：SVG 构建 {svg_built}（跳过 {svg_skipped}）| "
        f"HTML 构建 {html_built}（跳过 {html_skipped}）| 失败 {len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
