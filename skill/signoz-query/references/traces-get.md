# 获取单条 Trace 和层级

命令：traces get

需要环境：是，显式传 --env

## 参数

| JSON 名称 | CLI 选项 | 类型 | 默认值／必填 | 说明 |
| --- | --- | --- | --- | --- |
| traceId | --trace-id | string | 必填 | 32 位十六进制 Trace ID，不需要时间窗口 |
| includeSpans | --include-spans | boolean | true | 兼容参数；始终返回最多 1000 个完整 span |

--input 接收 JSON 文件或 -（stdin）；只有显式 CLI 参数覆盖文件。--output-file 保存完整 JSON。
布尔参数传 true／false；数组可用 JSON 字符串，字段数组也支持逗号分隔。

## 示例

按已知 ID 获取 Trace

```json
{
  "traceId": "0123456789abcdef0123456789abcdef"
}
```

## 查询指引

已知 ID 时直接查询，无需先搜索 Trace ID 或填写时间窗口。data.spans 保留完整记录；hierarchy 用 span ID 表达根节点和子节点，避免复制 span 正文。

最多返回 1000 个 span；meta.possiblyTruncated=true 时不要声称 Trace 完整。业务失败可能只保存在自定义 error 属性和关联日志中，不能仅依据 has_error 判断。

每个 span 的主要字段：span_id、parent_span_id、name、kind_string、timestamp（UTC 的 RFC 3339 字符串，不是日志行的纳秒整数）、duration_nano、has_error、status_code_string、status_message、response_status_code、http_method、http_url、db_name、db_operation、attributes（span 属性）、resource（service.name、k8s 等资源属性）、events（异常在 name=exception 的事件里，attributes 含 exception.message、exception.stacktrace）。meta.window 是按 ID 查询时使用的固定全量窗口，不代表 Trace 发生时间。
