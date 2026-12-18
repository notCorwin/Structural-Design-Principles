"""编译复核册并验证页面、书签、内部链接和关键数值。"""

import subprocess
import tempfile
from pathlib import Path

import pymupdf as pdf
from sources import HERE, ROOT, E, need, obj

NAME = "02 独立复核与试验计划.pdf"


def check(target):
    with pdf.open(target) as f:
        need(len(f) == 13, "复核册分页")
        need([r[2] for r in f.get_toc()] == list(range(2, 14)), "复核册书签")
        dest = {x["page"] for x in f[0].get_links() if "page" in x}
        need(dest == set(range(1, 13)), "复核目录")
        for i, page in enumerate(f):
            s = page.get_text()
            need(
                "�" not in s
                and not page.rotation
                and abs(page.rect.width - 595.276) < 0.1
                and abs(page.rect.height - 841.89) < 0.1,
                i,
            )
            if i > 0:
                need(any(q.get("page") == 0 for q in page.get_links()), "复核册页眉")
            for block in page.get_text("blocks"):
                need(block[0] > 45 and block[2] < 555 and block[3] < 826, "复核册越界")
        for r in obj(HERE / "端区空间复核.json")["test"]:
            if r["case"] in ("九成模", "标准空孔", "标准半模", "九成局部"):
                need(f"{r['peak']:.3f}" in f[7].get_text(), r["case"])
        results = obj(HERE / "复核数据.json")["full"]
        for name in ["环浆完整", "入口空段", "中部空段"]:
            need(
                f"{results['details'][name]['peak']:.3f}" in f[9].get_text(),
                "分材工况 " + name,
            )
        need(str(results["plans"][-1]["total"]) in f[10].get_text(), "盲测计划")
        print("复核册 13 页，目录及实测计划已检查。")


def main():
    with tempfile.TemporaryDirectory(dir=E) as tmp:
        out = Path(tmp) / "proof.pdf"
        local = Path.home() / "Library" / "Fonts"
        fonts = ["--font-path", str(local)] if local.exists() else []
        r = subprocess.run(
            ["typst", "compile", *fonts, "--root", str(ROOT), "复核.typ", str(out)],
            cwd=HERE,
            check=True,
            capture_output=True,
            text=True,
        )
        if r.stderr:
            raise ValueError(r.stderr)
        target = Path(tmp) / NAME
        with pdf.open(out) as f:
            for i in range(1, len(f)):
                f[i].insert_link(
                    {
                        "kind": pdf.LINK_GOTO,
                        "from": pdf.Rect(62, 14, 527, 52),
                        "page": 0,
                        "to": pdf.Point(0, 0),
                    }
                )
            f.save(target, deflate=True, garbage=4, no_new_id=True)
        check(target)
        target.replace(E / NAME)


if __name__ == "__main__":
    main()
