"""重算、排版、整套核验后再发布，失败时保留原成果。"""

import argparse
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, is_zipfile

from guide import audit_record, guide
from project import (
    AUDIT,
    BOOK,
    DOCUMENTS,
    GUIDE,
    ROOT,
    SOURCES,
    TASK,
    assignment,
    check_archive,
    read_data,
    release_files,
    select,
)


def run(src, *cmd):
    subprocess.run(cmd, cwd=src, check=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


def build(out, archive=None):
    from beam import save

    src = out / ROOT.name
    src.mkdir(parents=True)
    for name in SOURCES:
        shutil.copy2(ROOT / name, src / name)
    save(src)
    data = read_data(src)
    run(src, sys.executable, "drawing.py")
    fonts = Path.home() / "Library" / "Fonts"
    options = ["--font-path", str(fonts)] if fonts.is_dir() else []
    for template, filename in DOCUMENTS.items():
        run(src, "typst", "compile", *options, template, str(out / filename))
    (out / GUIDE).write_text(guide(data, out / BOOK), encoding="utf-8")
    run(src, sys.executable, "-m", "unittest", "-q", "test_auto")
    run(src, sys.executable, "verify.py")
    if archive:
        archive.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(archive, "x", compression=ZIP_DEFLATED, compresslevel=9) as z:
            for name, path in sorted(release_files(out).items()):
                z.write(path, name)
        count = check_archive(out, archive)
        print(f"压缩包与正式成果逐字节核对通过，共 {count} 个文件。")


def replace_bytes(path, content):
    """临时文件与目标同目录，读者不会读到半份 PDF 或 ZIP。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=".prepare-", delete=False) as handle:
        temp = Path(handle.name)
        handle.write(content)
    try:
        temp.chmod(0o644)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def publish(stage, package, target, archive, extra=None):
    files = release_files(stage)
    updates = {
        target / file.relative_to(stage): file for file in files.values() if file.name not in SOURCES
    }
    updates[archive] = package
    if extra:
        updates.update(extra)
    # 只替换生成文件。原始题设、程序、排版源文件和其他个人文件一律保留。
    backup = {}
    try:
        for path, file in updates.items():
            content = file.read_bytes()
            previous = path.read_bytes() if path.exists() else None
            if previous != content:
                backup[path] = previous
                replace_bytes(path, content)
        check_archive(target, archive)
        read_data(target / ROOT.name)
    except BaseException:
        for path, previous in reversed(list(backup.items())):
            if previous is None:
                path.unlink(missing_ok=True)
            else:
                replace_bytes(path, previous)
        raise


def update():
    target = ROOT.parent
    info = select(assignment())[0]
    name = f"{info['name']}-{info['student']}-{info['subject']}B.zip"
    if Path(name).name != name:
        raise ValueError("姓名、学号或课程名含路径分隔符")
    archive = target.parent / name
    if archive.exists():
        if not is_zipfile(archive):
            raise ValueError(f"同名文件并非本项目压缩包，已保留 {archive}")
        with ZipFile(archive) as z:
            if f"课设成果/{ROOT.name}/beam.py" not in z.namelist():
                raise ValueError(f"同名压缩包与课程项目不符，已保留 {archive}")
    with TemporaryDirectory(prefix="tbeam-build-") as work:
        stage, package = Path(work) / "课设成果", Path(work) / name
        build(stage, package)
        # 如计算期间输入或源文件又发生了变化，避免用旧内容覆盖新成果。
        staged_data = read_data(stage / ROOT.name)
        if any(
            (ROOT / name).read_bytes() != (stage / ROOT.name / name).read_bytes() for name in SOURCES
        ):
            raise ValueError("生成期间源文件发生变化，请重新执行复算")
        extra = {}
        course_dir = target.parent
        if (course_dir / "AGENTS.md").is_file() and (course_dir / TASK).is_file():
            audit_stage = Path(work) / AUDIT
            audit_stage.write_text(
                audit_record(staged_data, stage / ROOT.name, stage / BOOK), encoding="utf-8"
            )
            extra[course_dir / AUDIT] = audit_stage
        publish(stage, package, target, archive, extra=extra)
    print("正式成果已更新", target)
    print("同步更新压缩包", archive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--update", action="store_true", help="核验通过后更新当前正式成果及同名压缩包")
    mode.add_argument("--out", type=Path, help="另建新成果目录，默认在课设成果旁边")
    parser.add_argument("--zip", type=Path, help="另存至新的 ZIP 路径")
    args = parser.parse_args()
    if not shutil.which("typst"):
        parser.error("完整重建需要 Typst。仅核对数值可运行 python3 verify.py --numbers。")
    if args.update:
        if args.zip:
            parser.error("--update 自动确定正式包名称，请勿同时指定 --zip")
        update()
        return
    default = ROOT.parent.parent / ("重建成果-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    out = (args.out or default).expanduser().resolve()
    archive = args.zip.expanduser().resolve() if args.zip else None
    if out.exists() or (archive and (archive.exists() or archive == out)):
        parser.error("另存时请指定新路径。更新正式版请用 --update。")
    if archive and (archive.suffix.lower() != ".zip" or out in archive.parents):
        parser.error("压缩包请指定新成果目录以外的 .zip 路径。")
    build(out, archive)
    print("整套成果已另存并核对", out)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"复算停止，未发布新成果。{error}")
