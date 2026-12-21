---
name: signoz-query
description: 通过本地 Python CLI 查询 SigNoz 日志、Trace、字段、服务和在线官方文档。用于已知 Trace 排障、错误日志调查、请求统计和官方文档读取。用户提到 SigNoz、线上或测试环境日志、报错排查、Trace／链路、慢请求时使用。
---

# SigNoz 查询

使用当前 skill 的 scripts/signoz_cli.py 直接请求 SigNoz，不启动 MCP。所有业务命令只读，返回一份 JSON；错误 JSON 写 stderr，使用非零退出码。

## 运行环境

PATH 中有 signoz-query 命令（指向本 skill 入口的软链）时，直接用它代替下文的“<python> 入口路径”，入口会自动使用本 skill 的 .venv，无需再选解释器。否则先确认操作系统、真实 Python 路径与版本。支持 Python 3.11–3.14，优先使用本 skill 的 .venv：Windows 为 .venv/Scripts/python.exe，Linux/macOS 为 .venv/bin/python。否则检查 py、python3 或 python 的实际版本，避免 Windows 商店占位命令。

不必预先运行 doctor：直接执行业务命令，返回 DEPENDENCY_MISSING、RUNTIME_UNSUPPORTED 或找不到解释器时，再以选定解释器运行绝对入口路径的 doctor。缺 Python 时，说明版本及安装方式，先取得用户确认；缺 Click、httpx 时，说明需要在本 skill 下建立 .venv 并安装 requirements.lock，确认后安装并重新 doctor。同一安装授权无需重复询问。用户拒绝则停止依赖该组件的操作。CLI 不安装运行时、依赖或修改 PATH。

解释器、依赖或配置需要处理时才读 [setup.md](references/setup.md)。

## 环境与配置

所有业务查询只读取当前 skill 的 config/config.json，路径相对于 skill 根目录解析，与工作目录无关；config list、config set 和 config check 也使用同一文件。每个安装副本独立保存配置，先用 config list 读取摘要，不全文读取带 Key 的文件。config list 的 notes 是本安装的环境说明（服务命名、数据量、超时等经验），本次调查全程遵守；meta 中的 defaultEnvironment、aliases 是默认环境和环境别名。

随包的 example 环境是假配置，不能用于查询。首次使用时向用户索取实际环境名称、URL 和 API Key，通过 config set 写入 config/config.json；也可由用户直接将文件里的 example 环境替换成真实环境。如果当前只有示例环境，写入用户提供的真实环境时同时删除示例配置；直接编辑文件时也遵循此规则。更新保留该文件；旧版根目录 config.json 由安装更新工具迁移到新路径，查询脚本不回退读取旧路径。

- 用户明确指定环境：调用时显式传 --env；缺少配置只询问该环境缺失的环境名、URL、API Key。
- 同一次调查已确认环境：继续使用该环境，不跨新任务默认沿用。
- 用户提到的环境名在 aliases 中：直接传该名称，CLI 换成对应环境。
- 未指定且配置了 defaultEnvironment：使用默认环境（可省略 --env），并在结果摘要注明。
- 未指定且只有一组完整配置：使用唯一环境，并在结果摘要注明。
- 多组配置且无默认环境、名称有歧义：列出环境名，请用户选择后再查询；不根据域名或配置顺序猜测。
- 配置更新使用 config set --env 名称 --input - 或本地输入文件；URL、Key 放在 JSON 中，不放命令行选项。保存后查看摘要，按需 config check，不重复做身份预检。
- CONFIG_INVALID 时询问恢复方式，不自动覆盖损坏文件；认证失败时询问是否更新 Key，不换环境重试。

## 按任务读取参考

| 任务 | 命令 | 参考 |
| --- | --- | --- |
| 搜索日志 | logs search | [logs-search.md](references/logs-search.md) |
| 日志计数和趋势 | logs aggregate | [logs-aggregate.md](references/logs-aggregate.md) |
| 搜索 span／Trace | traces search | [traces-search.md](references/traces-search.md) |
| 已知 Trace ID | traces get | [traces-get.md](references/traces-get.md) |
| span 统计 | traces aggregate | [traces-aggregate.md](references/traces-aggregate.md) |
| 发现字段名 | fields keys | [fields-keys.md](references/fields-keys.md) |
| 发现观察值 | fields values | [fields-values.md](references/fields-values.md) |
| 活跃服务 | services list | [services-list.md](references/services-list.md) |
| 获取文档／章节 | docs fetch | [docs-fetch.md](references/docs-fetch.md) |

只读取本次命令的参考；已读参考无需再 describe 同一命令。commands 返回简短索引，describe 命令 ID --json 用于缺少参考时的补充发现。docs、commands、describe、version、doctor 无需业务环境。复杂过滤或聚合才读 [query-syntax.md](references/query-syntax.md)。

查找官方文档时先用网页搜索定位 signoz.io/docs/ 页面，再交给 docs fetch 获取 Markdown。使用内置浏览器搜索时，直接打开 Bing 搜索结果页，关键词包含 site:signoz.io/docs/。CLI 不维护文档搜索索引。

## 调查与调用

始终用已选解释器和入口的绝对路径，或 PATH 中的 signoz-query：

```text
<python> <skill-root>/scripts/signoz_cli.py --env work traces get --trace-id <trace-id>
<python> <skill-root>/scripts/signoz_cli.py --env test logs search --input query.json
signoz-query --env work logs search --service checkout --time-range 30m
```

1. 已知 Trace ID 直接 traces get；其他查询先发现当前环境的字段和观察值，再缩小时间、服务与条件。
2. 优先使用资源字段筛选。字段歧义时用 resource.、attribute.、log.、span. 上下文前缀；不存在的字段先发现有效键，再纠正查询。
3. 区分单条记录与统计：消息读 logs search，数量和趋势用 aggregate；Trace 详情与 span 聚合分别处理。
4. 不自动遍历分页。需要续查时固定首次 meta.window 的 start/end；hasMore=null 表示未知，不能宣称完整。
5. 读取 notes 与实际步长、截断信息，再给出结论。聚合按每个匹配 span 计数；请求统计需入口／根 span 条件。
6. 大结果用 --output-file 保存完整 JSON，stdout 只读摘要；不把凭据或整份无关日志带入上下文。
7. 首版面向 SigNoz v0.131.0，builder_ai_query 返回 UNSUPPORTED_FEATURE。docs fetch 联网读取官方文档，通过 sourceUrl 和 fetchedAt 标识来源与抓取时间；文档描述的能力需要结合实际后端版本判断。
