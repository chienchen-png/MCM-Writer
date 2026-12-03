#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
drawio_fingerprint.py —— L 类母版的查重与目录一致性核对

母版库最容易出的问题不是画得不好，而是**同一套结构被反复新增**：三个母版长得
几乎一样，只是节点文字不同。这种重复会让选型变难，维护成本翻倍。

## 三组签名，以术语为主判据

比对取三组量：

  一、术语签名   节点与连线文字的字符双字组。**这一组是主判据**。原因见下。
  二、结构签名   节点行数、列数、出度入度分布、分支数。
  三、构件签名   容器、套用形状、连线标注、折点、调节箭头等有无出现。

## 为什么以术语为主判据

本类母版按规范**刻意统一**（架构类与关系类只用矩形），形状元素几乎相同；结构
也常相近——「概念关系图」与「逻辑树」都是「一个根分三支再分」的骨架，单看骨架
无法分辨，而两者表达的事情并不相同。

真正区分母版的是**用了哪些术语**：概念关系图用「制度理论、信息不对称、信号传递」，
逻辑树用「研究问题、供给侧因素、需求侧因素」。故术语的重合度最有分辨力。

一个真正重复的母版，其术语、结构与构件三者都会高度重合；而两个表达不同事情的
母版，即使骨架相同，术语也不重叠。据此可把「结构相近但内容不同」与「真重复」分开。

## 同图型的多形态不算重复

同一图型的两个形态本就应当结构相近、术语相近（如模块架构的网格版与中心辐射版），
相似是预期的、允许的。故比对时若两个母版编号相同，直接标为「同图型形态」。

用法：

    python drawio_fingerprint.py --fingerprint        列出签名与相似的对
    python drawio_fingerprint.py --check 新文件.drawio 对比新文件与库内母版
    python drawio_fingerprint.py --audit              核对索引与母版文件是否一致

阈值（仅对**异编号**的母版生效）：

    小于 0.15   三组签名都高度重合，不得新增，应扩展已有的那个
    0.15 至 0.30  较为接近，须逐项比对并在母版库写明差异声明
    大于 0.30   可分，视为合理的新增
