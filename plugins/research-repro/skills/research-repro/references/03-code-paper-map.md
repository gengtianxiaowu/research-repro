# G3 · 从论文追到实际执行的代码

用[代码地图](../assets/code-map.md)记录，定位到提交、相对路径和符号。行号要对应所读版本。先从运行参数或日志找生效配置，确认注册表最终选中的实现，避免把名称相似的备用模型当作执行路径。

1. 选一条样本，沿着 dataset → collate → preprocessing → forward → loss 或后处理 → metric 追踪。检查 train/eval 分支、缓存、预训练模块和冻结参数。
2. 按图、公式或算法拆出输入、参数化方式、每项约束、归一化与聚合。标出广播、reshape、mask、坐标变换、detach 和未参与梯度的量。
3. 据实标注“静态推断”“运行观测”“DIFF（有差异）”“UNMAPPED（未找到对应实现）”。未找到可能是复用库、算子融合、版本变化或缺少源码。给出查过的位置。
4. 要动态验证时优先用已有测试或临时调试入口。只记录 shape、dtype、device 和必要统计，避免保存整批敏感数据。去掉临时 hook，防止重复注册和持有计算图。

## 观测示例

下面的片段适合已有的 PyTorch 单输入模型，替换为实际调用方式。它只打印元数据。先确认所选子模块会在这条路径执行。

```python
def shapes(x):
    if isinstance(x, dict):
        return {k: shapes(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [shapes(v) for v in x]
    return (tuple(x.shape), str(x.dtype)) if hasattr(x, "shape") else type(x).__name__

def observe(module, inputs, output):
    print(type(module).__name__, shapes(inputs), shapes(output))

handle = target.register_forward_hook(observe)
try:
    prediction = model(batch)
finally:
    handle.remove()
```

## 易错点

| 任务 | 优先核对 |
|---|---|
| 骨架预测 | 张量中时间轴和关节轴，绝对位置或残差，最后一帧是否被重复当标签 |
| 体渲染 | 射线采样、密度到透明度的转换、背景合成、相机外参方向 |
| 点过程 | 事件索引错位、末端观测区间、积分近似、padding 和时间单位 |
| 分类 | logits 与概率，损失是否内部完成归一化，类别编号、ignore index 和平均分母 |

写结论时回答模型在推理时能看到什么、学的映射是什么、损失对哪个量施加约束。没有训练源码时把论文定义和无法核实的实现分列。
