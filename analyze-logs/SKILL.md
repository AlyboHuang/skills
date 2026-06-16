---
name: analyze-logs
description: 对应用日志（stdout、文件日志、结构化 JSON）进行分类分析，找出错误、堆栈跟踪和可能的根因。适用于用户粘贴或附上日志、要求分析/调试日志输出、从应用日志中排查崩溃或故障，或需要从日志文件生成结构化 HTML 报告时。支持通过 ADB 从 Android 设备采集 logcat/ANR/dropbox/bugreport，以及通过 libimobiledevice 采集 iOS 系统日志和崩溃日志。报告以独立的 .html 文件输出，包含可折叠的堆栈跟踪、彩色严重程度标签和响应式布局。
disable-model-invocation: false
---

# 日志分析

对应用日志进行分类分析，识别故障、追溯因果关系，并推荐后续调试步骤。

## 适用场景

- 用户粘贴日志输出或指向某个日志文件
- 用户询问某个请求、任务或进程为何失败
- 用户提到堆栈跟踪、异常、ERROR/FATAL 行或崩溃日志
- 用户希望从 stdout 或 JSON 日志中获得根因分析

## 从设备采集日志

如果用户需要从手机设备采集日志（而非分析已有日志文件），使用 [scripts/collect_logs.py](scripts/collect_logs.py) 先将日志导出到本地文件，再进行分析。

### Android（需要 ADB）

```bash
# 按包名采集应用 logcat
python scripts/collect_logs.py --package com.example.app -o app.log
python scripts/collect_logs.py --package com.example.app -o app.log --buffer all

# 采集系统 logcat（全部 buffer）
python scripts/collect_logs.py --type logcat -o system.log --buffer all

# 拉取 ANR traces
python scripts/collect_logs.py --type anr -o anr_traces/

# 采集 DropBox（crash/ANR 摘要）
python scripts/collect_logs.py --type dropbox -o dropbox.log

# 生成完整 bugreport（含 logcat、dumpsys、ANR 等）
python scripts/collect_logs.py --type bugreport -o bugreport.zip
```

### iOS（需要 libimobiledevice）

```bash
# 采集系统日志
python scripts/collect_logs.py --ios -o ios.log

# 拉取崩溃日志
python scripts/collect_logs.py --ios --type crash -o ios_crashes/
```

## 快速开始

1. **从设备采集日志**（如需要），使用上方的 `collect_logs.py` 脚本导出日志文件。
2. **收集上下文**，再读取日志：
  - 什么失败了（症状、端点、任务名称）？
  - 预期行为 vs 实际行为
  - 时间窗口、环境（prod/staging/local）、已知的发布/版本号
3. **加载日志**，来源可以是粘贴文本、附件文件或仓库路径。对于大文件，先采样 head/tail，并围绕时间戳或错误关键字进行 grep。
4. **分类分析**，按下方工作流进行。
5. **输出 HTML 报告**，使用下方的 HTML 模板生成独立的 `.html` 文件。报告包含可折叠堆栈跟踪、彩色严重程度标签和响应式布局。引用日志行作为证据。

## 分类分析工作流

复制并跟踪进度：

```
任务进度：
- [ ] 步骤 1：标准化格式（纯文本 vs JSON）
- [ ] 步骤 2：查找故障信号
- [ ] 步骤 3：构建事件时间线
- [ ] 步骤 4：追溯根因
- [ ] 步骤 5：输出结构化报告
```

### 步骤 1：标准化格式


| 格式         | 方法                                                                         |
| ---------- | -------------------------------------------------------------------------- |
| 纯文本        | 扫描级别关键字：`ERROR`、`FATAL`、`Exception`、`panic`、`failed`、`timeout`             |
| JSON / 结构化 | 解析字段：`level`、`timestamp`、`message`、`error`、`stack`、`trace_id`、`request_id` |
| 混合格式       | 将堆栈跟踪和异常块作为主要锚点；使用周围行获取上下文                                                 |


