#!/usr/bin/env python3
"""
《从大模型到智能体》全库结构、原文库与资料表批量自检脚本（对应 AGENTS.md 第六节）。

检查范围：
  1. Obsidian 双链与章节正文：全库 [[...]] 断链、空标题、`## 资料` 残留、`^bk-`/`^cn2612-` 残留、
     代码围栏闭合、`> **来源**` 双链指向 `资料/官方原文/` 真实文档。
  2. 官方原文库（资料/官方原文/）：篇名与章节目录一致、无空目录、只允许 篇/文件.md、全局文件名唯一、
     顶部保留 `**原文链接**`、禁止收录公众号/知乎平台文章。
  3. 资料表（公众号.md / 其他.md）：声明条数与实际条数一致、
     公众号无空标题且与章节目录一致、跨表 URL 规范去重（长链 __biz+mid+idx、短链路径等）、
     无尾缀与块标识残留。
  4. README.md 相对链接：全部有效无断链。
  5. 可选 --stats 输出全书 20 章统计明细，便于同步 AGENTS.md 第七节与 README.md。

用法示例：
  python3 scripts/audit_repo.py           # 执行全库批量自检
  python3 scripts/audit_repo.py --stats   # 自检并附带全书 20 章统计表
  python3 scripts/audit_repo.py --json    # 输出 JSON 报告
"""
import argparse
import glob
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
BOOK_INDEX = REPO_ROOT / "从大模型到智能体.md"
CHAP_ROOT = REPO_ROOT / "章节"
DATA_ROOT = REPO_ROOT / "资料"
RAW_ROOT = DATA_ROOT / "官方原文"
PUB_ROOT = REPO_ROOT / "成品"
README_PATH = REPO_ROOT / "README.md"


def canonical_url_key(url: str) -> str:
    """Normalize URL per AGENTS.md §4.3 for cross-table deduplication."""
    u = url.strip()
    sp = urlsplit(u)
    host = sp.netloc.lower()
    path = sp.path.rstrip("/")
    if host == "mp.weixin.qq.com":
        qs = parse_qs(sp.query)
        if "__biz" in qs and "mid" in qs and "idx" in qs:
            return f"wx_long:{qs['__biz'][0]}|{qs['mid'][0]}|{qs['idx'][0]}"
        if path.startswith("/s/"):
            return f"wx_short:{path}"
    if host.endswith("zhihu.com"):
        return f"zhihu:{host}{path}"
    return f"other:{host}{path}" + (f"?{sp.query}" if sp.query else "")


def strip_code_fences(lines: list[str]) -> tuple[list[tuple[int, str]], bool]:
    """Return ((line_no, line) outside fenced code blocks, is_balanced) per CommonMark fence length rules."""
    out = []
    fence_char = ""
    fence_len = 0
    for idx, line in enumerate(lines, 1):
        s = line.strip()
        if not fence_char:
            m_open = re.match(r"^(`{3,}|~{3,})", s)
            if m_open:
                fence_char = m_open.group(1)[0]
                fence_len = len(m_open.group(1))
                out.append((idx, "<CODE_BLOCK>"))
                continue
            out.append((idx, line))
        else:
            m_close = re.match(rf"^({re.escape(fence_char)}{{{fence_len},}})\s*$", s)
            if m_close:
                fence_char = ""
                fence_len = 0
    return out, (fence_char == "")


def check_raw_docs(errors: list[str], warnings: list[str]) -> tuple[dict[str, Path], dict]:
    raw_by_stem: dict[str, Path] = {}
    dup_stems: list[str] = []
    raw_files: list[Path] = []

    if not RAW_ROOT.is_dir():
        errors.append("[RAW_DIR] 缺少 `资料/官方原文/` 目录")
        return raw_by_stem, {}

    parts = {p.name for p in CHAP_ROOT.glob("*") if p.is_dir() and not p.name.startswith(".")}
    for dirpath, dirnames, filenames in os.walk(RAW_ROOT):
        p = Path(dirpath)
        rel = p.relative_to(RAW_ROOT)
        depth = len(rel.parts)
        visible_files = [f for f in filenames if not f.startswith(".")]
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        if depth > 0 and not visible_files and not dirnames:
            errors.append(f"[RAW_EMPTY_DIR] 资料/官方原文/{rel}: 空目录")
        if depth == 1 and p.name not in parts:
            errors.append(f"[RAW_PART] 资料/官方原文/{rel}: 篇名与章节目录不一致")
        if depth > 1:
            errors.append(f"[RAW_EXTRA_SUBDIR] 资料/官方原文/{rel}: 篇内不得再建子目录")

        for fn in sorted(visible_files):
            fp = p / fn
            if fp.suffix.lower() != ".md":
                warnings.append(f"[RAW_NON_MD] {fp.relative_to(REPO_ROOT)}: 非 Markdown 文件")
                continue
            if depth == 0:
                errors.append(f"[RAW_NO_PART] {fp.relative_to(REPO_ROOT)}: 请放入对应的篇目录")
            raw_files.append(fp)
            stem = fp.stem
            if stem in raw_by_stem:
                dup_stems.append(stem)
                errors.append(f"[RAW_DUP_NAME] 原文文件名重复 `{stem}`: {raw_by_stem[stem].relative_to(REPO_ROOT)} 与 {fp.relative_to(REPO_ROOT)}")
            else:
                raw_by_stem[stem] = fp

            head = "\n".join(fp.read_text(encoding="utf-8", errors="replace").splitlines()[:15])
            m_link = re.search(r"\*\*原文链接\*\*\s+\[[^\]]+\]\((?:<)?([^)>]+)(?:>)?\)", head)
            if not m_link:
                warnings.append(f"[RAW_NO_LINK] {fp.relative_to(REPO_ROOT)}: 文件顶部未找到 `**原文链接**`")
            else:
                url = m_link.group(1)
                if "mp.weixin.qq.com" in url or "zhihu.com" in url:
                    errors.append(f"[RAW_PLATFORM_DOC] {fp.relative_to(REPO_ROOT)}: 原文库禁止收录公众号/知乎文章 ({url})")

    return raw_by_stem, {"total_raw_docs": len(raw_files), "dup_names": len(dup_stems)}


