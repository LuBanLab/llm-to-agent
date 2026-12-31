#!/usr/bin/env python3
"""
《从大模型到智能体》发布成品一键预发布验收脚本（CI / Linter）。

检查范围：
  1. 主稿结构与文风：微信公众号.md 首行唯一 `# 《从LLM到Agent》X.Y｜标题`（禁止含备选标题、公众号摘要及前置 `---` 元信息分隔线，便于直接导入公众号）、
     H2 问句、H3 全角冒号 `：`（兼容存量 `——`）、<=140 可见字符短段、零感叹号/省略号/路标 Emoji/高频 AI 套话、
     加粗健康度（无 ****、无未闭合 **、无括号误包）。
  2. 窄屏代码与表格：代码块 <=30 行、单行 <=90 字符、表格 <=5 列。
  3. 配图、封面与知乎.md：SVG XML 合法性、非占位模板图、同名 2x PNG 齐全且未过期、无孤儿图片、
     双比例封面齐全、禁止残留 `.html` 或旧命名 `.md`、同节 `知乎.md` 齐全且与主稿同步（去微信元信息、
     标题与主稿及发布清单完全一致、配图数量与图链完整、无裸露粗体风险）。
  4. 发布清单与核算一致：同章发布清单存在、相对链接 0 断链、每节发布卡含合规主推标题前缀与 <=120 字公众号摘要且与主稿标题同步、
     章节依据对应率（新版三分表：官方原文+公众号原文 >=90%、过渡词 <=10%；存量二分表：可对应 >=80%）与核心知识点采用率 >=90% 数学验算。

用法示例：
  python3 scripts/audit_release.py                # 验收全部发布成品
  python3 scripts/audit_release.py --chapter 04   # 仅验收第 04 章
  python3 scripts/audit_release.py --section 13.4 # 仅验收 13.4 节
  python3 scripts/audit_release.py --strict       # 警告也视为失败（非 0 退出）
  python3 scripts/audit_release.py --json         # 输出 JSON 报告
"""
import argparse
import glob
import json
import os
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parents[1]
PUB_ROOT = REPO_ROOT / "成品"

BANNED_AI_PHRASES = (
    "综上所述",
    "由此可见",
    "总而言之",
    "毫无疑问",
    "不可否认",
    "众所周知",
    "值得注意的是",
    "必须指出",
    "赋能",
    "抓手",
    "拉通",
)
SIGNPOST_EMOJIS = ("1️⃣", "2️⃣", "3️⃣", "4️⃣", "⚠️", "💡", "🚀", "⬇️", "✅", "❌", "👉", "🔥")
DRIFTED_TERMS = {
    "人机回圈": "人在回路",
    "子代理": "子智能体",
    "父代理": "父智能体",
    "多代理": "多智能体",
    "持续精调": "持续微调",
}
REQUIRED_COVERS = (
    "首图-主图-2.35比1.svg",
    "首图-主图-2.35比1.png",
    "首图-转发图-1比1.svg",
    "首图-转发图-1比1.png",
    "首图-知乎-16比9.png",
)


def match_scope(path: Path, chapter: str | None, section: str | None) -> bool:
    rel_parts = path.relative_to(PUB_ROOT).parts
    if len(rel_parts) < 3:
        return False
    chap_dir = rel_parts[1]
    sec_dir = rel_parts[2]
    if chapter:
        p = chapter.strip()
        if not (chap_dir.startswith(p + " ") or chap_dir.startswith(p + "·") or chap_dir.split()[0] == p):
            return False
    if section:
        s = section.strip()
        if not (sec_dir.startswith(s + " ") or sec_dir.split()[0] == s):
            return False
    return True


