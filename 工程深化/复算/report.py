"""生成带目录链接的工程报告，保持图纸 A3 实际尺寸与矢量几何。"""

from __future__ import annotations

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf as pdf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCES = HERE / "图件"
NAME = "01 工程比选与构造验证.pdf"
MM = 72 / 25.4


def require(pred, message):
    if not pred:
        raise ValueError(message)


def goto(page, box, dest):
    page.insert_link(
        dict(kind=pdf.LINK_GOTO, **{"from": box}, page=dest, to=pdf.Point(0, 0))
    )


def check(path):
    with pdf.open(path) as f:
        require(len(f) == 36 and len(f.get_toc()) == 35, "目录、分页或附图数量改变")
        dest = {x.get("page") for x in f[1].get_links() if x["kind"] == pdf.LINK_GOTO}
        require(dest == set(range(2, 36)), "目录目标页缺失")
        links = set()
        for n, page in enumerate(f):
            w, h = (210, 297) if n < 32 else (420, 297)
            require(
                max(abs(w * MM - page.rect.width), abs(h * MM - page.rect.height))
                < 0.08,
                f"纸张变更 {n + 1}",
            )
            require(
                not page.rotation and not page.get_text().count("�"),
                f"方向或缺字 {n + 1}",
            )
            if n > 1:
                require(
                    any(x.get("page") == 1 for x in page.get_links()), "缺少目录返回"
                )
            if n >= 32:
                require(f"E-{n - 31:02d}" in page.get_text(), f"图纸顺序 {n}")
            if 2 <= n < 32:
                body = [b for b in page.get_text("blocks") if 51 < b[1] < 750]
                require(
                    body and body[0][1] < 85 and max(b[3] for b in body) < 770,
                    f"正文分页 {n + 1}",
                )
            for x in page.get_links():
                if "uri" in x:
                    links.add(x["uri"])
                else:
                    require(0 <= x["page"] < len(f), "目录链接失效")
        require(len(links) >= 17, "参考链接缺失")
        print(
            f"工程报告 {len(f)} 页，{len(dest)} 个目录跳转，{len(links)} 项外部链接。"
        )


def build():
    with TemporaryDirectory(dir=ROOT) as t:
        tmp = Path(t)
        src = tmp / "正文.pdf"
        opts = []
        fonts = Path.home() / "Library" / "Fonts"
        if fonts.exists():
            opts = ["--font-path", str(fonts)]
        cmd = [
            "typst",
            "compile",
            *opts,
            "--root",
            str(ROOT.parent),
            "工程比选.typ",
            str(src),
        ]
        run = subprocess.run(
            cmd, check=True, cwd=HERE, stderr=subprocess.PIPE, text=True
        )
        if run.stderr:
            raise RuntimeError(run.stderr)
        f = pdf.open(src)
        toc = f.get_toc()
        require(
            len(f) == 32 and [r[2] for r in toc] == list(range(3, 33)), "正文需逐章单页"
        )
        toc.insert(0, [1, "阅读索引", 2])
        for serial in range(1, 5):
            code = f"E-{serial:02d}"
            with pdf.open(SOURCES / (code + ".pdf")) as g:
                require(len(g) == 1 and g.metadata["title"], "图纸或图名缺失")
                f.insert_pdf(g)
                toc.append([1, code + " " + g.metadata["title"], len(f)])
        f.set_toc(toc)
        for k in range(4):
            rect = f[1].search_for(f"E-0{k + 1}")[0]
            goto(f[1], pdf.Rect(65, rect.y0 - 5, 536, rect.y1 + 5), 32 + k)
        for j in range(2, 32):
            goto(f[j], pdf.Rect(61, 20, 232, 53), 1)
        for j in range(32, 36):
            goto(f[j], pdf.Rect(373 * MM, 263 * MM, 412 * MM, 287 * MM), 1)
        goto(f[0], pdf.Rect(54, 55, 546, 243), 1)
        out = tmp / NAME
        f.save(out, garbage=4, deflate=True, no_new_id=True)
        f.close()
        check(out)
        out.replace(ROOT / NAME)


if __name__ == "__main__":
    build()
