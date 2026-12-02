# MicroDuck HD-1910 本地训练环境

版本 **1.0**。在 Apple Silicon Mac 上使用 CPU 运行 MuJoCo 仿真和 RSL-RL PPO。适合开发原创动作、验证任务配置和做短试跑。

## 安装与运行

在终端进入本目录。需要 Git、[uv](https://docs.astral.sh/uv/getting-started/installation/) 和网络连接。安装脚本会获取指定版本的训练源码，并按该版本的锁文件安装 Python 3.12 环境。

```zsh
./setup.zsh
./运行本地训练.command
```

安装完成后，也可以双击「运行本地训练.command」。默认使用左脚支撑、右脚抬高 5 毫米、保持 1 秒的单脚平衡任务，跑 64 个并行环境、5 轮。日志和 PT 检查点保存在 `logs/rsl_rl/`。首轮运行会编译 MuJoCo Warp 的 CPU 内核。

## 开发动作

训练源码以可编辑方式安装。在 `.engine/microduck-replica/software/training/src/mjlab_microduck/tasks/` 新增任务，在同目录的 `__init__.py` 中注册，再用 `.venv/bin/list-envs` 确认任务名。原创任务代码可以提交到独立的训练源码分支，方便审查和迁移到 GPU 训练机。

```zsh
.venv/bin/list-envs
./运行本地训练.command Mjlab-Balance-Flat-MicroDuck-HD1910 --help
```

本地入口支持传入任务名和训练参数。跑自定义任务时请指定并行环境数、训练轮数和日志方式。

```zsh
./运行本地训练.command Mjlab-Balance-Flat-MicroDuck-HD1910 \
  --env.scene.num-envs 64 --agent.max-iterations 5 \
  --agent.logger tensorboard --agent.save-interval 1
```

## 1.0 验收

2026-12-02 在 Apple Silicon Mac 上使用 Python 3.12、mjlab 1.3.0、MuJoCo 3.10.0 和 RSL-RL 5.0.1 完成 7,680 步真实仿真并验证策略权重更新。PT 与导出的 ONNX 在 346 帧仿真观测上的输出最大绝对差为 2.38 × 10⁻⁷。短试跑的完整动作评估为 0/8，本版验收范围为本地训练、检查点和模型导出。

在 LearnRobots 中从空环境运行安装脚本后，以同一训练入口复测，也完成了 7,680 步。

训练源码提交写在 [upstream-revision.txt](upstream-revision.txt)。训练代码、机器人模型和舵机参数的来源及适用许可证见固定版本的上游说明。[源码与资产来源](https://github.com/fanhao375/microduck-replica/blob/6354665bc7fe739e9f3ba436ea563047234231db/software/training/UPSTREAM.md)
