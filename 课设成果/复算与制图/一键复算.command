#!/bin/zsh
# 可在 Finder 中双击。使用已安装的依赖或由 uv 管理的独立环境。
set -eu
cd -- "${0:A:h}"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
if ! command -v typst >/dev/null; then
  print -u2 "未找到 Typst。请按使用说明配置，原有成果未变动。"
  exit 1
fi
if command -v uv >/dev/null; then
  exec uv run --no-project --python 3.13 --with-requirements requirements.txt python rebuild.py --update
fi
if python3 -c 'import reportlab, ezdxf, pymupdf' 2>/dev/null; then
  exec python3 rebuild.py --update
fi
print -u2 "缺少出图依赖。请按使用说明安装 requirements.txt 中的包或使用 uv。"
exit 1
