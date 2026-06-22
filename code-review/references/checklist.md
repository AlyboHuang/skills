# Code Review 六维检查清单

> 本文件为 `SKILL.md` 的补充参考。审查时按维度逐项核对。

---

## 一、逻辑与业务防御（The "Happy Path" Trap）

- [ ] **空指针/未定义访问**：直接访问可能为 `null/undefined/None` 的属性？链式调用中间环节可能断裂？Map/Dict 取值未用 `get` 或 `?.`？数组/列表首尾元素不存在？
- [ ] **边界条件**：循环是否 off-by-one（`<` vs `<=`）？空集合/空字符串/零值是否处理？除数是否检查？整数溢出？数组索引越界？分页 offset/limit 是否精确？
- [ ] **类型转换陷阱**：`parseInt`/`parseFloat` 是否传了 radix？隐式类型转换是否预期之内（`"0"` 在 Python/JS 中 truthiness 不同）？`==` vs `===` 混用？数字字符串排序是否按字典序而非数值序？
- [ ] **浮点精度**：是否用 float/double 做金额/金融计算？（必须用 Decimal/BigDecimal/整数分）`0.1 + 0.2 !== 0.3` 是否可能导致判断错误？
- [ ] **日期/时区陷阱**：日期字符串解析是否假设了特定格式？月份索引是否混淆（JS Date 0-based，Python 1-based）？UTC 和本地时间是否混用？跨时区场景是否处理？
- [ ] **Falsy/Truthy 混淆**：`0`、`""`、`false`、`null`、`undefined`、`NaN`、空数组/空对象——它们的真假值在不同语言中行为不同，是否混淆了「空值」和「假值」？
- [ ] **字符串/格式处理**：是否假设了 JSON/XML/日期 的特定格式但未加 `try-catch`？URL 编解码是否正确？字符编码是否声明？
- [ ] **算法正确性**："把所有数据拉回来再过滤"→ 能否用 SQL/索引/流式替代？随机数/唯一标识是否真正唯一（禁用 `Math.random()` / `random.random()` 做主键）？Hash 冲突是否处理？
- [ ] **排序默认行为**：`Array.sort()` / `sorted()` 默认行为是否满足业务需求（数字 vs 字符串、大小写、locale）？自定义 comparator 是否满足传递性？
- [ ] **引用相等 vs 值相等**：Java `==` vs `.equals()`？JavaScript `===` 对对象比引用、Python `is` vs `==`？Map 的 key 是对象时是否因引用比较导致"找不到"？
- [ ] **闭包/循环变量捕获**：循环内创建的 lambda / 闭包 / `setTimeout` 是否意外捕获了同一个循环变量的最终值？Python lambda `lambda x=i: ...`、JS `for (let i ...)`、Go goroutine `go func(i int) {...}(i)` 是否正确传参？

## 二、性能与资源效率（The "Scale" Trap）

- [ ] **N+1 问题**：循环内是否有数据库查询/RPC 调用/HTTP 请求？必须批量查询、JOIN 或 `Promise.all`。
- [ ] **O(n²) 陷阱**：循环内使用 `.indexOf()`/`.includes()`/`.find()`/`in list` → 用 Set/Map/Dict 降维为 O(1)。Python `list.pop(0)` 是 O(n)，应用 `deque`。
- [ ] **字符串拼接**：循环内用 `+` 拼接字符串？改用 `join()` / `StringBuilder` / `StringIO`。
- [ ] **重复计算**：正则表达式是否每次调用都重新编译？同一个计算是否在循环内重复执行？提取到循环外或缓存。
- [ ] **内存与拷贝**：大集合完整深拷贝（`JSON.parse(JSON.stringify(...))` / `copy.deepcopy`）？能否用浅拷贝或不可变更新？循环内频繁 `new` 对象？
- [ ] **大对象/大文件处理**：内存中一次性加载大文件/大列表？应使用流式处理、分页、生成器（generator）、`yield`。
- [ ] **Pandas/数据处理反模式**：是否用了 `iterrows()` 或逐行 `apply()` 而非向量化操作？是否在循环中 `pd.concat`？
- [ ] **缓存策略**：高频计算是否有缓存？缓存 Key 是否包含所有影响结果的参数？是否有 TTL 和淘汰策略？
- [ ] **ORM 懒加载 N+1**：访问 ORM 关联对象（如 `user.orders`、`@ManyToOne(fetch=LAZY)`）时，循环内是否逐条触发额外 SQL？用 `JOIN FETCH` / `select_related` / `prefetch_related` / `eager loading` 解决。
- [ ] **日志惰性求值**：高频路径中 `logger.debug(f"result: {expensive_call()}")` — 即使 debug 级别不输出，f-string 的 `expensive_call()` 也会被执行。应用 `logger.debug("result: %s", expensive_call())` 或 `if logger.isEnabledFor(DEBUG)` 守卫。

