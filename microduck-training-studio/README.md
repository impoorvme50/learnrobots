# MicroDuck Training Studio · Google Colab

在 Mac 上用网页工作台选择 Colab GPU、提交 HD1910 训练任务，并查看训练曲线、日志、回放和模型导出。

## 启动

需要 Python 3.12。要使用 Colab，在终端安装并授权官方 CLI：

```sh
uv tool install google-colab-cli
colab usage
```

双击 [启动训练工作台.command](启动训练工作台.command)，或在本目录执行：

```sh
./启动训练工作台.command
```

浏览器打开 [本机工作台](http://127.0.0.1:8093/)。在「计算环境 → Google Colab」选好 GPU 并连接，回到「新建训练」提交任务。首次连接会在 Colab 运行时安装锁定的训练依赖。用完先导出成果，再在「计算环境」释放 GPU。

顶部默认有 **Colab 1**、**Colab 2** 两个运行时入口。点击「新增 Colab 运行时」可添加入口，再选择 GPU。各运行时可以同时训练并分别保存检查点。顶部显示账号余额、当前总消耗速度和预计余额可用时间。真实训练详情的「计算资源」会按实际采样提供并行环境建议。

工作台也可直接以本机演示模式体验。完整操作见[工作台文档](software/training-studio/README.md)。Apple Silicon 上的 CPU 训练见 [MicroDuck 本地训练环境](../microduck-training/README.md)。

## 来源与验收

工作台、共享前端库及三维预览资源取自 [MicroDuck Replica 工作台的 Colab 版本](https://github.com/impoorvme50/microduck-replica/commit/d51b3670a81bf8064265d5acc81148244ad10483)。Colab 启动程序按代码内固定版本获取训练引擎。源码、文档、模型和前端库各自的署名与许可见[工作台许可说明](software/training-studio/NOTICE.md)。

2026-12-02 在 Colab Tesla T4 上从工作台提交 HD1910 平地行走短试跑，完成 64 个环境、5 轮、7,680 次采样，验证了 PT 检查点、250 帧回放和 ONNX 导出。
