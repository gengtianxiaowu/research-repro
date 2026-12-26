# G2 · 环境与最小验证

## 先找实际入口

- 找到目标提交的 README、锁文件、配置继承、数据布局、模型权重来源、运行入口和输出位置。检查安装脚本、扩展编译、远程代码加载、反序列化与自动下载。仅用可信来源，下载前核对权限、空间和可用校验值。
- 复用已验证的项目环境。需要隔离时按项目选 venv、conda 或已有容器。避免覆盖全局环境或直接更换系统驱动。先读版本约束，尤其是 Python、torch、torchvision 和编译扩展。按项目版本查 [PyTorch 安装指引](https://pytorch.org/get-started/locally/) 或[历史版本](https://pytorch.org/get-started/previous-versions/)。
- 先用目标解释器执行 `python -m pip --version` 与 `python -m pip check`（使用 pip 时）。在本地核对解释器位置，分享报告时隐去用户目录。环境导出可能带本地路径、私有源或凭证，分享前检查。

## 环境自检

从目标工作目录运行 [repro_doctor.py](../scripts/repro_doctor.py)。将下面的 SKILL_DIR 替换为含 SKILL.md 的目录。

```text
python "SKILL_DIR/scripts/repro_doctor.py" --json
python "SKILL_DIR/scripts/repro_doctor.py" --probe-torch --json
python "SKILL_DIR/scripts/repro_doctor.py" --require-cuda
```

默认只看包元数据、PATH、内存和工作盘。包为 null 表示未查到该发行包，工具为 false 表示在 PATH 中没找到。安装记录不能保证可导入。主动探测会在当前 Python 的子进程导入 torch，最多等待 30 秒，返回可见 GPU 的总显存。可用性检查未执行实际模型计算。

- 默认摘要正常退出为 0。主动探测失败为 1，未安装 torch 也会得到可读的原因。CPU 环境成功导入时 `--probe-torch` 返回 0，`--require-cuda` 另要求 CUDA 可用。
- 显存上限、当前空闲显存、模型峰值分开记录。CPU 或其他加速后端能否工作取决于项目。脚本只主动检查 PyTorch 的 CUDA 接口。
- 导入异常只展示类型。本地检查原始错误，核实动态库、版本组合与工作区是否有同名模块。驱动支持的 CUDA、PyTorch 构建版本、编译扩展所用 Toolkit 分开看。
- Windows 下先核对命令实际调用的 python。路径含空格用引号。发现编码或扩展构建问题后才在短路径副本验证。若仓库仅支持 Linux，再评估现有 WSL 或容器的设备访问和文件挂载。

## 选择最小验证

| 条件 | 验证 | 记录 |
|---|---|---|
| 有可信权重和样本 | 用仓库提供的最小命令跑一个样本，打开或解析产物 | 权重版本、输入输出、耗时、保存路径 |
| 只有训练入口 | 读取一个 batch，走前向和损失，必要时再试一步更新 | shape、数值范围、损失项、梯度 |
| 数据或权重未到位 | 静态追调用，获准时用构造张量做接口测试 | 明确缺失项和替代物 |
| 已有结果 | 读取生效配置和日志，检查样本是否对应本次运行 | 输出时间、运行 ID、评估入口 |

只打印帮助、进程返回 0、存在旧文件，都不足以证明推理成功。检测新输出能否读回、维度和数值是否合理、是否错用了缓存。卡住时保留首个有意义的错误，先定位发生在导入、数据、权重加载、前向还是保存。
