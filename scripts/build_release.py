#!/usr/bin/env python3
"""
《从大模型到智能体》发布成品固定化构建流水线：
1. 将缺失或过期的 SVG（正文配图 + 微信双比例封面）通过 macOS qlmanage + sips 转为精确 2x PNG；
2. 基于每节 `首图-主图-2.35比1.svg` 无损扩展生成 16:9 知乎专栏封面 `首图-知乎-16比9.png`（1920x1080）；
3. 从各小节主稿 `微信公众号.md`（含首行 `# 《从LLM到Agent》X.Y｜标题`，无备选标题/摘要元信息块）增量生成同目录 `知乎.md`
   （保留完整 `# 《从LLM到Agent》X.Y｜标题`、折叠居中图注、转换 jsDelivr/GitHub/本地图链、自动修正 CommonMark 粗体边界）。

用法示例：
  python3 scripts/build_release.py                  # 增量构建全库缺失/过期的 PNG、知乎封面与 知乎.md
  python3 scripts/build_release.py --chapter 04     # 仅构建第 04 章
  python3 scripts/build_release.py --section 4.2    # 仅构建 4.2 节
  python3 scripts/build_release.py --force          # 强制全量重建
  python3 scripts/build_release.py --svg-only       # 仅渲染 SVG -> 2x PNG（含知乎 16:9 封面）
  python3 scripts/build_release.py --zhihu-only     # 仅生成 微信公众号.md -> 知乎.md
  python3 scripts/build_release.py --dry-run        # 仅预览待构建文件，不写入
"""
import argparse
import glob
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote

REPO_ROOT = Path(__file__).resolve().parents[1]
PUB_ROOT = REPO_ROOT / "成品"

GITHUB_OWNER_REPO = "LuBanLab/llm-to-agent"
GITHUB_BRANCH = "main"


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
        raise ValueError(f'缺少标准 viewBox="0 0 W H"：{svg_path}')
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


def needs_zhihu_cover(cover_235_svg: Path, force: bool) -> bool:
    if force:
        return True
    out_png = cover_235_svg.parent / "首图-知乎-16比9.png"
    return (not out_png.exists()) or (out_png.stat().st_mtime < cover_235_svg.stat().st_mtime)


