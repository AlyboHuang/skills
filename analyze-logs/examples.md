# 日志分析示例

以下示例展示 HTML 报告的实际输出效果。每个示例对应一个完整的 `.html` 报告文件。

## 示例 1：处理器中的 NullPointerException

**用户输入：** 粘贴了一段 Spring Boot 日志，在 `OrderService.java:142` 处有 `NullPointerException`

**生成报告（log-analysis-20260615-140211.html 核心片段）：**

```html
<h1>日志分析：订单创建 500 错误</h1>

<div class="summary">
  <strong>摘要：</strong>订单 POST /api/orders 在 OrderService.create 中因 customerId 为 null 导致
  NullPointerException 失败。很可能是在可选的访客结账路径上缺少校验。<span class="badge badge-likely">可能性高</span>
</div>

<h2>关键发现</h2>
<div class="finding">
  <h3>1. 未处理的 null customerId <span class="badge badge-high">高</span> <span class="badge badge-likely">可能性高</span></h3>
  <p><strong>影响：</strong>订单创建返回 HTTP 500</p>
  <p><strong>原因：</strong>customer.getProfile() 在 customer 为 null 时被调用</p>
</div>

<h2>证据</h2>
<table>
  <thead><tr><th>#</th><th>时间</th><th>级别</th><th>消息（摘录）</th><th>意义</th></tr></thead>
  <tbody>
    <tr><td>1</td><td>14:02:11.883</td><td>INFO</td><td>POST /api/orders trace=7f3a</td><td>请求开始</td></tr>
    <tr><td>2</td><td>14:02:11.901</td><td>ERROR</td><td>NullPointerException at OrderService.java:142</td><td>首次故障</td></tr>
  </tbody>
</table>

<details class="stacktrace">
  <summary>堆栈跟踪：NullPointerException at OrderService.java:142</summary>
  <pre>java.lang.NullPointerException
  at com.example.OrderService.create(OrderService.java:142)
  at com.example.OrderController.create(OrderController.java:88)
  ...</pre>
</details>

<h2>根因</h2>
<div class="root-cause">
  <p><span class="label">主要原因：</span>访客结账将 null customer 传入 OrderService.create，无防护判断。</p>
  <p><strong>置信度：</strong><span class="badge badge-likely">可能性高</span></p>
</div>

<h2>推荐的后续步骤</h2>
<ol class="actions">
  <li>在第 142 行之前添加 null 检查或要求 customerId</li>
  <li>使用访问日志中的访客结账载荷进行复现</li>
  <li>为 null customer 路径添加单元测试</li>
</ol>
```

---

## 示例 2：带 trace ID 的 JSON 结构化日志

**用户输入：** 包含 `"level":"error"` 和 `"trace_id":"abc-123"` 的 NDJSON 文件

**方法：**

```bash
jq -c 'select(.trace_id=="abc-123")' app.ndjson
```

关联所有共享 `trace_id` 的行，按 `timestamp` 排序，找到首个 `error` 条目以及上游的 `warn` 重试。最终报告使用与示例 1 相同的 HTML 模板，证据表行来自 jq 输出中的结构化字段。

---

## 示例 3：证据不足

当日志在故障发生前就中断了：

```html
<h2>根因</h2>
<div class="root-cause">
  <p><span class="label">主要原因：</span>未知 — 进程在错误被记录之前就已退出。</p>
  <p><strong>置信度：</strong><span class="badge badge-hypothesis">假设</span></p>
</div>

<h2>待解决问题</h2>
<ul class="open-questions">
  <li>需要同一 Pod 重启窗口的 stderr / 容器退出码</li>
  <li>需要 14:02:00–14:02:30 期间带 request_id=xyz 的日志</li>
</ul>
```
