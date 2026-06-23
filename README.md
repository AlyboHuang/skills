# 日志分析工具

对应用日志进行自动分类分析，找出错误、堆栈跟踪和根因，并生成可读的 HTML 报告。支持从 Android/iOS 设备采集日志。

## 技能目录

```
analyze-logs/                    # 技能目录
├── SKILL.md                     # 技能定义
├── examples.md                  # 使用示例
├── scripts/
│   └── collect_logs.py         # 设备日志采集脚本
└── references/
    └── template.html           # HTML 报告模板
```


## 使用方法

### 1. 采集日志（可选）

安卓为例，连上手机后： 
- 只导出日志提示：导出com.xxx.xxx（具体包名）的日志
- 导出日志并且分析提示：导出com.xxx.xxx（具体包名）的日志分析日志

如果已有日志文件，跳过此步。

### 2. 分析日志

将日志内容粘贴或作为附件发送，并说明分析日志，也可连带说明：

- 什么失败了
- 运行环境（生产/测试/本地）

### 3. 获取报告

分析完成后，系统会在 workspace 根目录生成独立的 HTML 报告文件（`log-analysis-*.html`），包含可折叠的堆栈跟踪、彩色严重程度标签和响应式布局。用浏览器打开即可查看。

---

# 代码审查工具

对提交的代码进行逻辑、性能、安全、并发、可维护性、AI特有问题六维深度审查，精准定位问题位置，按严重级别分级（🚨Critical/🔴High/🟡Medium/🟢Low），给出具体修复 Diff，输出 HTML 可视化报告。

## 技能目录

```
code-review/                     # 技能目录
├── SKILL.md                     # 技能定义
├── assets/
│   └── report-template.html    # HTML 报告模板
└── references/
    └── checklist.md            # 六维检查清单（77项）+ grep 模式（24条）
```

## 使用方法

### 1. 审查指定文件

直接告诉系统要审查的文件路径：

- `帮我审查 data_builder.py 的代码`
- `检查这个文件的代码质量 /Users/xxx/.../utils/data_builder.py`

### 2. 审查 Git 未提交代码

适用于提交前自查：

- `帮我 review 一下 git diff` — 审查 unstaged 变更
- `审查暂存区代码` — 审查 staged 变更（`git diff --cached`）
- `检查 AppAutomation 文件夹中未提交的代码` — 列出所有未提交文件并逐文件审查

### 3. 审查 AI 生成代码

Skill 内置 AI 代码专项检查（第六维度），自动识别 API 幻觉、上下文截断、模式拟合、多语言混写等问题。如果代码疑似 AI 生成，系统会自动标记 `[AI-GEN]`。

### 4. 获取报告

审查完成后，系统在 `output/` 目录生成 HTML 报告（`code-review-report_{timestamp}.html`），包含：

- 顶部统计卡片（总数 + 四级严重度分布）
- 按严重级别分组的问题卡片（可折叠、可筛选）
- 每条问题含代码位置、风险描述、Diff 修复建议
- 🤖 AI 关联问题一键筛选

用浏览器打开即可查看。
