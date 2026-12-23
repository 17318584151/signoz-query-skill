"""查询执行、后端提示与分页元信息的共用流程。"""

from ..errors import CliError
from ..output import result
from ..querybuilder import aggregate, search
from ..querybuilder.time_window import resolve


def unpack(payload):
    data = payload.get("data", {})
    if "data" in data:
        return data
    # 兼容直接返回 type/meta/data 的后端封装。
    if isinstance(data, dict) and "results" in data:
        return payload
    raise CliError("UPSTREAM_ERROR", "查询响应缺少 results 封装")


def warnings(payload):
    notes = []
    for warning in (payload.get("warning"), payload.get("data", {}).get("warning")):
        if isinstance(warning, dict):
            notes.extend(item["message"] for item in warning.get("warnings", []) if item.get("message"))
            if not warning.get("warnings") and warning.get("message"):
                notes.append(warning["message"])
    return notes


def execute(command, args, client, environment, *, window=None):
    signal, action = command.split(".")
    if args.get("queryType") == "builder_ai_query":
        raise CliError("UNSUPPORTED_FEATURE", "首版面向 SigNoz v0.131.0，仅支持普通日志和 Trace 查询",
                       feature="builder_ai_query")
    args = dict(args)
    notes = []
    if args["limit"] > 10_000:
        args["limit"] = 10_000
        notes.append("limit 已限制为 10000。")
    if args.get("source") == "audit":
        if args.get("searchScope", "body") != "body" and args.get("searchText"):
            raise CliError("UNSUPPORTED_FEATURE", "audit 日志搜索仅支持 body 范围")
        audit_filter = "event_name LIKE 'signoz.audit.%'"
        args["filter"] = "(" + args["filter"] + ") AND " + audit_filter if args.get("filter") else audit_filter
        notes.append("空 audit 结果也可能表示后端不支持或未启用审计日志。")
    window = window or resolve(args)
    builder = aggregate if action == "aggregate" else search
    request = builder.build(signal, args, window)
    payload = client.request("POST", "/api/v5/query_range", json=request)
    body = unpack(payload)
    notes.extend(warnings(payload))
    results = body.get("data", {}).get("results")
    if not isinstance(results, list):
        raise CliError("UPSTREAM_ERROR", "查询响应 results 不是列表")
    meta = {"window": window, "limit": args["limit"], "backend": body.get("meta", {})}
    if payload.get("webUrl") or body.get("webUrl"):
        meta["webUrl"] = payload.get("webUrl") or body["webUrl"]
    if action == "aggregate":
        meta["pagination"] = {"hasMore": None, "nextOffset": None}
        notes.append("聚合统计匹配的每个 span／日志行；分组达到 limit 时应缩小筛选或提高 limit。")
        if args.get("functions") and args["requestType"] == "scalar":
            notes.append("scalar 查询中除 timeShift 外的 functions 不生效。")
        return result(command, results, environment=environment, notes=notes, **meta)
    rows = []
    cursors = []
    for query in results:
        found = query.get("rows")
        if found is None:  # 没有匹配记录时后端返回 rows: null
            found = []
        if not isinstance(found, list):
            raise CliError("UPSTREAM_ERROR", "查询响应 rows 不是列表")
        rows.extend(row.get("data", row) for row in found)
        if query.get("nextCursor"):
            cursors.append(query["nextCursor"])
    # 满页并不能证明存在下一页；游标或明确后端状态才能确认。
    has_more = True if cursors else (False if len(rows) < args["limit"] else None)
    offset = args.get("offset", 0)
    meta.update(offset=offset, returned=len(rows), pagination={"hasMore": has_more,
                "nextOffset": offset + len(rows) if rows and has_more is not False else None})
    if cursors:
        meta["pagination"]["backendCursors"] = cursors
    if has_more is None:
        notes.append("结果达到 limit，后续页状态未知；续查时沿用 meta.window 的 start/end。")
    if args.get("searchScope", "body") != "body" and not args.get("searchText"):
        notes.append("searchText 为空，searchScope 未参与筛选。")
    return result(command, rows, environment=environment, notes=notes, **meta)
