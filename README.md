# Research Repro · 科研复现助手

把“复现这篇论文”拆成可验证的问题。可以从空仓库开始，也可以带着一条报错、一张结果表或半途停下的实验回来继续。

[下载 v2.0.1](https://github.com/gengtianxiaowu/research-repro/releases/tag/v2.0.1) · [技能入口](plugins/research-repro/skills/research-repro/SKILL.md) · [使用示例](docs/prompts.md) · [36 周可选路线](plugins/research-repro/skills/research-repro/references/roadmap.md) · [MIT](LICENSE)

> **试一句**　用 `$research-repro` 只读检查当前仓库。追踪一个样本从输入到损失的路径，给出对应的文件和函数，区分推断和实测。不要安装依赖或启动训练。

## 安装

选一种安装方式即可，避免插件和独立技能重复加载。说明与模板只需支持技能的客户端。两个辅助脚本使用 Python 3.9+ 标准库，终端输出统一使用 UTF-8，只有主动探测 PyTorch 才需要目标环境安装 torch。

### 方式一 · 用 Codex CLI 从 GitHub 安装

需要能访问本仓库的 Git 账号，且 `codex plugin --help` 列出了 `marketplace` 和 `add`。以下命令固定安装 v2.0.1。

```sh
codex plugin marketplace add gengtianxiaowu/research-repro --ref v2.0.1
codex plugin add research-repro@research-repro-kit
codex plugin list --marketplace research-repro-kit
```

安装后开一个新会话，用技能选择器查找 **科研复现**，或直接描述任务。插件来源名是 `research-repro-kit`，插件和技能名均为 `research-repro`。

**也可以从源代码 ZIP 安装。** 下载 GitHub 的 **Source code (zip)** 或 **Code → Download ZIP**，完整解压，在包含 `.agents` 和 `plugins` 的仓库根目录执行以下命令。保留该目录作为本地来源。

```sh
codex plugin marketplace add .
codex plugin add research-repro@research-repro-kit
```

### 方式二 · 下载单独的安装包

从 [Releases](https://github.com/gengtianxiaowu/research-repro/releases) 选择与用途匹配的文件。

| 文件 | 解压后 | 用途 |
|---|---|---|
| [research-repro-plugin-v2.0.1.zip](https://github.com/gengtianxiaowu/research-repro/releases/download/v2.0.1/research-repro-plugin-v2.0.1.zip) | 根目录含 `plugin.json`、`skills/` 和许可 | 供支持插件 ZIP 导入的客户端使用，不含仓库插件源 |
| [research-repro-skill-v2.0.1.zip](https://github.com/gengtianxiaowu/research-repro/releases/download/v2.0.1/research-repro-skill-v2.0.1.zip) | `research-repro/SKILL.md` 和配套文件 | 手动安装独立技能 |
| [SHA256SUMS.txt](https://github.com/gengtianxiaowu/research-repro/releases/download/v2.0.1/SHA256SUMS.txt) | 两个压缩包的 SHA-256 | 核对下载文件完整性 |

手动安装时，把独立包中的整个 `research-repro` 文件夹复制到技能根目录。Codex 可用 `~/.codex/skills/`（如配置了 `CODEX_HOME`，使用其下的 `skills/`）或项目的 `.agents/skills/`。Claude Code 项目可放入 `.claude/skills/`。若已有同名版本，请先备份再更新。确保 `SKILL.md` 只隔一层项目名，重开会话。未提供技能加载的聊天工具可使用[便携提示词](docs/prompts.md)。

## 可以从哪里开始

| 你已经有 | 可以直接做 | 结果 |
|---|---|---|
| 论文、仓库或研究想法 | G0–G1 定范围、找目标图表、评估数据与算力 | 项目卡、论文卡 |
| 运行入口或已有权重 | G2–G3 环境检查、最小样例、公式与代码对照 | 运行证据、代码地图 |
| 报错、训练日志或实验表 | G4–G6 训练诊断、消融和评估协议审查 | 最小诊断、实验卡、可比较的结果表 |
| 完成或部分完成的实验 | G7 汇总可复查证据 | README、日志、局限与复查命令 |
| 想学复现但没选方向 | [事件预测四条路线](plugins/research-repro/skills/research-repro/references/07-event-prediction-track.md)、[数字人路线](plugins/research-repro/skills/research-repro/references/08-digital-human-track.md)、[难度复盘](plugins/research-repro/skills/research-repro/references/learning.md) | 两周试做或按掌握度调整的计划 |

**如何读结论**　`[SMOKE]` 表示管线或合成数据检查，`[INFERENCE]` 表示用已有权重推理，`[SUBSET]` 和 `[REDUCED]` 标注数据或配置的缩减。`[FULL]` 只说明训练与评估协议完整，指标是否达到目标另行判断。仅读文献和静态读码分别用 `[LITERATURE]`、`[READ]`。

## 五分钟离线体验

在仓库根目录运行以下命令，或让技能带你完成[第一周练习](plugins/research-repro/skills/research-repro/references/week-one.md)。

```sh
python plugins/research-repro/skills/research-repro/scripts/repro_doctor.py --json
python plugins/research-repro/skills/research-repro/scripts/scaffold.py "动作预测 入门" --root ./projects
```

打开 `projects/动作预测 入门/project-intake.md`。建档脚本复制 9 个模板，不覆盖同名目录。自检脚本默认读取环境元数据，不联网安装软件。加 `--probe-torch` 可在可信环境中验证 PyTorch 导入，加 `--require-cuda` 时 CUDA 不可用会返回非零状态。

离线练习用相同的历史轨迹比较复制末帧和恒速预测。两种合成情境下胜者互换，适合练习写出有条件的结论。练习结果不能用来证明真实人体预测性能。

## 从 v1 学习包迁移

- 保留 G0–G7、按掌握度调整的 D/P 双线、关键模板、事件预测与数字人方向。学习计划改为可选，旧机器的设备、路径、用户画像和依赖导出不会自动套用。
- 技能、参考资料、模板和脚本放在 [同一个目录](plugins/research-repro/skills/research-repro)。旧版 `research-repro/scripts/...` 从仓库根目录调用时需加 `plugins/research-repro/skills/` 前缀。
- 新建档案默认写到当前工作区下的 `projects/`。保留中文和空格，拒绝不安全的项目名和已有目录，取消会覆盖笔记的 `--force`。旧项目可继续使用原有日志。
- 允许只读、训练入口验证、直接诊断和单项复核。消融数量由假设与预算决定。明确区分训练范围、指标是否达标、实测与推断。

## 本地开发与打包

```sh
python -m unittest discover -s tests -v
python tools/package.py
```

测试在临时目录运行，覆盖路径、数据保护、环境探测、离线示例、内部链接和压缩包。打包产物写到 `dist/`，其中只有插件、独立技能和校验文件。仓库插件源与插件清单遵循 [OpenAI 插件打包说明](https://developers.openai.com/plugins/build/plugins)。

本项目沿用 [MIT 许可](LICENSE)。不含训练数据、论文全文、模型权重或原设备环境快照。使用外部仓库和数据时请单独核对许可。
