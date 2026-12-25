# 小小白 MuJoCo 实测质量模型

本目录提供机器人模型、网格资源和 macOS 启动脚本。用于模型查看和后续仿真开发，尚未接入站立或行走策略。

## 来源与修改

模型来源：https://github.com/AI-FanGe/A-MicroRobot-that-can-Rollerskate

保留原项目许可证，见 LICENSE。当前版本根据实机分组称重修改了质量，并按各组原比例同步缩放惯量；重心保持原值。这是初步近似，未完成重心或惯量实测标定。

| 部位 | 质量 g |
| --- | ---: |
| 左手臂 | 97.1 |
| 右手臂 | 100.2 |
| 左腿 | 237.7 |
| 右腿 | 233.6 |
| 头部 | 139.0 |
| 躯干 | 400.0（暂定） |
| 总计 | 1207.6 |

腿部沿用原 XML 的刚体分组。详细参数变更见 models/xiaoxiaobai_measured_mass_v1/mass_changes.json。

## macOS 安装与运行

已验证环境为 Python 3.12.7、MuJoCo 4.1.0。进入本目录后执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
zsh start_robot.command
```

运行后可按空格暂停或继续。没有控制策略时机器人可能倒下。

不要单独移动 XML；scene.xml、robot.xml 与 assets_outputmodel 必须保持目录关系。

## 其他系统查看模型

创建 Python 虚拟环境、安装 requirements.txt 后，在本目录执行：

```bash
python -m mujoco.viewer --mjcf=models/xiaoxiaobai_measured_mass_v1/scene.xml
```

## 验证范围

模型已经在原本的本机环境中编译加载，总质量为 1.2076 kg。用户已确认窗口能显示机器人；未验证全新环境安装、策略控制或训练效果。

.venv 不随仓库分发，各电脑应自行创建。此文件夹不包含强化学习训练工程。

## SOP 和策略检查

操作顺序、每步 AI 提示词和仓库清单见 docs 内的 Word 文档。策略文件来自上方作者仓库的 xiaoxiaobai/src/agents/walk_low_battery_1.onnx。

macOS 下执行以下命令。默认暂停，空格运行，W 加速至 0.20 m/s，X 将运动命令归零，R 重置。

```bash
./.venv/bin/mjpython run_policy_bam_walk_v2.py
```

延迟对照的结果记在 SOP 中。窗口脚本使用无额外延迟的 BAM 基准。
