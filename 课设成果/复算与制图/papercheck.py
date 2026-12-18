"""在最终 PDF 和 DXF 上，以图纸毫米复查平行直线墨边净距。"""

from collections import defaultdict
from itertools import combinations, pairwise
from math import atan2, cos, pi, sin, hypot


def pdf_segments(page):
    """只取有描边的线与矩形。实心箭头、钢筋横断圆点和字形不构成平行图线。"""
    mm = 25.4 / 72
    for index, path in enumerate(page.get_drawings()):
        if "s" not in path["type"]:
            continue
        w = path["width"] * mm
        for item in path["items"]:
            if item[0] == "re":
                box = item[1]
                pairs = pairwise([box.tl, box.tr, box.br, box.bl, box.tl])
            elif item[0] == "l":
                pairs = [item[1:]]
            else:
                continue
            for p, q in pairs:
                yield index, w, (p.x * mm, p.y * mm), (q.x * mm, q.y * mm)


def cad_segments(layout):
    # CAD 纸空间从左下角起算。取 DIMENSION 的匿名块，纳入标注线和尺寸界线。
    def walk(ent, parent=None):
        layer = ent.dxf.layer
        kind = ent.dxftype()
        if kind == "DIMENSION":
            for sub in ent.virtual_entities():
                yield from walk(sub, ent)
            return
        if kind not in ("LINE", "LWPOLYLINE"):
            return
        if parent is not None:
            layer = parent.dxf.layer
        w = ent.dxf.lineweight
        if w < 0:
            w = layout.doc.layers.get(layer).dxf.lineweight
        if w < 0:
            w = 25
        if layer in ("S-DIAG", "S-BAR", "S-MESH", "S-TIES") and w != 35:
            raise ValueError(f"{layout.name} {layer} {w / 100} mm 钢筋线宽错误")
        if kind == "LINE":
            pairs = [(ent.dxf.start, ent.dxf.end)]
        else:
            pts = list(ent.get_points("xyb"))
            if ent.closed:
                pts.append(pts[0])
            pairs = [(l, r) for l, r in pairwise(pts) if not l[2]]
        for p, q in pairs:
            yield (
                (parent or ent).dxf.handle,
                w / 100,
                (float(p[0]), 297 - float(p[1])),
                (float(q[0]), 297 - float(q[1])),
            )

    for ent in layout:
        yield from walk(ent)


def assess(lines):
    """平行直线在轴向有共同长度才比较。0.001 mm 内合并落在同一轴线的线段。"""
    indexes = defaultdict(list)
    n = 0
    for tag, width, (x, y), (u, v) in lines:
        if hypot(u - x, v - y) < 0.001:
            continue
        n += 1
        theta = atan2(v - y, u - x) % pi
        angle = round(theta, 4) if pi - theta > 5.0e-5 else 0
        c, s = cos(angle), sin(angle)
        lo, hi = sorted([x * c + y * s, u * c + v * s])
        indexes[angle].append(((c * (y + v) - s * (x + u)) / 2, lo, hi, width, tag))
    closest = float("inf")
    count = 0
    faults = []
    for angle, items in indexes.items():
        for (h, lo, hi, width, tag), (j, a, b, w, key) in combinations(items, 2):
            if abs(j - h) < 0.001 or min(b, hi) - max(lo, a) < 0.001:
                continue
            count += 1
            gap = abs(j - h) - (width + w) / 2
            if gap < 0.7 - 0.0002:
                faults.append(
                    (
                        round(gap, 4),
                        tag,
                        key,
                        round(angle * 180 / pi, 3),
                        round(h, 3),
                        round(j, 3),
                        round(max(lo, a), 3),
                        round(min(hi, b), 3),
                    )
                )
            closest = min(closest, gap)
    return n, count, closest, sorted(faults)


def check(lines, tag):
    n, k, m, bad = assess(lines)
    if bad or n < 150:
        raise ValueError(f"{tag} 平行线净距复核失败，{len(bad)} 处，{bad[:4]}")
    return f"{tag} {n} 条直线、{k} 对平行投影重叠，最小净距 {m:.3f} mm"


def ink_check(page):
    """查水平和竖排文字的字身核心范围，避免尺寸与引线穿字。斜排文字另看图样。"""
    mm = 25.4 / 72
    edges = list(pdf_segments(page))
    words = []

    def cuts(p, q, box):
        lo, hi = 0, 1
        for x, y, a, b in zip(p, q, box[:2], box[2:]):
            d = y - x
            if abs(d) < 1e-8:
                if x < a or x > b:
                    return False
                continue
            t = (a - x) / d, (b - x) / d
            lo, hi = max(lo, min(t)), min(hi, max(t))
            if lo > hi:
                return False
        return True

    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            if min(abs(i) for i in line["dir"]) > 0.01:
                continue
            for run in line["spans"]:
                label = run["text"].strip()
                if not label:
                    continue
                x, y, u, v = [q * mm for q in run["bbox"]]
                a, b = (0.16, 0.52) if line["dir"][0] else (0.52, 0.16)
                box = (x + a, y + b, u - a, v - b)
                for text, r in words:
                    if min(r[2], box[2]) > max(r[0], box[0]) and min(r[3], box[3]) > max(
                        r[1], box[1]
                    ):
                        raise ValueError(f"文字相叠 {text} / {label}")
                words.append((label, box))
                for tag, w, m, n in edges:
                    if (
                        max(m[0], n[0]) < box[0]
                        or min(m[0], n[0]) > box[2]
                        or max(m[1], n[1]) < box[1]
                        or min(m[1], n[1]) > box[3]
                    ):
                        continue
                    if cuts(m, n, box):
                        raise ValueError(f"图线 {tag} 穿过文字 {label}")
    return len(words)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    import pymupdf
    import ezdxf

    base = Path(sys.argv[1])
    doc = ezdxf.readfile(next(base.glob("04*.dxf")))
    for prefix, sheet in [("04", "S-01 A3"), ("05", "S-02 A3")]:
        with pymupdf.open(next(base.glob(prefix + "*.pdf"))) as f:
            for name, lines in [
                ("PDF", pdf_segments(f[0])),
                ("CAD", cad_segments(doc.layouts.get(sheet))),
            ]:
                n, k, m, bad = assess(lines)
                print(sheet, name, n, k, round(m, 4), len(bad))
                for b in bad[:16]:
                    print(*b)
