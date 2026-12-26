# 第一周 · 用一段轨迹学会做对照

只需 Python 3.9 或更新版本。使用合成的单点运动数据，先练习怎样隔离历史与未来、记录命令和复算误差。无需下载数据、安装深度学习框架或使用显卡。

## 先预测再验证

从含 `SKILL.md` 的技能目录运行以下命令。若在其他目录，改用脚本的完整路径。已有档案时直接用现有目录。

```text
python scripts/repro_doctor.py --json
python scripts/scaffold.py "序列练习" --root ./projects
```

在新档案的 `code` 目录保存以下文件为 `motion.py`。假设每步间隔相等，历史为 [0, 2, 4]。先手算“复制末帧”和“按末次速度外推”的两步预测。两种方法都只能访问历史。

```python
from statistics import mean

def predict(history, steps, use_velocity):
    velocity = history[-1] - history[-2] if use_velocity else 0
    return [history[-1] + velocity * k for k in range(1, steps + 1)]

def mae(pred, target):
    if len(pred) != len(target) or not target:
        raise ValueError("长度应相等且非空")
    return mean(abs(a - b) for a, b in zip(pred, target))

history = [0, 2, 4]
for target in ([6, 8], [4, 4]):
    for use_velocity in (False, True):
        pred = predict(history, 2, use_velocity)
        print(target, use_velocity, pred, mae(pred, target))
```

从档案目录运行 `python code/motion.py`。检查每行的目标、是否用速度、预测和平均绝对误差（MAE）。

| 合成未来 | 复制末帧 MAE | 恒速 MAE |
|---|---|---|
| 继续匀速 [6, 8] | 3 | 0 |
| 突然停止 [4, 4] | 0 | 3 |

表中是手算期望值。只有实际运行后才把观测写入 `repro-log.md`，标记 `[SMOKE]`。解释为什么同样的历史产生两种未来，为什么单看一种情形会误判。尝试第三个目标，保持两种方法使用完全相同的测试输入。

## 有基础后可选

- Python 文件练习。把历史和目标写入 UTF-8 JSON，读回检查长度，再把逐步误差保存到单独文件。
- NumPy 练习。把两组预测和目标排成形状 (2, 2) 的数组，沿时间维求 MAE。与手算比较，试着解释广播错误。
- PyTorch 练习。若已有可信环境，运行下面的 CPU 样例验证梯度。改变学习率前先记录基线，区分训练误差和测试误差。

```python
import torch

x = torch.tensor([1., 2., 3.])
w = torch.tensor(0., requires_grad=True)
for step in range(20):
    loss = ((w * x - 2 * x) ** 2).mean()
    loss.backward()
    with torch.no_grad():
        w -= 0.05 * w.grad
        w.grad.zero_()
print(float(w.detach()))
```

估计系数应接近 2。解释梯度为什么需要清零，再选择[下一段练习](roadmap.md)。
