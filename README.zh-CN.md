<div align="center">

<img src="assets/banner.zh-CN.svg" alt="FoldFitSentinel · 场景 A 跨越训练和评估划分" width="100%">

**追踪各折预处理实际拟合的样本，找出训练与评估划分之间共享的来源分组。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/FoldFitSentinel/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

两个不同的切片 ID 仍可能来自同一景影像。即使标准化器只用训练 ID 拟合，也应先核查训练与评估样本的来源分组。

## 一分钟上手 · 样本 ID 不同，仍可能来自同一景

标准化器只接触训练集 ID，但 `patch1` 与留出的 `patch3` 都来自 `scene-A`。增加顶层 `groups` 映射即可定位同源泄漏。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python foldfitsentinel.py examples/shared_scene.json --json
```

[完整输入](examples/shared_scene.json) · [完整报告](examples/shared_scene.report.json) · 退出码 `1` · `details.violations[0]`

```json
{
  "fold": "f1",
  "reason": "group_overlap",
  "group": "scene-A",
  "training_ids": [
    "patch1"
  ],
  "evaluation_ids": [
    "patch3"
  ]
}
```

为每个训练和评估样本提供非空分组 ID，可用场景、受试者或采集批次。每折每个跨集合分组报一次，即使某次拟合未使用受影响的样本也会检查。各拟合记录的 `evaluation_group_ids` 列出涉及评估组的样本 ID。仍会检查训练范围之外的样本。组名仅在折内精确匹配，无法据此证明空间独立性。

<img src="assets/demo.zh-CN.svg" alt="shared_scene.json 的终端结果及退出码 1" width="100%">

## 为什么用 FoldFitSentinel

- 标准化器看到了评估样本。
- 某一折漏掉预处理步骤。
- 拟合记录引用错误分区。

<img src="assets/concept.zh-CN.svg" alt="场景 A 跨越训练和评估划分" width="100%">

`patch1` 与 `patch2` 都属于训练集，其中只有 `patch1` 与留出的 `patch3` 同源。图示表达**分组归属**，不依据空间距离作判断。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python foldfitsentinel.py examples/clean.json
python -m pip install .
foldfitsentinel examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
foldfitsentinel examples/flagged.json
```

## 工作原理

将标准化器、插补器、特征选择器等拟合步骤所记录的样本 ID 与本折训练 ID 比较。允许使用训练集的非空子集。缺少必需步骤的记录和已观测到的训练集外拟合分开列出，两者都会导致检查失败。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from foldfitsentinel import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["fits"][0]["ids"] = ["c"]
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "folds": 2,
  "fit_records": 2,
  "violations": 1,
  "missing_stages": 0
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
foldfitsentinel examples/clean.json --json > report.json
```

## 输入与输出

`folds` 中每折有唯一 `id`，`train` 和 `evaluation` 均须非空且互不重叠。`required_stages` 至少列出一个步骤。`fits` 每项包含已有的 `fold`、步骤 `stage` 和非空的 `ids`。同一折同一步骤限一条记录。各 ID 或步骤列表内均使用不重复的非空字符串。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `folds` | 数组 (2) | 数组 (2) |
| `required_stages` | 数组 (1) | 数组 (1) |
| `fits` | 数组 (2) | 数组 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `folds` | `2` | `2` |
| `fit_records` | `2` | `1` |
| `violations` | `0` | `1` |
| `missing_stages` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
foldfitsentinel [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

不同折可以复用训练样本。检查只能依据导出的 ID，无法还原未记录的拟合调用、推断空间重叠或发现已冻结留出集的变动。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