def check_chapters_and_links(raw_by_stem: dict[str, Path], errors: list[str], warnings: list[str]) -> dict:
    # Build global vault stem & relative-path index (excluding .git/.obsidian/.agents)
    vault_targets: dict[str, list[Path]] = {}
    for base in (CHAP_ROOT, DATA_ROOT):
        for fp in base.rglob("*.md"):
            vault_targets.setdefault(fp.stem, []).append(fp)
            rel_no_ext = fp.relative_to(REPO_ROOT).with_suffix("").as_posix()
            vault_targets.setdefault(rel_no_ext, []).append(fp)
    if BOOK_INDEX.is_file():
        vault_targets.setdefault(BOOK_INDEX.stem, []).append(BOOK_INDEX)

    chap_files = sorted(CHAP_ROOT.rglob("*.md"))
    index_files = [f for f in chap_files if f.name.endswith("章节目录.md")]
    section_files = [f for f in chap_files if not f.name.endswith("章节目录.md")]

    total_lines = 0
    total_excerpts = 0
    total_supplements = 0
    cited_raw_stems: set[str] = set()
    per_chap: dict[str, dict] = {}

    check_targets = ([BOOK_INDEX] if BOOK_INDEX.is_file() else []) + chap_files
    for fp in check_targets:
        rel = fp.relative_to(REPO_ROOT)
        lines = fp.read_text(encoding="utf-8").splitlines()
        is_section = fp in section_files

        if is_section:
            total_lines += len(lines)
            chap_name = fp.parent.name
            st = per_chap.setdefault(chap_name, {"sections": 0, "lines": 0, "excerpts": 0, "supplements": 0})
            st["sections"] += 1
            st["lines"] += len(lines)

        outside, fence_balanced = strip_code_fences(lines)
        if not fence_balanced:
            errors.append(f"[FENCE_UNCLOSED] {rel}: 代码围栏未闭合")

        # Check empty headings & forbidden residuals & wikilinks
        for idx_pos, (lineno, line) in enumerate(outside):
            s = line.strip()
            if re.search(r"\^(?:bk|cn2612)-", s):
                errors.append(f"[RESIDUAL_ID] {rel}:L{lineno}: 残留块标识")
            if is_section and s == "## 资料":
                errors.append(f"[CHAP_REFS_BLOCK] {rel}:L{lineno}: 章节正文不得含 `## 资料` 区块")

            # Wikilink validation (ignore literal inline code spans `...`)
            s_no_code = re.sub(r"`[^`]+`", "", s)
            for m in re.finditer(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]", s_no_code):
                target = m.group(1).strip()
                if target not in vault_targets:
                    errors.append(f"[BROKEN_WIKILINK] {rel}:L{lineno}: 找不到双链目标 `[[{target}]]`")
                elif target in raw_by_stem:
                    cited_raw_stems.add(target)

            if is_section and s.startswith("> **来源**"):
                total_excerpts += 1
                per_chap[fp.parent.name]["excerpts"] += 1
                # Primary source link(s) appear before any parenthetical cross-chapter note (outside [[...]])
                primary_part = re.split(r"（(?![^\[]*\]\])", s, maxsplit=1)[0]
                links = re.findall(r"\[\[([^\]|#]+)", primary_part)
                if not links:
                    errors.append(f"[SOURCE_NO_LINK] {rel}:L{lineno}: `> **来源**` 缺少双链")
                for lk in links:
                    if lk not in raw_by_stem:
                        errors.append(f"[SOURCE_NOT_RAW] {rel}:L{lineno}: 来源双链 `[[{lk}]]` 未指向 `资料/官方原文/`")
            if is_section and s.startswith("> **知识补充**"):
                total_supplements += 1
                per_chap[fp.parent.name]["supplements"] += 1

            # Empty heading check (heading immediately followed by same-or-higher heading or EOF)
            m_h = re.match(r"^(#{2,6})\s+(.+)$", s)
            if m_h and is_section:
                cur_lvl = len(m_h.group(1))
                # find next non-empty line outside code
                nxt_line = None
                for _, nl in outside[idx_pos + 1 :]:
                    if nl.strip():
                        nxt_line = nl.strip()
                        break
                if nxt_line is None:
                    errors.append(f"[EMPTY_HEADING] {rel}:L{lineno}: 文末空标题 `{s}`")
                else:
                    m_nh = re.match(r"^(#{2,6})\s+", nxt_line)
                    if m_nh and len(m_nh.group(1)) <= cur_lvl:
                        errors.append(f"[EMPTY_HEADING] {rel}:L{lineno}: 空标题 `{s}`")

    uncited_raw = sorted(set(raw_by_stem.keys()) - cited_raw_stems)
    return {
        "chapters": len(index_files),
        "sections": len(section_files),
        "total_lines": total_lines,
        "total_excerpts": total_excerpts,
        "total_supplements": total_supplements,
        "cited_raw_docs": len(cited_raw_stems),
        "uncited_raw_docs": uncited_raw,
        "per_chapter": per_chap,
    }