如果存在时间戳，确认排序方向（某些应用按最新优先输出）。

### 步骤 2：查找故障信号

按以下优先级顺序排查：

1. **Fatal / 进程退出** — OOM、segfault、未处理的 rejection、退出码
2. **首次抛出的异常** — 通常是重复的 "caused by" 噪声的上游源头
3. **HTTP/API 错误** — 带 request_id 的 4xx/5xx
4. **超时 / 重试耗尽** — connection refused、deadline exceeded
5. **断言 / 校验失败** — 输入无效、配置缺失

忽略重复的堆栈帧和日志刷屏，除非频率本身就是问题所在。

### 步骤 3：构建事件时间线

围绕故障窗口排列关键事件：

```
[时间] INFO  请求开始 id=abc
[时间] WARN  重试 2/3 连接重置
[时间] ERROR 处理器失败：NullPointerException
[时间] INFO  请求完成 status=500
```

注意时间间隙（静默期）、日志级别突然跳变以及跨服务的关联 request/trace ID。

### 步骤 4：追溯根因

从故障信号向后追溯：

1. **直接**导致错误行的原因是什么（空引用、缺失的 key、认证被拒）？
2. 是什么**上游**事件触发了它（异常载荷、过期缓存、部署变更）？
3. 属于**环境/配置**问题（错误的 URL、缺失环境变量）、**代码 Bug** 还是**外部依赖**问题？

明确标注置信度：


| 置信度      | 含义                   |
| -------- | -------------------- |
| **已确认**  | 日志证据直接支持该原因          |
| **可能性高** | 强有力的间接证据；存在一个合理的替代解释 |
| **假设**   | 可能的原因；需要更多日志或复现来确认   |


不要编造日志中不存在的行。将缺失的数据标注为 **未知**，并说明哪些日志可以解决该问题。

### 步骤 5：实用命令（当日志文件存在时）

执行定向搜索，而非加载整个文件：

```bash
# 错误和异常
rg -n 'ERROR|FATAL|Exception|panic|failed' path/to/app.log

# 查看指定行号周围的上下文
sed -n '1200,1250p' path/to/app.log

# JSON 日志 — 按 level 和字段过滤
rg '"level":"error"' path/to/app.log | tail -20
jq -c 'select(.level=="error")' path/to/app.log | tail -20

# Trace/请求关联
rg 'trace_id=abc123|request_id=abc123' path/to/
```

优先使用 `rg`/`jq`，而非将数 MB 的文件加载到上下文中。

## 输出模板

始终输出为独立的 `.html` 文件。报告写入 workspace 根目录，文件名格式 `log-analysis-{YYYYMMDD-HHmmss}.html`。
在回复中仅给出文件路径和简短摘要，不要将 HTML 内容直接输出到对话中。

HTML 模板和 CSS 样式定义请直接读取 [references/template.html](references/template.html) 文件，该文件包含完整的 `<style>` 块和带占位符的 `<body>` 结构。生成报告时以 template.html 为骨架，将占位符替换为分析结果。

## 严重程度标签（在发现中可选使用）

当存在多个问题时使用：

- **严重** — 服务宕机、数据丢失、安全问题
- **高** — 用户可见故障、重复错误
- **中** — 降级路径、通过重试恢复
- **低** — 噪音、已被处理

## 反模式

- 不要在没有引用具体日志行的情况下进行总结
- 不要将最后一个错误当作根因，而不检查更早的异常
- 不要猜测日志中未显示的环境/配置值
- 不要将整个日志文件倾倒到回复中 — 摘录并指向行号或时间戳

## 附加资源

- 设备日志采集脚本：[scripts/collect_logs.py](scripts/collect_logs.py)
- HTML 报告模板：[references/template.html](references/template.html)
- 分类分析报告示例：[examples.md](examples.md)

