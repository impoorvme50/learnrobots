#!/bin/zsh
set -eu

cd -- "${0:A:h}"
if [[ ! -x .venv/bin/train ]]; then
  print -u2 '找不到训练环境。请在终端先执行 ./setup.zsh。'
  exit 1
fi

if (( $# == 0 )); then
  set -- Mjlab-Balance-Flat-MicroDuck-HD1910 \
    --env.scene.num-envs 64 --agent.max-iterations 5 \
    --agent.logger tensorboard --agent.save-interval 1 \
    --agent.run-name mac_cpu_smoke \
    --env.commands.twist.support-side left \
    --env.commands.twist.lift-height-m 0.005 \
    --env.commands.twist.hold-seconds 1
fi

export CUDA_VISIBLE_DEVICES=''
export MUJOCO_GL=disable
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
export PYTHONUNBUFFERED=1
exec .venv/bin/train "$@"