def strip_md_inline(s: str) -> str:
    s = re.sub(r"!\[([^\]]*)\]\([^)]+\)", "", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    return s.strip()


def strip_inline_code_and_quotes(s: str) -> str:
    s = re.sub(r"`[^`]*`", "", s)
    s = re.sub(r"“[^”]*”", "", s)
    s = re.sub(r'"[^"]*"', "", s)
    return s


def check_svg_file(svg_path: Path, errors: list[str], rel_base: Path, is_cover: bool = False) -> None:
    rel = svg_path.relative_to(rel_base)
    try:
        txt = svg_path.read_text(encoding="utf-8")
        root = ET.fromstring(txt)
    except Exception as exc:
        errors.append(f"[SVG_XML] {rel}: XML 解析失败 ({exc})")
        return

    lines = [l for l in txt.splitlines() if l.strip()]
    if not is_cover and len(lines) <= 10:
        errors.append(f"[SVG_TEMPLATE] {rel}: 仅 {len(lines)} 行，疑似占位模板 SVG")
    if "viewBox" not in root.attrib:
        errors.append(f"[SVG_VIEWBOX] {rel}: 缺少 viewBox 属性")

    png = svg_path.with_suffix(".png")
    if not png.is_file():
        errors.append(f"[PNG_MISSING] {rel}: 缺少同名 PNG")
    elif not os.environ.get("CI") and png.stat().st_mtime < svg_path.stat().st_mtime:
        errors.append(f"[PNG_STALE] {rel}: 同名 PNG 旧于 SVG")


def audit_article(md_path: Path, errors: list[str], warnings: list[str]) -> dict:
    sec_dir = md_path.parent
    rel = md_path.relative_to(REPO_ROOT)
    text = md_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    sec_num = sec_dir.name.split()[0]
    info = {
        "section": sec_num,
        "path": str(rel),
        "prose_noun_bolds": 0,
        "max_vis_len": 0,
        "max_code_len": 0,
        "max_table_cols": 0,
        "img_refs": 0,
    }

    # 1. H1 title & no WeChat meta block check (unique line-1 # 《从LLM到Agent》X.Y｜标题, no 备选标题/公众号摘要/leading ---)
    h1_lines = []
    _in_fence = False
    _seen_h2 = False
    for i, l in enumerate(lines, 1):
        st = l.strip()
        if st.startswith("```") or st.startswith("~~~"):
            _in_fence = not _in_fence
            continue
        if _in_fence:
            continue
        if st.startswith("## "):
            _seen_h2 = True
        if l.startswith("# ") and not l.startswith("## "):
            h1_lines.append((i, l))
        if "**备选标题**" in st or "**公众号摘要**" in st:
            errors.append(
                f"[WX_FORBIDDEN_META] {rel}:L{i}: 微信公众号.md 不应包含备选标题或公众号摘要（统一维护在同章发布清单）"
            )
        if not _seen_h2 and st == "---":
            errors.append(
                f"[WX_FORBIDDEN_META_SEP] {rel}:L{i}: 微信公众号.md 开篇不应保留元信息分隔线 `---`"
            )
    if len(h1_lines) != 1 or h1_lines[0][0] != 1:
        errors.append(f"[H1] {rel}: 需要首行唯一 `# ` 主标题（当前 {len(h1_lines)} 个）")
    else:
        title = h1_lines[0][1][2:].strip()
        expected_prefix = f"《从LLM到Agent》{sec_num}｜"
        if not title.startswith(expected_prefix):
            errors.append(f"[H1_PREFIX] {rel}: 主标题缺少前缀 `{expected_prefix}` -> `{title}`")

    # 2. Line-by-line checks
    in_code = False
    code_start = 0
    code_lines_cnt = 0
    referenced_imgs: set[str] = set()

    for i, raw in enumerate(lines, 1):
        s = raw.strip()
        if s.startswith("```") or s.startswith("~~~"):
            if not in_code:
                in_code = True
                code_start = i
                code_lines_cnt = 0
            else:
                if code_lines_cnt > 30:
                    warnings.append(f"[CODE_BLOCK_LEN] {rel}:L{code_start}: 代码块 {code_lines_cnt} 行（建议 <=30 行）")
                in_code = False
            continue
        if in_code:
            code_lines_cnt += 1
            info["max_code_len"] = max(info["max_code_len"], len(raw))
            if len(raw) > 90:
                errors.append(f"[CODE_LINE_LEN] {rel}:L{i}: 代码行长 {len(raw)} 字符 (>90)")
            continue

        # Forbidden residuals
        if re.search(r"\^(?:bk|cn2612)-", s):
            errors.append(f"[RESIDUAL_BLOCK_ID] {rel}:L{i}: 残留块标识")
        if s == "## 资料":
            errors.append(f"[RESIDUAL_REFS] {rel}:L{i}: 禁止保留 `## 资料` 区块")

        # Headings
        if s.startswith("## "):
            h2 = s[3:].strip()
            if not (h2.endswith("？") or "总结" in h2 or h2.startswith("附录")):
                warnings.append(f"[H2_QUESTION] {rel}:L{i}: 二级标题非问句 `{h2}`")
            continue
        if s.startswith("### "):
            h3 = s[4:].strip()
            if re.match(r"^\d+\.\d+ ", h3):
                if "：" not in h3 and "——" not in h3:
                    errors.append(f"[H3_FORMAT] {rel}:L{i}: 三级标题缺少全角冒号 `：`（或存量 `——`）: `{h3}`")
                if re.search(r"\s-\s", h3):
                    errors.append(f"[H3_HYPHEN] {rel}:L{i}: 三级标题误用半角短横线: `{h3}`")
            continue

        # Images
        for m_img in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", s):
            img_rel = m_img.group(1).strip()
            referenced_imgs.add(img_rel)
            img_full = sec_dir / img_rel
            if not img_full.is_file():
                errors.append(f"[IMG_MISSING] {rel}:L{i}: 引用图片不存在 `{img_rel}`")
        if s.startswith("!["):
            continue

        # Tables
        if s.startswith("|") and s.endswith("|"):
            if i < len(lines) and re.match(r"^\|[\s:-]+\|", lines[i].strip()):
                cols = len(s.strip("|").split("|"))
                info["max_table_cols"] = max(info["max_table_cols"], cols)
                if cols >= 6:
                    errors.append(f"[TABLE_WIDE] {rel}:L{i}: 表格共 {cols} 列（手机端上限 <=5 列）")
            continue

        # Bold health (outside inline code; replace code with placeholder so **`foo`** != ****)
        no_code = re.sub(r"`[^`]*`", "CODE", s)
        if "****" in no_code:
            errors.append(f"[BOLD_NESTED] {rel}:L{i}: 检测到嵌套 `****`")
        if no_code.count("**") % 2 != 0:
            errors.append(f"[BOLD_UNBALANCED] {rel}:L{i}: `**` 未成对闭合")
        for m_cb in re.finditer(r"`([^`]*)`", s):
            if "**" in m_cb.group(1):
                errors.append(f"[BOLD_IN_CODE] {rel}:L{i}: 行内代码含 `**` 会触发微信渲染泄漏")

        # Skip dividers / empty lines / headings for prose checks
        if not s or s.startswith("---") or s.startswith("#"):
            continue

        # Punctuation / AI-isms / signpost emoji (skip quoted strings & inline code)
        clean_s = strip_inline_code_and_quotes(s)
        if "！" in clean_s:
            errors.append(f"[PUNCT_EXCL] {rel}:L{i}: 正文含感叹号 `！`")
        if "……" in clean_s:
            errors.append(f"[PUNCT_ELLIPSIS] {rel}:L{i}: 正文含省略号 `……`")
        for em in SIGNPOST_EMOJIS:
            if em in s:
                errors.append(f"[SIGNPOST_EMOJI] {rel}:L{i}: 含路标 Emoji `{em}`")
        for phrase in BANNED_AI_PHRASES:
            if phrase in clean_s:
                warnings.append(f"[AI_PHRASE] {rel}:L{i}: 含禁用/高频 AI 套话 `{phrase}`")
        for bad_term, std_term in DRIFTED_TERMS.items():
            if bad_term in clean_s:
                errors.append(f"[TERM_DRIFT] {rel}:L{i}: 术语不统一 `{bad_term}` -> 应统一为 `{std_term}`")

        # Visible char length <= 140 for prose & list lines (exclude blockquotes)
        if not s.startswith(">"):
            vis = strip_md_inline(s)
            info["max_vis_len"] = max(info["max_vis_len"], len(vis))
            if len(vis) > 140:
                errors.append(f"[LINE_GT_140] {rel}:L{i}: 可见字符 {len(vis)} (>140): {vis[:60]}...")

            # Count prose noun bolds & warn on bracketed English inside short noun bolds
            if not re.match(r"^(- |\d+\. )", s) and not s.startswith("**表 "):
                for b in re.findall(r"\*\*([^*]+)\*\*", no_code):
                    if len(b) <= 16 and not any(p in b for p in "，。；："):
                        info["prose_noun_bolds"] += 1
                        if re.search(r"（[A-Za-z0-9][^）]*）", b):
                            warnings.append(f"[BOLD_PAREN] {rel}:L{i}: 建议中英括注外置 `**{b}**`")

    if in_code:
        errors.append(f"[CODE_UNCLOSED] {rel}: 代码围栏未闭合")

    if info["prose_noun_bolds"] < 8:
        warnings.append(f"[LOW_NOUN_BOLD] {rel}: 正文名词加粗偏少（{info['prose_noun_bolds']} 处）")

    info["img_refs"] = len(referenced_imgs)

    # 3. Figures & covers
    fig_dir = sec_dir / "配图"
    if fig_dir.is_dir():
        for svg in sorted(fig_dir.glob("*.svg")):
            check_svg_file(svg, errors, REPO_ROOT)
        ref_basenames = {Path(r).stem for r in referenced_imgs}
        for f in sorted(fig_dir.iterdir()):
            if f.suffix.lower() in (".svg", ".png") and f.stem not in ref_basenames:
                errors.append(f"[ORPHAN_IMG] {f.relative_to(REPO_ROOT)}: 未在主稿中引用")
    elif referenced_imgs:
        errors.append(f"[FIG_DIR_MISSING] {rel}: 主稿引用了图片但缺少 `配图/` 目录")

    for cov in REQUIRED_COVERS:
        cp = sec_dir / cov
        if not cp.is_file():
            errors.append(f"[COVER_MISSING] {sec_dir.relative_to(REPO_ROOT)}/{cov}: 缺少封面文件")
        elif cp.suffix == ".svg":
            check_svg_file(cp, errors, REPO_ROOT, is_cover=True)
        elif cov == "首图-知乎-16比9.png":
            src_235 = sec_dir / "首图-主图-2.35比1.svg"
            if src_235.is_file() and not os.environ.get("CI") and cp.stat().st_mtime < src_235.stat().st_mtime:
                errors.append(f"[COVER_STALE] {cp.relative_to(REPO_ROOT)}: 知乎封面旧于 2.35:1 封面 SVG")

    # 4. Sibling 知乎.md checks & forbid legacy .html / stray .md files
    for stray in sorted(sec_dir.iterdir()):
        if not stray.is_file():
            continue
        if stray.suffix.lower() == ".html":
            errors.append(f"[FORBIDDEN_HTML] {stray.relative_to(REPO_ROOT)}: 发布成品不再保留 .html 文件")
        elif stray.suffix.lower() == ".md" and stray.name not in ("微信公众号.md", "知乎.md"):
            errors.append(f"[UNEXPECTED_MD] {stray.relative_to(REPO_ROOT)}: 小节目录仅保留 微信公众号.md 与 知乎.md")

    zhihu_path = sec_dir / "知乎.md"
    if not zhihu_path.is_file():
        errors.append(f"[ZHIHU_MISSING] {rel}: 缺少同目录 `知乎.md`")
    else:
        zrel = zhihu_path.relative_to(REPO_ROOT)
        if not os.environ.get("CI") and zhihu_path.stat().st_mtime < md_path.stat().st_mtime:
            errors.append(f"[ZHIHU_STALE] {zrel}: 知乎.md 旧于 微信公众号.md")
        ztxt = zhihu_path.read_text(encoding="utf-8")
        zlines = ztxt.splitlines()

        # H1 check (must keep 《从LLM到Agent》X.Y｜ prefix; exact sync with checklist checked in audit_chapter_checklist)
        if not zlines or not zlines[0].startswith("# "):
            errors.append(f"[ZHIHU_H1] {zrel}: 缺少首行 # 主标题")
        else:
            ztitle = zlines[0][2:].strip()
            expected_zprefix = f"《从LLM到Agent》{sec_num}｜"
            if not ztitle.startswith(expected_zprefix):
                errors.append(f"[ZHIHU_PREFIX] {zrel}: 知乎标题缺少前缀 `{expected_zprefix}` -> `{ztitle}`")

        # Must not contain WeChat meta block
        if "> **公众号摘要**" in ztxt or "> **备选标题**" in ztxt:
            errors.append(f"[ZHIHU_WECHAT_META] {zrel}: 残留微信元信息块")

        # Image count, URL validity, and bold health outside fenced code blocks
        z_imgs: list[str] = []
        z_in_code = False
        for zi, zraw in enumerate(zlines, 1):
            zs = zraw.strip()
            if zs.startswith("```") or zs.startswith("~~~"):
                z_in_code = not z_in_code
                continue
            if z_in_code:
                continue
            for zm in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", zs):
                z_imgs.append(zm.group(1).strip())
            z_no_code = re.sub(r"`[^`]*`", "CODE", zs)
            if "****" in z_no_code:
                errors.append(f"[ZHIHU_BOLD_NESTED] {zrel}:L{zi}: 检测到嵌套 `****`")
            if z_no_code.count("**") % 2 != 0:
                errors.append(f"[ZHIHU_BOLD_UNBALANCED] {zrel}:L{zi}: `**` 未成对闭合")
            for m_cb in re.finditer(r"`([^`]*)`", zs):
                if "**" in m_cb.group(1):
                    errors.append(f"[ZHIHU_BOLD_IN_CODE] {zrel}:L{zi}: 行内代码含 `**`")

        if len(z_imgs) != len(referenced_imgs):
            errors.append(
                f"[ZHIHU_IMG_COUNT] {zrel}: 知乎.md 引图 {len(z_imgs)} 张 != 微信公众号.md 引图 {len(referenced_imgs)} 张"
            )
        for zurl in z_imgs:
            if zurl.startswith(("https://cdn.jsdelivr.net/gh/", "https://raw.githubusercontent.com/")):
                continue
            if not (sec_dir / zurl).is_file():
                errors.append(f"[ZHIHU_IMG_BROKEN] {zrel}: 无效图片路径 `{zurl}`")

    return info


def audit_chapter_checklist(chap_dir: Path, mds: list[Path], errors: list[str], warnings: list[str]) -> None:
    cls = list(chap_dir.glob("*发布清单*.md"))
    if len(cls) != 1:
        errors.append(f"[CHECKLIST_COUNT] {chap_dir.relative_to(REPO_ROOT)}: 应有唯一发布清单，当前 {len(cls)} 份")
        return
    cl_path = cls[0]
    rel = cl_path.relative_to(REPO_ROOT)
    cl_txt = cl_path.read_text(encoding="utf-8")

    # 1. Relative links in checklist (and forbid stale .html links)
    for m in re.finditer(r"\]\((?:<)?([^)>#]+)(?:>)?\)", cl_txt):
        target = m.group(1).strip()
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        if target.lower().endswith(".html"):
            errors.append(f"[CHECKLIST_HTML_LINK] {rel}: 禁止指向 .html `{target}`")
        full = (chap_dir / target).resolve()
        if not full.exists():
            errors.append(f"[CHECKLIST_LINK] {rel}: 断链 `{target}`")

    # 2. Title, summary & Zhihu H1 sync for every section in this chapter
    for md in mds:
        sec_dir = md.parent
        sec_num = sec_dir.name.split()[0]
        m_card = re.search(rf"^### {re.escape(sec_num)} 发布卡\b.*?(?=^### |\Z)", cl_txt, re.M | re.S)
        if not m_card:
            errors.append(f"[CHECKLIST_CARD_MISSING] {rel}: 缺少 `### {sec_num} 发布卡`")
            continue
        card = m_card.group(0)
        m_title = re.search(r"^- \*\*主推标题\*\*[　\s]+(.+)$", card, re.M)
        if not m_title:
            errors.append(f"[CHECKLIST_TITLE_MISSING] {rel}: `### {sec_num} 发布卡` 缺少 `- **主推标题**`")
        else:
            wx_title = m_title.group(1).strip()
            expected_prefix = f"《从LLM到Agent》{sec_num}｜"
            if not wx_title.startswith(expected_prefix):
                errors.append(f"[CHECKLIST_TITLE_PREFIX] {rel}: 主推标题缺少前缀 `{expected_prefix}` -> `{wx_title}`")
            md_lines = md.read_text(encoding="utf-8").splitlines()
            if md_lines and md_lines[0].startswith("# "):
                md_title = md_lines[0][2:].strip()
                if md_title != wx_title:
                    errors.append(
                        f"[TITLE_SYNC] {md.relative_to(REPO_ROOT)}: "
                        f"主稿标题 `{md_title}` 与清单主推标题 `{wx_title}` 不一致"
                    )
            zhihu_path = sec_dir / "知乎.md"
            if zhihu_path.is_file():
                zlines = zhihu_path.read_text(encoding="utf-8").splitlines()
                if zlines and zlines[0].startswith("# "):
                    ztitle = zlines[0][2:].strip()
                    if ztitle != wx_title:
                        errors.append(
                            f"[ZHIHU_TITLE_SYNC] {zhihu_path.relative_to(REPO_ROOT)}: "
                            f"标题 `{ztitle}` 与清单主推标题 `{wx_title}` 不一致"
                        )
        m_sum = re.search(r"^- \*\*公众号摘要\*\*[　\s]+(.+)$", card, re.M)
        if not m_sum:
            errors.append(f"[CHECKLIST_SUMMARY_MISSING] {rel}: `### {sec_num} 发布卡` 缺少 `- **公众号摘要**`")
        else:
            summary = m_sum.group(1).strip()
            if len(summary) > 120:
                errors.append(
                    f"[SUMMARY_GT_120] {rel} ({sec_num}): 公众号摘要 {len(summary)} 字（超出微信 120 字上限）"
                )

    # 3. Acceptance table math verification (dynamically parsed by Markdown header names)
    checked_rows = 0
    cl_lines = cl_txt.splitlines()
    cur_headers: list[str] = []

    def col_idx(headers: list[str], *keywords: str) -> int | None:
        for idx, h in enumerate(headers):
            if any(k in h for k in keywords):
                return idx
        return None

    for idx_line, line in enumerate(cl_lines):
        s = line.strip()
        if not (s.startswith("|") and s.endswith("|")):
            cur_headers = []
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        # Detect table header row
        if idx_line + 1 < len(cl_lines) and re.match(r"^\|[\s:-]+\|", cl_lines[idx_line + 1].strip()):
            cur_headers = cells
            continue
        if re.match(r"^\|[\s:-]+\|", s):
            continue
        if not cur_headers or not cells or not re.match(r"^(?:S)?\d+\.\d+$", cells[0]):
            continue
        if len(cells) != len(cur_headers):
            continue

        sec = cells[0]
        i_off = col_idx(cur_headers, "官方原文", "官方摘录")
        i_wx = col_idx(cur_headers, "公众号原文", "知识补充")
        i_corr = col_idx(cur_headers, "可对应")
        i_add = col_idx(cur_headers, "过渡词", "过渡衔接", "新增")
        i_tot = col_idx(cur_headers, "讲解总数")
        i_rate = col_idx(cur_headers, "对应率", "对应比例")
        i_core = col_idx(cur_headers, "核心总数")
        i_adopt = col_idx(cur_headers, "实质采用")
        i_part = col_idx(cur_headers, "部分采用")
        i_miss = col_idx(cur_headers, "未采用")
        i_arate = col_idx(cur_headers, "采用率")
        i_verdict = col_idx(cur_headers, "验收")

        if i_off is not None and i_wx is not None and i_add is not None and i_tot is not None:
            if all(cells[k].isdigit() for k in (i_off, i_wx, i_add, i_tot)):
                checked_rows += 1
                off = int(cells[i_off])
                wx = int(cells[i_wx])
                added = int(cells[i_add])
                total = int(cells[i_tot])
                grounded = off + wx
                if grounded + added != total:
                    errors.append(f"[MATH_CHARS] {rel} ({sec}): {off}+{wx}+{added} != {total}")
                if total == 0 or (grounded / total) < 0.90:
                    errors.append(f"[LOW_CORR] {rel} ({sec}): 章节依据对应率 < 90% ({grounded}/{total})")
                elif i_rate is not None:
                    expected_pct = f"{grounded / total * 100:.2f}%"
                    if expected_pct not in cells[i_rate]:
                        warnings.append(f"[PCT_ROUND] {rel} ({sec}): 对应率 `{cells[i_rate]}` vs 计算 {expected_pct}")
        elif i_corr is not None and i_add is not None and i_tot is not None:
            if cells[i_corr].isdigit() and cells[i_add].isdigit() and cells[i_tot].isdigit():
                checked_rows += 1
                corr, added, total = int(cells[i_corr]), int(cells[i_add]), int(cells[i_tot])
                if corr + added != total:
                    errors.append(f"[MATH_CHARS] {rel} ({sec}): {corr}+{added} != {total}")
                if total == 0 or (corr / total) < 0.80:
                    errors.append(f"[LOW_CORR] {rel} ({sec}): 原文对应率 < 80% ({corr}/{total})")
                elif i_rate is not None:
                    expected_pct = f"{corr / total * 100:.2f}%"
                    if expected_pct not in cells[i_rate]:
                        warnings.append(f"[PCT_ROUND] {rel} ({sec}): 对应率 `{cells[i_rate]}` vs 计算 {expected_pct}")

        if i_core is not None and i_adopt is not None and i_part is not None and i_miss is not None:
            if all(cells[k].isdigit() for k in (i_core, i_adopt, i_part, i_miss)):
                checked_rows += 1
                core_tot, adopt, part, miss = (
                    int(cells[i_core]),
                    int(cells[i_adopt]),
                    int(cells[i_part]),
                    int(cells[i_miss]),
                )
                if adopt + part + miss != core_tot:
                    errors.append(f"[MATH_CORE] {rel} ({sec}): {adopt}+{part}+{miss} != {core_tot}")
                if core_tot == 0 or (adopt / core_tot) < 0.90:
                    errors.append(f"[LOW_ADOPT] {rel} ({sec}): 核心知识点采用率 < 90% ({adopt}/{core_tot})")
                elif i_arate is not None:
                    expected_apct = f"{adopt / core_tot * 100:.2f}%"
                    if expected_apct not in cells[i_arate] and f"{adopt / core_tot * 100:.0f}%" not in cells[i_arate]:
                        warnings.append(f"[APCT_ROUND] {rel} ({sec}): 采用率 `{cells[i_arate]}` vs 计算 {expected_apct}")

        if i_verdict is not None and "通过" not in cells[i_verdict]:
            errors.append(f"[VERDICT] {rel} ({sec}): 验收状态非通过 (`{cells[i_verdict]}`)")

    if checked_rows == 0:
        warnings.append(f"[NO_ACCEPT_TABLE] {rel}: 未识别到标准验收数据行")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--chapter", help="按章号前缀筛选（如 04、15、S01）")
    parser.add_argument("--section", help="按小节前缀筛选（如 4.2、15.1、S1.1）")
    parser.add_argument("--strict", action="store_true", help="将警告也视为不通过（返回非 0）")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出完整报告")
    args = parser.parse_args()

    mds = sorted(Path(p) for p in glob.glob(str(PUB_ROOT / "*" / "*" / "*" / "微信公众号.md")))
    mds = [p for p in mds if match_scope(p, args.chapter, args.section)]

    if not mds:
        print("未匹配到任何发布成品主稿（微信公众号.md）。", file=sys.stderr)
        return 2

    errors: list[str] = []
    warnings: list[str] = []
    articles: list[dict] = []
    by_chapter: dict[Path, list[Path]] = {}

    # Guard against any stray .html anywhere under 成品/
    for h in sorted(PUB_ROOT.rglob("*.html")):
        if not args.chapter and not args.section:
            errors.append(f"[FORBIDDEN_HTML] {h.relative_to(REPO_ROOT)}: 发布成品不再保留 .html 文件")
        elif len(h.relative_to(PUB_ROOT).parts) >= 3 and match_scope(h, args.chapter, args.section):
            errors.append(f"[FORBIDDEN_HTML] {h.relative_to(REPO_ROOT)}: 发布成品不再保留 .html 文件")

    for md in mds:
        articles.append(audit_article(md, errors, warnings))
        by_chapter.setdefault(md.parent.parent, []).append(md)

    for chap_dir, chap_mds in sorted(by_chapter.items()):
        audit_chapter_checklist(chap_dir, chap_mds, errors, warnings)

    report = {
        "articles_checked": len(articles),
        "chapters_checked": len(by_chapter),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "summary": {
            "max_vis_len": max(a["max_vis_len"] for a in articles),
            "max_code_len": max(a["max_code_len"] for a in articles),
            "max_table_cols": max(a["max_table_cols"] for a in articles),
            "total_img_refs": sum(a["img_refs"] for a in articles),
        },
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            f"=== 发布成品预发布验收报告 ===\n"
            f"扫描范围：{len(by_chapter)} 章 / {len(articles)} 节 | "
            f"总引图 {report['summary']['total_img_refs']} 张 | "
            f"最长可见行 {report['summary']['max_vis_len']} 字符 | "
            f"最长代码行 {report['summary']['max_code_len']} 字符 | "
            f"最宽表格 {report['summary']['max_table_cols']} 列\n"
            f"硬错误 (ERROR)：{len(errors)} | 提示警告 (WARN)：{len(warnings)}"
        )
        if errors:
            print("\n--- 硬错误 (ERROR) ---")
            for e in errors:
                print("  " + e)
        if warnings:
            print("\n--- 提示警告 (WARN) ---")
            for w in warnings[:40]:
                print("  " + w)
            if len(warnings) > 40:
                print(f"  ...（共 {len(warnings)} 条警告，可用 --json 查看全部）")
        if not errors and (not warnings or not args.strict):
            print("\nRESULT: PASS")
        else:
            print("\nRESULT: FAIL")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