def rasterize_zhihu_cover(cover_235_svg: Path, scale: int = 2) -> tuple[int, int]:
    """Expand 2.35:1 cover SVG onto a seamless 16:9 canvas (960x540 -> 1920x1080 @ 2x)."""
    svg_txt = cover_235_svg.read_text(encoding="utf-8")
    m = re.search(r'viewBox="0 0 (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)"', svg_txt)
    if not m:
        raise ValueError(f'缺少标准 viewBox="0 0 W H"：{cover_235_svg}')
    vw, vh = float(m.group(1)), float(m.group(2))

    # Extract background fill (default #f5f7fa)
    m_bg = re.search(r'<rect[^>]*fill="([^"]+)"', svg_txt)
    bg_fill = m_bg.group(1) if m_bg else "#f5f7fa"

    # Outer 16:9 logical canvas (960x540 -> 1920x1080 at 2x)
    cw, ch = 960, 540
    # Keep 40px horizontal breathing margin so even 3:2 feed crops preserve title text safely
    inner_w = 880.0
    inner_h = inner_w * (vh / vw)
    ox = (cw - inner_w) / 2.0
    oy = (ch - inner_h) / 2.0

    # Strip XML declaration if any, then rewrite outer <svg ...> opening tag to nested <svg x=... y=... width=... height=...>
    inner_svg = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", svg_txt.strip())
    inner_svg = re.sub(r'(<svg\b[^>]*?)\s+width="[^"]*"', r"\1", inner_svg, count=1)
    inner_svg = re.sub(r'(<svg\b[^>]*?)\s+height="[^"]*"', r"\1", inner_svg, count=1)
    inner_svg = re.sub(
        r"<svg\b",
        f'<svg x="{ox:.2f}" y="{oy:.2f}" width="{inner_w:.2f}" height="{inner_h:.2f}"',
        inner_svg,
        count=1,
    )

    wrapped = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw} {ch}" role="img">\n'
        f'<rect width="{cw}" height="{ch}" fill="{bg_fill}"/>\n'
        f"{inner_svg}\n"
        f"</svg>\n"
    )

    out_png = cover_235_svg.parent / "首图-知乎-16比9.png"
    tw, th = cw * scale, ch * scale
    tmp_dir = tempfile.mkdtemp(prefix="zhihu_cov_", dir="/tmp")
    try:
        tmp_svg = Path(tmp_dir) / "in.svg"
        tmp_svg.write_text(wrapped, encoding="utf-8")
        subprocess.run(
            ["qlmanage", "-t", "-s", str(max(tw, th)), "-o", tmp_dir, str(tmp_svg)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        rendered = Path(tmp_dir) / "in.svg.png"
        if not rendered.is_file():
            raise RuntimeError(f"qlmanage 未生成知乎封面：{cover_235_svg}")
        subprocess.run(
            ["sips", "-c", str(th), str(tw), str(rendered), "--out", str(out_png)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        info = subprocess.check_output(
            ["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(out_png)],
            text=True,
        )
        pw = int(re.search(r"pixelWidth:\s*(\d+)", info).group(1))
        ph = int(re.search(r"pixelHeight:\s*(\d+)", info).group(1))
        if (pw, ph) != (tw, th):
            raise RuntimeError(f"知乎封面尺寸不匹配 {out_png.name}: got {pw}x{ph}, expected {tw}x{th}")
        return pw, ph
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def build_remote_url(repo_rel_posix: str, image_mode: str, branch: str) -> str:
    encoded = "/".join(quote(seg, safe="") for seg in repo_rel_posix.split("/"))
    if image_mode == "jsdelivr":
        return f"https://cdn.jsdelivr.net/gh/{GITHUB_OWNER_REPO}@{branch}/{encoded}"
    if image_mode == "github":
        return f"https://raw.githubusercontent.com/{GITHUB_OWNER_REPO}/{branch}/{encoded}"
    raise ValueError(f"Unsupported remote image_mode: {image_mode}")


def load_title_from_checklist(sec_dir: Path) -> str:
    """Read `- **主推标题**` for this section from the sibling chapter publish checklist."""
    sec_num = sec_dir.name.split()[0]
    chap_dir = sec_dir.parent
    cls = sorted(chap_dir.glob("*发布清单*.md"))
    if not cls:
        raise FileNotFoundError(f"找不到同章发布清单：{chap_dir}")
    cl_txt = cls[0].read_text(encoding="utf-8")
    m_card = re.search(rf"^### {re.escape(sec_num)} 发布卡\b.*?(?=^### |\Z)", cl_txt, re.M | re.S)
    if not m_card:
        raise ValueError(f"发布清单缺少 `### {sec_num} 发布卡`：{cls[0]}")
    m_title = re.search(r"^- \*\*主推标题\*\*[　\s]+(.+)$", m_card.group(0), re.M)
    if not m_title:
        raise ValueError(f"发布清单 `### {sec_num} 发布卡` 缺少 `- **主推标题**`：{cls[0]}")
    return m_title.group(1).strip()


def strip_wechat_meta(md_text: str) -> tuple[str | None, str]:
    """Return (optional_h1_title, pure_body_without_wechat_meta)."""
    lines = md_text.splitlines()
    idx = 0
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    raw_title: str | None = None
    if idx < len(lines) and lines[idx].startswith("# "):
        raw_title = lines[idx][2:].strip()
        rest = "\n".join(lines[idx + 1 :]).lstrip("\n")
    else:
        rest = "\n".join(lines[idx:]).lstrip("\n")

    if rest.startswith(">"):
        m_sep = re.search(r"\n---\s*\n", rest)
        if m_sep:
            candidate = rest[: m_sep.start()].strip()
            if "备选标题" in candidate or "公众号摘要" in candidate:
                rest = rest[m_sep.end() :].lstrip("\n")
    return raw_title, rest


def format_zhihu_title(raw_title: str, keep_prefix: bool = True) -> str:
    if keep_prefix:
        return raw_title
    m = re.match(r"^《从LLM到Agent》\s*([S]?\d+\.\d+)\s*[｜|]\s*(.+)$", raw_title)
    if m:
        return m.group(2).strip()
    return raw_title


def fix_commonmark_bold_edges(line: str) -> str:
    """Normalize **bold** spans left-to-right so CommonMark/Zhihu Markdown never leaks literal **."""
    if "**" not in line:
        return line
    inline_code_re = re.compile(r"(`+[^`]*`+)")
    bold_re = re.compile(r"\*\*([^\n*]+?(?:\*[^\n*]+?)*)\*\*")
    punct_set = set("“”‘’（）()【】[]《》<>「」『』，。；：、！？,.!?:;—–-")

    def _fix_segment(seg: str) -> str:
        if "**" not in seg:
            return seg
        codes: dict[str, str] = {}

        def _stash(m: re.Match) -> str:
            k = f"ZXQIC{len(codes)}ZXQ"
            codes[k] = m.group(0)
            return k

        protected = inline_code_re.sub(_stash, seg)
        out: list[str] = []
        last = 0
        for m in bold_re.finditer(protected):
            prefix = protected[last : m.start()]
            inner = m.group(1)
            after_char = protected[m.end() : m.end() + 1]
            before_char = (out[-1][-1:] if out and not prefix else prefix[-1:]) if (prefix or out) else ""

            trail_punct = ""
            if len(inner) > 1 and inner[-1] in "。；：，、" and after_char and not after_char.isspace():
                trail_punct = inner[-1]
                inner = inner[:-1]

            need_lead_space = bool(
                before_char
                and not before_char.isspace()
                and before_char not in punct_set
                and inner
                and inner[0] in punct_set
            )
            eff_after = trail_punct or after_char
            need_trail_space = bool(
                eff_after
                and not eff_after.isspace()
                and eff_after not in punct_set
                and inner
                and inner[-1] in punct_set
            )

            out.append(prefix)
            if need_lead_space:
                out.append(" ")
            out.append(f"**{inner}**")
            if need_trail_space:
                out.append(" ")
            if trail_punct:
                out.append(trail_punct)
            last = m.end()
        out.append(protected[last:])
        result = "".join(out)
        for k, v in codes.items():
            result = result.replace(k, v)
        return result

    if line.lstrip().startswith("|") and line.rstrip().endswith("|"):
        return "|".join(_fix_segment(c) for c in line.split("|"))
    return _fix_segment(line)


def convert_to_zhihu_markdown(
    wechat_md: Path,
    image_mode: str = "jsdelivr",
    branch: str = GITHUB_BRANCH,
    keep_prefix: bool = True,
) -> tuple[str, int]:
    """Convert `微信公众号.md` into Zhihu Column Markdown text. Returns (text, img_count)."""
    sec_dir = wechat_md.parent

    raw_text = wechat_md.read_text(encoding="utf-8-sig")
    raw_title, body = strip_wechat_meta(raw_text)
    if raw_title is None:
        raw_title = load_title_from_checklist(sec_dir)
    zhihu_title = format_zhihu_title(raw_title, keep_prefix=keep_prefix)

    lines = body.splitlines()
    out_lines: list[str] = [f"# {zhihu_title}", ""]
    in_code = False
    img_count = 0
    i = 0

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_code = not in_code
            out_lines.append(line)
            i += 1
            continue
        if in_code:
            out_lines.append(line)
            i += 1
            continue

        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if m_img:
            alt_text, img_rel = m_img.group(1).strip(), m_img.group(2).strip()
            img_file = (sec_dir / img_rel).resolve()
            if not img_file.is_file():
                raise FileNotFoundError(f"找不到图片：{img_file}")
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            caption = alt_text
            consumed_caption = False
            if j < len(lines):
                m_cap = re.match(r"^\*(图\s*\d+[^*]+)\*$", lines[j].strip())
                if m_cap:
                    caption = m_cap.group(1).strip()
                    consumed_caption = True

            if image_mode == "local":
                img_target = img_rel
            else:
                repo_rel = img_file.relative_to(REPO_ROOT).as_posix()
                img_target = build_remote_url(repo_rel, image_mode, branch)

            out_lines.append(f"![{caption}]({img_target})")
            img_count += 1
            i = (j + 1) if consumed_caption else (i + 1)
            continue

        out_lines.append(fix_commonmark_bold_edges(line))
        i += 1

    return "\n".join(out_lines).rstrip() + "\n", img_count


def needs_zhihu_render(wechat_md: Path, force: bool) -> bool:
    if force:
        return True
    zhihu_md = wechat_md.parent / "知乎.md"
    if not zhihu_md.exists():
        return True
    z_mtime = zhihu_md.stat().st_mtime
    if z_mtime < wechat_md.stat().st_mtime:
        return True
    for cl in wechat_md.parent.parent.glob("*发布清单*.md"):
        if z_mtime < cl.stat().st_mtime:
            return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--chapter", help="按章号前缀筛选（如 04、15、S01）")
    parser.add_argument("--section", help="按小节前缀筛选（如 4.2、15.1、S1.1）")
    parser.add_argument("--svg-only", action="store_true", help="仅执行 SVG -> 2x PNG 栅格化")
    parser.add_argument("--zhihu-only", action="store_true", help="仅执行 微信公众号.md -> 知乎.md 同步")
    parser.add_argument(
        "--image-mode",
        choices=("jsdelivr", "github", "local"),
        default="jsdelivr",
        help="知乎.md 配图地址模式：jsdelivr（默认）/ github / local",
    )
    parser.add_argument("--branch", default=GITHUB_BRANCH, help=f"远端分支名（默认 {GITHUB_BRANCH}）")
    parser.add_argument(
        "--strip-prefix",
        action="store_true",
        help="知乎.md 去除《从LLM到Agent》X.Y｜标题前缀（默认保留完整前缀）",
    )
    parser.add_argument("--force", action="store_true", help="忽略时间戳，强制全量重建")
    parser.add_argument("--dry-run", action="store_true", help="仅列出待构建文件，不写入磁盘")
    parser.add_argument("--scale", type=int, default=2, help="PNG 渲染倍率（默认 2）")
    args = parser.parse_args()

    if args.svg_only and args.zhihu_only:
        parser.error("--svg-only 与 --zhihu-only 不能同时指定")

    errors: list[str] = []

    # Step 1: SVG -> 2x PNG + 16:9 Zhihu covers
    svg_built = 0
    svg_skipped = 0
    zcov_built = 0
    zcov_skipped = 0
    if not args.zhihu_only:
        svgs = sorted(Path(p) for p in glob.glob(str(PUB_ROOT / "*" / "*" / "*" / "**" / "*.svg"), recursive=True))
        svgs = [p for p in svgs if match_scope(p, args.chapter, args.section)]
        todo_svgs = [p for p in svgs if needs_svg_render(p, args.force)]
        svg_skipped = len(svgs) - len(todo_svgs)

        cover_235s = sorted(Path(p) for p in glob.glob(str(PUB_ROOT / "*" / "*" / "*" / "首图-主图-2.35比1.svg")))
        cover_235s = [p for p in cover_235s if match_scope(p, args.chapter, args.section)]
        todo_zcovs = [p for p in cover_235s if needs_zhihu_cover(p, args.force)]
        zcov_skipped = len(cover_235s) - len(todo_zcovs)

        if (todo_svgs or todo_zcovs) and not args.dry_run:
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

        for cov in todo_zcovs:
            rel = (cov.parent / "首图-知乎-16比9.png").relative_to(REPO_ROOT)
            if args.dry_run:
                print(f"[DRY-RUN ZHIHU-COVER] {rel}")
                zcov_built += 1
                continue
            try:
                pw, ph = rasterize_zhihu_cover(cov, scale=args.scale)
                print(f"[OK ZHIHU-COVER] {rel} -> {pw}x{ph}")
                zcov_built += 1
            except Exception as exc:
                errors.append(f"ZHIHU-COVER {rel}: {exc}")
                print(f"[FAIL ZHIHU-COVER] {rel}: {exc}", file=sys.stderr)

    # Step 2: 微信公众号.md -> 知乎.md
    zhihu_built = 0
    zhihu_skipped = 0
    if not args.svg_only:
        mds = sorted(Path(p) for p in glob.glob(str(PUB_ROOT / "*" / "*" / "*" / "微信公众号.md")))
        mds = [p for p in mds if match_scope(p, args.chapter, args.section)]
        todo_mds = [p for p in mds if needs_zhihu_render(p, args.force)]
        zhihu_skipped = len(mds) - len(todo_mds)
        for md in todo_mds:
            rel = md.relative_to(REPO_ROOT)
            out_zhihu = md.parent / "知乎.md"
            if args.dry_run:
                print(f"[DRY-RUN ZHIHU] {rel} -> {out_zhihu.name}")
                zhihu_built += 1
                continue
            try:
                content, img_cnt = convert_to_zhihu_markdown(
                    md,
                    image_mode=args.image_mode,
                    branch=args.branch,
                    keep_prefix=not args.strip_prefix,
                )
                out_zhihu.write_text(content, encoding="utf-8")
                print(f"[OK ZHIHU] {out_zhihu.relative_to(REPO_ROOT)} (imgs={img_cnt}, mode={args.image_mode})")
                zhihu_built += 1
            except Exception as exc:
                errors.append(f"ZHIHU {rel}: {exc}")
                print(f"[FAIL ZHIHU] {rel}: {exc}", file=sys.stderr)

    print(
        f"\n构建汇总：SVG 构建 {svg_built}（跳过 {svg_skipped}）| "
        f"知乎封面 构建 {zcov_built}（跳过 {zcov_skipped}）| "
        f"知乎.md 构建 {zhihu_built}（跳过 {zhihu_skipped}）| 失败 {len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
