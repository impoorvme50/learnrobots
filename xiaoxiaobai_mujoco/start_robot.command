#!/bin/zsh
TASK_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$TASK_DIR" || exit 1
"$TASK_DIR/.venv/bin/python" -m mujoco.viewer --mjcf="$TASK_DIR/models/xiaoxiaobai_measured_mass_v1/scene.xml"