"""

from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parent.parent
LOGIC_DIR = (ROOT / "skills" / "research-figures" / "references"
             / "templates" / "logic")
INDEX = ROOT / "skills" / "research-figures" / "references" / "index-logic.md"

REPEAT = 0.15
SUSPECT = 0.30

# 构件签名。布尔量，看有无出现
TOKEN_PATTERNS = {
    "capsule": r"arcSize=50",
    "rhombus": r"rhombus",
    "parallelogram": r"parallelogram",
    "cylinder": r"cylinder",
    "ellipse": r"shape=ellipse",
    "swimlane": r"swimlane",
    "container": r"verticalAlign=top",
    "doubleLine": r"double=1",
    "dashed": r"dashed=1",
    "fillOpacity": r"fillOpacity=",
    "orthogonal": r"orthogonalEdgeStyle",
    "boldEdge": r"strokeWidth=2",
    "labelBg": r"labelBackgroundColor=",
    "boldText": r"fontStyle=1",
    "multiLine": r"<br\s*/?>",
    "rotation": r"rotation=",
    "noArrow": r"endArrow=none",
}

# 计数签名
COUNT_KEYS = ("vertices", "edges", "rows", "cols", "containers", "labeled",
              "maxOut", "maxIn", "branches")


def cell_geo(cell):
    g = cell.find("mxGeometry")
    if g is None or g.get("relative") == "1":
        return None
    try:
        return tuple(float(g.get(k, "0"))
                     for k in ("x", "y", "width", "height"))
    except ValueError:
        return None


def slot_of(name: str) -> str:
    """取文件名里的编号，如 L2.1_分层架构.drawio 得 L2.1。"""
    m = re.match(r"^(L\d+\.\d+)", name)
    return m.group(1) if m else name


def plain_text(value: str) -> str:
    """去掉文字里的标签与符号，只留汉字、字母与数字。"""
    import html as _html
    t = _html.unescape(value or "")
    t = re.sub(r"<[^>]+>", "", t)
    return "".join(ch for ch in t if ch.isalnum())


def terms_of(cells) -> frozenset:
    """取术语签名：全部节点与连线文字的字符双字组集合。

    用双字组而不整词：中文没有空格分词，而母版的文字本就简短，直接取相邻
    两字成组即可捕捉术语的用词习惯，不必引入分词库。西文与数字则整段保留。
    """
    blob = "".join(plain_text(c.get("value", "")) for c in cells)
    grams = set()
    for i in range(len(blob) - 1):
        grams.add(blob[i:i + 2])
    if len(blob) == 1:
        grams.add(blob)
    return frozenset(grams)


def fingerprint(path: Path) -> dict:
    """提取结构签名。"""
    model = ET.parse(path).getroot().find(".//mxGraphModel")
    cells = list(model.iter("mxCell"))

    verts, edges = [], []
    for c in cells:
        st = c.get("style") or ""
        if c.get("vertex") == "1" and not st.startswith("text;"):
            verts.append(c)
        elif c.get("edge") == "1":
            edges.append(c)

    # ---- 图形签名：去重后的横纵坐标数，即行数与列数 ----
    # 坐标按八像素归并，避免一两个像素的差异被当成另起一行一列
    xs, ys = set(), set()
    for c in verts:
        g = cell_geo(c)
        if g is None:
            continue
        xs.add(round(g[0] / 8.0))
        ys.add(round(g[1] / 8.0))

    # ---- 连接签名：出度与入度的分布 ----
    out_deg, in_deg = {}, {}
    for c in verts:
        out_deg[c.get("id")] = 0
        in_deg[c.get("id")] = 0
    for e in edges:
        s, t = e.get("source"), e.get("target")
        if s in out_deg:
            out_deg[s] += 1
        if t in in_deg:
            in_deg[t] += 1

    labeled = sum(1 for e in edges if (e.get("value") or "").strip())
    tokens = set()

    blob = ";".join((c.get("style") or "") for c in cells)
    for name, pattern in TOKEN_PATTERNS.items():
        if re.search(pattern, blob):
            tokens.add(name)

    # 结构性的布尔量：这些从 style 里看不出，须看连线的几何与父子关系
    if labeled:
        tokens.add("labeledEdge")
    if any(e.find(".//Array") is not None for e in edges):
        tokens.add("waypoints")
    if any(e.find(".//mxPoint[@as='targetPoint']") is not None for e in edges):
        tokens.add("moderatorArrow")
    if any(c.get("source") and not c.get("target") for c in edges):
        tokens.add("openEdge")

    parent_of = {c.get("id"): c.get("parent") for c in cells}
    nested2 = False
    for c in verts:
        p = parent_of.get(c.get("id"))
        if p and p not in ("0", "1", None):
            gp = parent_of.get(p)
            if gp and gp not in ("0", "1", None):
                nested2 = True
    if nested2:
        tokens.add("nested2")

    counts = {
        "vertices": len(verts),
        "edges": len(edges),
        "rows": len(ys),
        "cols": len(xs),
        "containers": sum(1 for c in verts
                          if "verticalAlign=top" in (c.get("style") or "")),
        "labeled": labeled,
        "maxOut": max(out_deg.values()) if out_deg else 0,
        "maxIn": max(in_deg.values()) if in_deg else 0,
        "branches": sum(1 for v in out_deg.values() if v >= 2),
    }
    return {"tokens": frozenset(tokens), "counts": counts,
            "terms": terms_of(cells)}


def jaccard(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)


def distance(a: dict, b: dict):
    """返回 (综合距离, 构件距离, 结构距离, 术语距离)，越小越像。

    术语权重最高。理由见文件开头的说明：本类母版的构件与结构都刻意统一，
    能分开两个母版的是它们用了哪些术语。
    """
    token_dist = 1.0 - jaccard(a["tokens"], b["tokens"])
    term_dist = 1.0 - jaccard(a["terms"], b["terms"])

    ca, cb = a["counts"], b["counts"]
    va = [ca[k] for k in COUNT_KEYS]
    vb = [cb[k] for k in COUNT_KEYS]
    num = sum((x - y) ** 2 for x, y in zip(va, vb)) ** 0.5
    den = sum(max(abs(x), abs(y)) for x, y in zip(va, vb)) or 1
    struct_dist = num / den

    total = 0.40 * term_dist + 0.35 * struct_dist + 0.25 * token_dist
    return total, token_dist, struct_dist, term_dist


def verdict(d: float, same_slot: bool) -> str:
    if same_slot:
        return "同图型形态，允许"
    if d < REPEAT:
        return "结构近乎相同，不得新增"
    if d < SUSPECT:
        return "较为接近，须写明差异声明"
    return ""


def list_templates(directory: Path):
    return sorted(directory.glob("*.drawio"))


def print_table(rows):
    head = ("%-42s %4s %4s %4s %4s %5s %6s %5s %5s %5s"
            % ("母版", "节点", "连线", "行", "列", "容器", "带标注",
               "出度", "入度", "分支"))
    print(head)
    print("-" * len(head))
    for name, fp in rows:
        c = fp["counts"]
        print("%-42s %4d %4d %4d %4d %5d %6d %5d %5d %5d"
              % (name, c["vertices"], c["edges"], c["rows"], c["cols"],
                 c["containers"], c["labeled"], c["maxOut"], c["maxIn"],
                 c["branches"]))


def print_pairs(rows, limit=20):
    pairs = []
    for i, (na, fa) in enumerate(rows):
        for nb, fb in rows[i + 1:]:
            d, td, sd, md = distance(fa, fb)
            pairs.append((d, td, sd, md, na, nb,
                          slot_of(na) == slot_of(nb)))
    pairs.sort()

    risky = [p for p in pairs if not p[6] and p[0] < SUSPECT]
    print("\n异图型之间相似的对（综合距离小于 %.2f）" % SUSPECT)
    if not risky:
        print("  无。全部异图型母版三组签名均可分")
    for d, td, sd, md, na, nb, _ in risky[:limit]:
        print("  %.3f  %-34s %-34s %s" % (d, na, nb, verdict(d, False)))
        print("         术语 %.3f  结构 %.3f  构件 %.3f" % (md, sd, td))

    same = sum(1 for p in pairs if p[6])
    print("\n同图型形态的对 %d 对，结构相近属预期，不判重复" % same)
    return len(risky)


def do_fingerprint(directory: Path):
    files = list_templates(directory)
    if not files:
        print("目录内无 .drawio 文件：%s" % directory)
        return 1
    rows = [(p.name, fingerprint(p)) for p in files]
    print("母版目录：%s\n" % directory)
    print_table(rows)
    n = print_pairs(rows)
    print("\n合计 %d 个母版，需关注的对 %d 个" % (len(rows), n))
    return 1 if n else 0


def do_check(directory: Path, target: Path):
    if not target.exists():
        raise SystemExit("文件不存在：%s" % target)
    fp = fingerprint(target)
    files = list_templates(directory)
    if not files:
        print("母版目录为空，无可比对的对象")
        return 0

    print("待检文件：%s" % target.name)
    print("  编号：%s" % slot_of(target.name))
    print("  构件：%s" % ("、".join(sorted(fp["tokens"])) or "无"))
    print("  结构：%s" % "  ".join("%s %s" % (k, fp["counts"][k])
                                  for k in COUNT_KEYS))
    print("  术语数：%d" % len(fp["terms"]))
    print()

    rows = sorted((distance(fp, fingerprint(p))[0], p.name,
                   distance(fp, fingerprint(p))[1],
                   distance(fp, fingerprint(p))[2],
                   distance(fp, fingerprint(p))[3],
                   slot_of(p.name) == slot_of(target.name))
                  for p in files)
    print("最近的五个母版：")
    for d, name, td, sd, md, same in rows[:5]:
        print("  %.3f  %-34s %s" % (d, name, verdict(d, same)))
        print("         术语 %.3f  结构 %.3f  构件 %.3f" % (md, sd, td))

    # 只在异图型之间判重复
    other = [r for r in rows if not r[5]]
    d_min, name_min = (other[0][0], other[0][1]) if other else (1.0, "-")
    print()
    if d_min < REPEAT:
        print("[FAIL] 与异图型的 %s 三组签名都高度重合（%.3f）。"
              "不得新增，应扩展该母版。" % (name_min, d_min))
        return 1
    if d_min < SUSPECT:
        print("[WARN] 与异图型的 %s 较为接近（%.3f）。"
              "须在 spec-logic-masters.md 写明差异声明与不适用边界。"
              % (name_min, d_min))
        return 0
    print("[OK] 与异图型母版可分（最近 %.3f）。" % d_min)
    return 0


def do_audit(directory: Path, index: Path):
    """核对索引登记的模板文件与实际母版是否一致。"""
    files = {p.name for p in list_templates(directory)}
    if not index.exists():
        raise SystemExit("索引不存在：%s" % index)

    text = index.read_text(encoding="utf-8", errors="replace")

    # 按表头名定位「模板路径」一列，不写死列号。列的顺序与个数会随索引设计调整，
    # 写死列号会在调整后静默失效——每一行都被判成「未写文件名」，却仍报「一致」。
    path_col = None
    for line in text.splitlines():
        if "模板路径" not in line:
            continue
        heads = [c.strip() for c in line.strip().strip("|").split("|")]
        if "模板路径" in heads:
            path_col = heads.index("模板路径")
            break
    if path_col is None:
        raise SystemExit("未在索引中找到「模板路径」列：%s" % index)

    listed, n_row = set(), 0
    for line in text.splitlines():
        if not re.match(r"^\|\s*L\d", line):
            continue
        n_row += 1
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) > path_col and cols[path_col].endswith(".drawio"):
            listed.add(cols[path_col])

    print("母版目录：%s，实际文件 %d 个" % (directory, len(files)))
    print("索引：%s，登记图型 %d 个，写出文件名的 %d 个"
          % (index.name, n_row, len(listed)))
    print()

    bad = 0
    miss = sorted(listed - files)
    if miss:
        bad += len(miss)
        print("[FAIL] 索引登记但文件不存在（%d）：" % len(miss))
        for m in miss:
            print("       " + m)

    # 变体文件（带形态后缀）不在索引表里逐一登记，只在母版库中登记，
    # 故不计为「未登记」
    extra = sorted(f for f in files - listed
                   if not re.match(r"^L\d+\.\d+_.+_.+\.drawio$", f))
    if extra:
        print("[WARN] 文件存在但索引未登记（%d）：" % len(extra))
        for e in extra:
            print("       " + e)

    variants = len(files) - len(listed) - len(extra)
    if not miss and not extra:
        print("[OK] 索引的主形态与母版文件一致；另有变体 %d 个（登记在母版库）"
              % max(variants, 0))
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description="L 类母版的结构查重与目录一致性核对",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=LOGIC_DIR,
                    help="母版目录，默认为 references/templates/logic")
    ap.add_argument("--index", type=Path, default=INDEX,
                    help="索引文件，默认为 index-logic.md")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--fingerprint", action="store_true",
                   help="列出各母版签名与结构接近的对")
    g.add_argument("--check", type=Path,
                   help="对比指定文件与库内母版的相似度")
    g.add_argument("--audit", action="store_true",
                   help="核对索引与母版文件是否一致")
    args = ap.parse_args()

    if args.fingerprint:
        return do_fingerprint(args.dir)
    if args.check:
        return do_check(args.dir, args.check)
    return do_audit(args.dir, args.index)


if __name__ == "__main__":
    sys.exit(main())