## 三、安全与合规底线（The "Trust No One" Trap）

- [ ] **SQL 注入**：是否使用字符串拼接/模板字符串构建 SQL？（必须参数化查询/预编译语句）
- [ ] **XSS / HTML 注入**：用户输入是否未经转义直接渲染到 HTML？`innerHTML` / `dangerouslySetInnerHTML` 是否存在？
- [ ] **路径遍历**：文件路径是否由用户输入拼接（`../` 攻击）？是否限制了访问范围？
- [ ] **命令注入 / Shell 注入**：是否用 `os.system()` / `subprocess(shell=True)` / `exec()` / `eval()` 执行包含用户输入的字符串？
- [ ] **反序列化攻击**：Python 是否用了 `yaml.load()`（非 `safe_load`）、`pickle.loads()`？Java 是否反序列化不可信数据？
- [ ] **正则 ReDoS**：正则表达式是否包含嵌套量词（`(a+)+b`、`(a*)*`）导致回溯爆炸？用户输入是否直接拼入正则？
- [ ] **敏感数据泄漏**：日志/错误消息中是否打印了密码、Token、API Key、身份证号、手机号？代码中是否硬编码了密钥？`.env` 是否在 `.gitignore` 中？
- [ ] **权限校验缺失（IDOR）**：API 是否只校验了登录状态，未校验"当前用户是否有权操作此资源"？
- [ ] **SSRF**：用户可控的 URL 是否被服务端直接请求？是否限制了目标 IP 范围？
- [ ] **CORS 配置**：是否过度宽松（`Access-Control-Allow-Origin: *` + `credentials: true`）？
- [ ] **JWT 安全**：签名是否设置为 `verify=False` 或 `algorithms=['none']`？是否校验了 `exp`/`nbf`/`iss`？密钥是否弱（少于 256 位）？Token 是否在服务端有吊销机制？
- [ ] **密码存储**：是否使用了明文、MD5、SHA1（无盐）存储密码？必须用 bcrypt/scrypt/argon2。
- [ ] **文件上传安全**：是否限制了文件类型（MIME + 魔数双重校验）和大小上限？是否防范 ZIP 炸弹（压缩比畸形）？存储路径是否在 Web 可访问目录？

## 四、并发与状态管理（The "Race Condition" Trap）

- [ ] **共享可变状态**：全局变量/单例/模块级变量在多线程/多请求下是否安全？Python `defaultdict`/`list` 作为类属性被所有实例共享？
- [ ] **Python 可变默认参数**：`def f(items=[])` — 多次调用共享同一个 list 对象，这是 Python 最经典的陷阱之一。
- [ ] **异步陷阱**：`await` 是否遗漏导致 Promise 未等待？循环内顺序 `await` 是否应该改为 `Promise.all` / `asyncio.gather`？"先检查后执行"（TOCTOU）是否原子？
- [ ] **资源泄漏**：文件句柄、数据库连接、HTTP 客户端是否在 `finally` / `with` / `try-with-resources` / `defer` 中关闭？`contextlib.closing`？
- [ ] **事务边界**：数据库操作是否在事务内？异常时是否正确回滚？分布式操作是否缺少补偿逻辑（Saga）？
- [ ] **分布式锁缺失**：跨进程/跨实例的临界区操作是否缺少分布式锁（Redis/etcd）？
- [ ] **阻塞在异步上下文**：async 函数内部是否调用了阻塞 IO（`time.sleep` 而非 `asyncio.sleep`、同步 HTTP 客户端）？
- [ ] **闭包中的循环变量（Go/JS）**：Go `for _, item := range items { go func() { use(item) }() }` — goroutine 捕获了循环变量的引用，所有 goroutine 可能用同一个最终值。必须传参 `go func(item T) {}(item)`。JS `for (var i...) { setTimeout(() => use(i)) }` 同理。
- [ ] **Promise 构造器反模式**：`new Promise(...)` 构造器中是否忘记 `return`？是否遗漏了 `reject` 的调用路径导致 Promise 永远 pending？是否在构造器中吞掉了异常而未 `reject`？

