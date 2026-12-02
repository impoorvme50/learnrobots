#!/bin/zsh
set -eu

cd -- "${0:A:h}"
if ! command -v uv >/dev/null; then
  print -u2 '找不到 uv。请先在终端安装 uv，再执行 ./setup.zsh。'
  exit 1
fi

engine="$PWD/.engine/microduck-replica"
revision=$(<upstream-revision.txt)
if [[ ! -d "$engine/.git" ]]; then
  mkdir -p "$PWD/.engine"
  git clone --depth 1 --filter=blob:none --no-checkout \
    https://github.com/fanhao375/microduck-replica.git "$engine"
  git -C "$engine" sparse-checkout set software/training
fi

if ! git -C "$engine" cat-file -e "$revision^{commit}" 2>/dev/null; then
  git -C "$engine" fetch --depth 1 origin "$revision"
fi
git -C "$engine" checkout --detach "$revision"

UV_PROJECT_ENVIRONMENT="$PWD/.venv" uv sync \
  --project "$engine/software/training" --locked --python 3.12

print '安装完成。执行 ./运行本地训练.command 开始短试跑。'