def check_link_tables(errors: list[str], warnings: list[str]) -> dict:
    wx_path = DATA_ROOT / "公众号.md"
    other_path = DATA_ROOT / "其他.md"

    # Build valid part/chapter/section sets from 章节/
    valid_parts = {p.name for p in CHAP_ROOT.iterdir() if p.is_dir() and not p.name.startswith(".")}
    valid_chapters: set[str] = set()
    valid_sections: set[str] = set()
    for p in CHAP_ROOT.iterdir():
        if not p.is_dir() or p.name.startswith("."):
            continue
        for c in p.iterdir():
            if not c.is_dir() or c.name.startswith("."):
                continue
            valid_chapters.add(c.name)
            for s in c.glob("*.md"):
                if not s.name.endswith("章节目录.md"):
                    valid_sections.add(s.stem)

    seen_urls: dict[str, tuple[str, int, str]] = {}
    counts = {}

    def scan_table(path: Path, key_name: str, check_declared: bool, flat_only: bool = False, check_headings: bool = False):
        if not path.is_file():
            errors.append(f"[TABLE_MISSING] 缺少 {path.relative_to(REPO_ROOT)}")
            return
        rel = path.relative_to(REPO_ROOT)
        lines = path.read_text(encoding="utf-8").splitlines()
        bullet_cnt = 0
        declared = None

        # Track empty headings in structured tables
        last_heading: tuple[int, int, str] | None = None
        heading_has_content = True

        for i, line in enumerate(lines, 1):
            s = line.strip()
            if re.search(r"\^(?:bk|cn2612)-", s):
                errors.append(f"[TABLE_RESIDUAL_ID] {rel}:L{i}: 残留块标识")
            if check_declared and declared is None:
                m_dec = re.search(r"共\s*(\d+)\s*条", s)
                if m_dec:
                    declared = int(m_dec.group(1))
            if s.startswith("##"):
                if flat_only:
                    errors.append(f"[ZHIHU_NOT_FLAT] {rel}:L{i}: 知乎表禁止设子标题 `{s}`")
                lvl = len(re.match(r"^(#+)", s).group(1))
                htitle = s[lvl:].strip()
                if check_headings:
                    if last_heading and not heading_has_content and lvl <= last_heading[1]:
                        errors.append(f"[TABLE_EMPTY_HEADING] {rel}:L{last_heading[0]}: 空标题 `{last_heading[2]}`")
                    last_heading = (i, lvl, htitle)
                    heading_has_content = False
                    if lvl == 2 and htitle not in valid_parts:
                        errors.append(f"[WX_BAD_PART] {rel}:L{i}: 篇名与章节目录不一致 `{htitle}`")
                    elif lvl == 3 and htitle not in valid_chapters:
                        errors.append(f"[WX_BAD_CHAP] {rel}:L{i}: 章名与章节目录不一致 `{htitle}`")
                    elif lvl == 4 and htitle not in valid_sections:
                        errors.append(f"[WX_BAD_SEC] {rel}:L{i}: 小节名与章节目录不一致 `{htitle}`")
                continue

            if s.startswith("- "):
                bullet_cnt += 1
                heading_has_content = True
                urls = re.findall(r"\]\((?:<)?(https?://[^)>]+)(?:>)?\)", s)
                if not urls:
                    errors.append(f"[TABLE_NO_URL] {rel}:L{i}: 列表项缺少完整 URL")
                line_keys: set[str] = set()
                for u in urls:
                    ck = canonical_url_key(u)
                    if ck in line_keys:
                        # Multiple share URLs merged on the same bullet line are allowed per AGENTS.md §4.3
                        continue
                    line_keys.add(ck)
                    if ck in seen_urls:
                        prev_file, prev_line, _ = seen_urls[ck]
                        errors.append(f"[DUP_URL] {rel}:L{i} 与 {prev_file}:L{prev_line} 重复收录 ({ck})")
                    else:
                        seen_urls[ck] = (str(rel), i, u)

        if check_headings and last_heading and not heading_has_content:
            errors.append(f"[TABLE_EMPTY_HEADING] {rel}:L{last_heading[0]}: 文末空标题 `{last_heading[2]}`")

        if check_declared and declared is not None and declared != bullet_cnt:
            errors.append(f"[TABLE_COUNT] {rel}: 声明 {declared} 条 != 实际 {bullet_cnt} 条")
        counts[key_name] = bullet_cnt

    scan_table(wx_path, "wechat", check_declared=True, check_headings=True)
    scan_table(other_path, "other", check_declared=False)
    return counts