## 五、可维护性与 Vibe（The "Future You" Trap）

- [ ] **魔法数字/字符串**：`if (status == 3)` 中的 `3` 代表什么？`"error"` / `"success"` 字符串散落各处？必须提取为枚举/常量/配置。
- [ ] **注释与代码不一致**：*这是 AI 代码的高频问题*——注释描述的是一件事，代码做的是另一件。审查时必须逐行比对注释承诺与实际逻辑。
- [ ] **死代码 / 不可达分支**：if-else 中永远不执行的路径？`return` 之后的代码？导入但未使用的模块？console.log / print 调试残留？
- [ ] **命名歧义**：`data`、`info`、`temp`、`handle`、`process`、`result`、`item` — 这些命名在阅读时需要跳转到定义才能理解。
- [ ] **副作用隐藏**：函数名是 `getUser`，内部却修改了数据库？`isValid` 却发了网络请求？纯函数伪装成命令。
- [ ] **过长参数列表**：函数参数超过 5 个？应用对象/字典参数替代，或拆分函数职责。
- [ ] **异常处理反模式**：空 `catch`/`except` 块吞掉异常？`except Exception` 过于宽泛？错误消息不含足够上下文（哪个参数、什么值、在哪一步）？
- [ ] **过度抽象 / YAGNI**：是否为了"未来可能的需求"引入了接口、工厂模式、策略模式，但当前只有一个实现？
- [ ] **模块级 import 副作用**：模块顶层是否执行了网络请求、文件读写、全局状态修改？导致 import 顺序敏感。
- [ ] **返回类型不一致**：函数是否有时返回 `list` 有时返回 `None`？有时返回 `dict` 有时返回 `bool`？调用方被迫做 `if isinstance(result, list)` 防御。应用 Result/Optional 模式，或始终返回同类型（空集合优于 None）。
- [ ] **循环依赖**：模块 A `import` B，B 又 `import` A（直接或间接）？Python 中可能触发 `ImportError` / 部分初始化对象。应提取公共接口到独立模块或用延迟导入（`import` 写在函数内部）。

## 六、AI 代码特有问题（The "Hallucination" Trap）🆕

当审查的代码明确或疑似为 AI 生成时，此维度为**最高优先级**。

### 6.1 API 与依赖幻觉（🔴 高频）

- [ ] **不存在的类/方法/函数**：代码中使用的类名、方法签名是否在目标库的当前版本中真实存在？
- [ ] **过时的 API**：是否使用了已被废弃（deprecated）的接口？参数名/参数顺序是否与真实 API 一致？
- [ ] **虚构的配置项/环境变量**：`process.env.XXX`、`config.get('yyy')`、`settings.ZZZ`——这些 key 是项目真实定义的还是 AI 猜的？
- [ ] **不存在的文件路径**：`import` 路径、`require` 路径、文件读取路径——这些文件在项目中是否真实存在？
- [ ] **凭空捏造的数据库字段**：ORM 查询中的字段名、JSON 键名——与 Schema/Migration 文件核对。

### 6.2 上下文截断与不完整代码（🔴 高频）

- [ ] **截断的函数/类**：代码是否突然中断？函数是否缺少 `return` 语句？`try` 是否缺少 `catch`/`except`？括号/大括号是否未闭合？
- [ ] **引用未定义的变量**：后面代码使用的变量从未在前面定义。
- [ ] **不一致的变量命名**：前面的代码用 `userData`，后面突然变成 `user_data` 或 `userInfo`。

### 6.3 模式拟合与过度泛化（🟡 高频）

