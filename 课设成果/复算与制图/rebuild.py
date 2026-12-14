"""在新的目录内由源文件重建并核对全套 PDF、DXF、图表，不覆盖已有成果。"""
from datetime import datetime
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys

def main():
    here=Path(__file__).resolve().parent
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=here.parent.parent/('重建成果-'+datetime.now().strftime('%Y%m%d-%H%M%S')),
                   help='新的输出文件夹路径，默认为与课设成果并列的带日期目录')
    args=p.parse_args()
    out=args.out.expanduser().resolve()
    if out.exists():
        p.error('本工具只向新目录写入。请指定尚不存在的输出路径。')
    if not shutil.which('typst'):
        p.error('重建计算书和评分表需要可在终端运行的 Typst。仅复算可用 python3 verify.py --numbers。')
    src=out/here.name
    src.mkdir(parents=True)
    for file in here.iterdir():
        if file.suffix in ('.py','.typ') or file.name=='requirements.txt':
            shutil.copy2(file,src/file.name)
    for f in here.parent.glob('00*.md'):
        shutil.copy2(f,out/f.name)
    def run(*cmd):
        subprocess.run(cmd,cwd=src,check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    run(sys.executable,'beam.py')
    run(sys.executable,'drawing.py')
    fonts=Path.home()/'Library'/'Fonts'
    options=['--font-path',str(fonts)] if fonts.is_dir() else []
    for t,f in [('01-评分表.typ','01 课程设计评分表.pdf'),('02-计算书.typ','02 设计计算书（手写参考稿）.pdf')]:
        run('typst','compile',*options,t,str(out/f))
    run(sys.executable,'verify.py')
    print('已复建并核对，输出目录为',out)

if __name__=='__main__':
    main()
