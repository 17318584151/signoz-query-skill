# 运行环境与配置

先检查本 skill 的 .venv，再检查系统实际可运行的 Python 3.11–3.14。使用完整解释器路径运行 doctor；doctor、commands、describe、version 仅依赖标准库。

需要安装 Python 时先说明版本、安装方式并取得确认。缺第三方依赖时先确认创建本地虚拟环境和安装锁定依赖：

```text
<python> -m venv <skill-root>/.venv
<venv-python> -m pip install -r <skill-root>/requirements.lock
<venv-python> <skill-root>/scripts/signoz_cli.py doctor
```

不需要 activate，不全局安装依赖。docs fetch 联网访问 SigNoz 官方文档，不需要业务环境或 API Key。

配置固定读取 <skill-root>/config/config.json，config list、config set、config check 和业务查询共用此文件，不读取根目录的旧 config.json。设置环境变量 SIGNOZ_QUERY_CONFIG 时改用它指向的文件，配置命令与业务查询同样生效。随包 example 环境是假配置，首次使用时询问实际环境、URL 和 API Key 并保存。如果当前只有示例环境，写入真实环境时同时删除示例配置；直接编辑文件时也遵循此规则。

配置命令：

```text
<python> <entry> config list
<python> <entry> config set --env work --input -
<python> <entry> config check --env work
```

config set 的 stdin 内容：

```json
{"url":"https://signoz.example.com","apiKey":"<用户提供的 Key>"}
```

config.json 顶层还可加以下可选项（直接编辑文件；config set 只改 url、apiKey）：

| 配置项 | 含义 |
| --- | --- |
| defaultEnvironment | 未传 --env 时使用的环境 |
| aliases | 环境别名，如 {"dev": "test"}，--env dev 等同 --env test |
| timeoutSeconds | 单次 SigNoz 请求的读取超时秒数，默认 60；大数据量环境可调高 |
| callLog | 调用日志路径（JSON Lines），每次业务命令追加命令 ID、环境、成败、耗时、工作目录和错误类别，不记录参数和结果 |

配置文件同目录的 notes.md 是本安装的环境说明（如服务命名规则、需要先收窄范围的环境），不随包分发，config list 会在 notes 中返回其内容。

想在命令行用短命令时，把 scripts/signoz_cli.py 软链到 PATH 中，如 `ln -s <skill-root>/scripts/signoz_cli.py ~/.local/bin/signoz-query`；入口发现本 skill 的 .venv 后自动改用它运行（设置 SIGNOZ_QUERY_NO_VENV=1 可关闭）。

更新时可只提供 URL 或 Key 中的一项，保留指定环境其余值及其他环境。临时凭据文件放在仓库外，使用后删除。仓库和发布包只保留假配置，真实凭据保存在安装副本的 config/config.json；config list 只返回 URL、hasApiKey、complete。

| 退出码 | 错误码 | 处理 |
| --- | --- | --- |
| 2 | INVALID_ARGUMENT | 修正输入；参数缺失时询问用户 |
| 3 | CONFIG_REQUIRED / ENVIRONMENT_REQUIRED / CONFIG_INVALID | 索取配置、确认环境或恢复方式 |
| 4 | AUTHENTICATION_FAILED / PERMISSION_DENIED | 确认 Key 更新或权限 |
| 5 | DEPENDENCY_MISSING / RUNTIME_UNSUPPORTED | 先确认安装范围，再安装 |
| 6 | NETWORK_ERROR / UPSTREAM_ERROR / UNSUPPORTED_FEATURE | 按原因处理，不切换环境 |
| 7 | DOC_NOT_FOUND / HEADING_NOT_FOUND | 调整文档或章节 |
| 1 | INTERNAL_ERROR | 查看 diagnostics.log 中的堆栈位置 |

更新安装副本时保留 config/config.json 和 .venv；新路径不存在时，将旧版根目录 config.json 迁移到新路径。锁文件变化后重新 doctor，缺依赖时仍需取得安装确认。
