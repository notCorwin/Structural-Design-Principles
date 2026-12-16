"""用课程目录的题设或独立包中的题设快照，重建并验证正式成果。"""
import argparse
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

from guide import guide
from project import DOCUMENTS, GUIDE, ROOT, SOURCES, check_archive, release_files, read_data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default = ROOT.parent.parent / ("重建成果-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    parser.add_argument("--out", type=Path, default=default, help="新成果目录，默认在课设成果旁边")
    parser.add_argument("--zip", type=Path, help="另存压缩包并核对内容，目标文件必须尚不存在")
    args = parser.parse_args()
    out = args.out.expanduser().resolve()
    archive = args.zip.expanduser().resolve() if args.zip else None
    if out.exists() or (archive and (archive.exists() or archive == out)):
        parser.error("请指定尚不存在的输出路径，避免覆盖已有成果。")
    if archive and (archive.suffix.lower() != ".zip" or out in archive.parents):
        parser.error("压缩包请指定新成果目录以外的 .zip 路径。")
    if not shutil.which("typst"):
        parser.error("完整重建需要 Typst。仅复算可用 python3 verify.py --numbers。")

    # 在复制前从原始课程目录取数，避免在空目录中误用旧结果。
    from beam import save
    src = out / ROOT.name
    src.mkdir(parents=True)
    for name in SOURCES:
        shutil.copy2(ROOT / name, src / name)
    save(src)
    data = read_data(src)
    (out / GUIDE).write_text(guide(data), encoding="utf-8")

    def run(*cmd):
        subprocess.run(cmd, cwd=src, check=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    run(sys.executable, "drawing.py")
    fonts = Path.home() / "Library" / "Fonts"
    options = ["--font-path", str(fonts)] if fonts.is_dir() else []
    for template, filename in DOCUMENTS.items():
        run("typst", "compile", *options, template, str(out / filename))
    run(sys.executable, "verify.py")
    if archive:
        archive.parent.mkdir(parents=True, exist_ok=True)
        files = release_files(out)
        with ZipFile(archive, "x", compression=ZIP_DEFLATED, compresslevel=9) as z:
            for name, path in sorted(files.items()):
                z.write(path, name)
        count = check_archive(out, archive)
        print(f"压缩包已逐字节核对 {count} 个文件，保存至 {archive}")
    print("正式成果已重建并核对，目录为", out)


if __name__ == "__main__":
    main()
