#!/bin/zsh
set -eu

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
cd -- "${0:A:h}/software/training-studio"

if ! command -v python3.12 >/dev/null; then
  print -u2 '找不到 Python 3.12。请安装 Python 3.12 后重新启动。'
  exit 1
fi

exec python3.12 run.py --demo --colab --open "$@"