def check_readme(errors: list[str]) -> dict:
    if not README_PATH.is_file():
        errors.append("[README_MISSING] 缺少 README.md")
        return {"links": 0, "broken": 0}
    txt = README_PATH.read_text(encoding="utf-8")
    links = re.findall(r"\]\((?:<)?(\./[^)>#]+)(?:>)?\)", txt)
    broken = 0
    for l in links:
        if not (REPO_ROOT / l).exists():
            broken += 1
            errors.append(f"[README_LINK] README.md 断链 `{l}`")
    return {"links": len(links), "broken": broken}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stats", action="store_true", help="输出全书 20 章详细统计表")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式报告")
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    raw_by_stem, raw_stats = check_raw_docs(errors, warnings)
    chap_stats = check_chapters_and_links(raw_by_stem, errors, warnings)
    table_stats = check_link_tables(errors, warnings)
    readme_stats = check_readme(errors)

    pub_mds = sorted(glob.glob(str(PUB_ROOT / "*" / "*" / "*" / "微信公众号.md")))

    report = {
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "chapters": chap_stats["chapters"],
            "sections": chap_stats["sections"],
            "manuscript_lines": chap_stats["total_lines"],
            "official_excerpts": chap_stats["total_excerpts"],
            "knowledge_supplements": chap_stats["total_supplements"],
            "raw_docs_total": raw_stats.get("total_raw_docs", 0),
            "raw_docs_cited": chap_stats["cited_raw_docs"],
            "raw_docs_uncited": chap_stats["uncited_raw_docs"],
            "link_tables": table_stats,
            "published_sections": len(pub_mds),
            "readme_links": readme_stats["links"],
        },
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        st = report["stats"]
        print(
            f"=== 全库结构与资料批量自检报告 ===\n"
            f"书稿正文：{st['chapters']} 章 / {st['sections']} 节 | {st['manuscript_lines']:,} 行 | "
            f"{st['official_excerpts']:,} 官方摘录块 | {st['knowledge_supplements']} 知识补充块\n"
            f"官方原文：{st['raw_docs_cited']}/{st['raw_docs_total']} 篇已在章节引用"
            + (f"（未引用：{', '.join(st['raw_docs_uncited'])}）" if st["raw_docs_uncited"] else "")
            + "\n"
            f"资料索引：公众号 {table_stats.get('wechat', 0)} 条 | "
            f"其他 {table_stats.get('other', 0)} 条\n"
            f"成品：{st['published_sections']} 节主稿 | README 相对链接 {st['readme_links']} 条\n"
            f"硬错误 (ERROR)：{len(errors)} | 提示警告 (WARN)：{len(warnings)}"
        )
        if errors:
            print("\n--- 硬错误 (ERROR) ---")
            for e in errors:
                print("  " + e)
        if warnings:
            print("\n--- 提示警告 (WARN) ---")
            for w in warnings[:30]:
                print("  " + w)
            if len(warnings) > 30:
                print(f"  ...（共 {len(warnings)} 条警告）")
        if args.stats:
            print("\n--- 各章正文统计 ---")
            print(f"{'章名':<42} {'节数':>4} {'行数':>7} {'摘录':>5} {'补充':>4}")
            for cname, cs in sorted(chap_stats["per_chapter"].items()):
                print(f"{cname:<42} {cs['sections']:>4} {cs['lines']:>7} {cs['excerpts']:>5} {cs['supplements']:>4}")
        print("\nRESULT:", "PASS" if not errors else "FAIL")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