- [ ] **跨领域模式误用**：把 React 的 state 管理模式套到 Vue？把 Django ORM 的习惯带到 SQLAlchemy？把 Pandas 的写法带到 PySpark？
- [ ] **不必要的防御处理**：对不可能出现的 null/undefined 做了大量防御检查，而真正需要的边界却忽视了。
- [ ] **Copy-paste 残留**：变量名、注释、日志消息中包含明显不属于当前上下文的业务术语。
- [ ] **过度工程化**：简单 CRUD 写出 Clean Architecture + Repository + Factory + Strategy 六层抽象。

### 6.4 数字、单位与精度（🟡）

- [ ] **单位混乱**：时间戳是秒还是毫秒？文件大小是 byte 还是 KB？金额是分还是元？
- [ ] **默认值假设**：`timeout` 默认 30 秒够吗？`max_retries` 默认 3 次合理吗？AI 倾向于选择"最常见的"默认值。
- [ ] **硬编码业务常量**：税率、折扣率、分页大小、过期时间——这些应该是配置项却被硬编码在代码中。

### 6.5 多源拼凑与版本错配（🟡）

- [ ] **多语言/多框架混写**：Python 代码中出现了 `console.log`、`===`？JS 代码中出现了 `elif`、`def`？
- [ ] **过时/不兼容的语法版本**：是否使用了目标环境不支持的新语法（如 Python 3.8 项目用了 `match/case`、JS ES5 环境用了 `??`/`?.`）？或反过来使用了已移除的旧语法（Python 3 中 `print` 不带括号）？
- [ ] **不存在的异常类型**：`except SomeSpecificError:` — 该异常类在当前依赖版本中不存在或名字不对，导致永远不会被捕获或运行时 `NameError`。
- [ ] **拼凑式编程痕迹**：来自多个 AI 回答/代码片段的拼接导致风格突变、变量重名、重复函数定义、import 分散在多处。

---

## 快速扫描 grep 模式

> 步骤 1 中运行，快速标记可疑代码行。

```
# ===== AI 幻觉检查 =====
grep_files pattern="^import |^from |require\(|import "       # import 路径 — 是否存在
grep_files pattern="has_key|unicode\(|xrange|apply\(|buffer\(|basestring"  # 过时 API

# ===== 安全 =====
grep_files pattern="yaml\.load\("                             # yaml.load 反序列化
grep_files pattern="pickle\.loads?\(|cPickle\.loads?\("       # pickle 反序列化
grep_files pattern="subprocess\..*\(.*shell\s*=\s*True"      # shell=True 注入
grep_files pattern="\beval\(|\bexec\(|\bexec\b"               # eval/exec
grep_files pattern="os\.path\.join.*request\.|os\.path\.join.*params"  # 路径拼接未过滤
grep_files pattern="verify\s*=\s*False|algorithms.*none"     # JWT 配置错误
grep_files pattern="md5\(|sha1\(|hashlib\.md5|hashlib\.sha1" # 弱密码哈希
grep_files pattern="password.*=.*['\"]\w{6,}['\"]"           # 嫌疑硬编码密码

# ===== 逻辑 =====
grep_files pattern="def \w+\(.*=\s*\[\]|def \w+\(.*=\s*\{\}"  # Python 可变默认参数
grep_files pattern="float\(.*(?:price|amount|money|fee|cost|balance)"  # 浮点金额
grep_files pattern="parseInt\(\w+(?!\s*,\s*\d)"                # parseInt 缺 radix
grep_files pattern="\bis\s+(True|False|None|\d)"               # Python is 字面量
grep_files pattern="go func\(\).*\{"                           # Go goroutine 未传参

# ===== 并发 =====
grep_files pattern="time\.sleep"                               # asyncio 上下文阻塞
grep_files pattern="for.*\n\s*.*await"                         # 循环内顺序 await
grep_files pattern="new Promise\("                             # Promise 构造器

# ===== AI 特征 =====
grep_files pattern="except\s*(?:Exception)?\s*:\s*pass"        # 空 except
grep_files pattern="^\s*#.*\n\s*#"                             # 过度注释
grep_files pattern="console\.log\(|const |let |var "            # 多语言混写
grep_files pattern="\bmatch\s+\w+\s*:|\bcase\s+[\"']?\w"       # match/case 兼容性
```
