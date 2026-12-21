**中文** | [English](README.en.md)

<div align="center">

![SigNoz Query Skill 封面：面向 Agent 的 SigNoz MCP 替代方案，轻松安装、跨平台、直接查询](docs/images/cover.png)

# SigNoz Query Skill

**面向 Agent 的 SigNoz MCP 替代品，让日志与 Trace 排障更容易接入。**

[![Python](https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&logoColor=white)](#运行要求)
[![Platforms](https://img.shields.io/badge/Platforms-Windows%20%7C%20Linux%20%7C%20macOS-0F766E)](#核心优势)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue)](LICENSE)

安装一个 Skill · 直接查询 SigNoz · 多环境管理 · 结构化分析

[项目介绍](#项目介绍) · [核心优势](#核心优势) · [安装到 Agent](#安装到-agent) · [环境配置](#环境配置) · [更新与分发](#更新与分发)

</div>

---

## 项目介绍

SigNoz Query Skill 是面向日志与调用链排障的 **SigNoz MCP 替代方案**。它将查询能力封装为本地 Skill，由 Agent 通过 Python CLI 直接访问 SigNoz HTTP API。

安装后，Agent 负责选择环境、发现字段、构造查询、关联日志与 Trace，并根据结果整理证据和结论。使用者只需要提供 SigNoz 连接信息、描述要调查的问题，具体命令和查询语法由 Agent 按需读取。

## 核心优势

| 优势 | 带来的便利 |
| --- | --- |
| **安装简单** | 将 Skill 放进 Agent 的 Skills 目录，准备 Python 依赖和连接信息即可使用 |
| **替代 MCP 接入** | 无需配置 MCP 服务端、启动命令或连接通道，Agent 直接调用本地脚本 |
| **跨平台分发** | Windows、Linux、macOS 共用一套 Python 源码和同一个 ZIP 包 |
| **适配多种 Agent** | 适用于能够加载 SKILL.md 并执行本地命令的 Agent，安装位置由各 Agent 决定 |
| **按需加载说明** | 入口保持精简，参数和查询指引按任务读取，减少一次加载的内容 |
| **多环境集中管理** | work、test 等环境保存在同一配置文件，按任务明确选择 |
| **结果结构清晰** | 保留原始字段、时间窗口、分页状态与后端元信息，便于 Agent 继续分析 |
| **官方文档即时获取** | 按需联网读取 Markdown 和指定章节，安装包无需携带文档数据库 |

Skill 使用进程内 Python HTTP 客户端，无需 MCP SDK、Go 运行时或额外常驻服务。只读查询能力覆盖日常日志分析、Trace 排障和聚合统计。

## 查询能力

| 能力 | 适用场景 |
| --- | --- |
| 日志搜索 | 定位错误、业务关键词和关联记录 |
| 日志聚合 | 按服务或字段统计数量、分组和时间趋势 |
| Trace / span 搜索 | 查找异常 span、慢调用和匹配的 Trace |
| 单条 Trace 分析 | 获取完整 span 记录及父子层级 |
| Trace 聚合 | 分析 span 数量、耗时分位数和分组分布 |
| 字段与观察值发现 | 确认当前环境可查询的字段、服务名和取值 |
| 活跃服务查询 | 查看指定时间窗口内有 Trace 数据的服务 |
| 官方文档获取 | 获取 SigNoz 官方 Markdown 全文或指定章节 |

共提供 9 个查询命令。具体参数、调用方式和结果处理规则集中在 Skill 内，供 Agent 使用。

## 安装到 Agent

### 由 Agent 完成安装

将最新 Release 地址交给你的 Agent，并授权其下载安装包、准备本地运行环境：

> 请从 https://github.com/GAATTC0/signoz-query-skill/releases/latest 下载最新的 Skill 安装包（signoz-query-版本号.zip），将解压后的 signoz-query 目录安装到你的 Skills 目录，并在安装目录创建 Python 虚拟环境、安装 requirements.lock，最后检查运行环境。

安装目录应保留 `signoz-query/` 这一层。各 Agent 的 Skills 目录和加载方式以自身约定为准。

### 手动安装

**方式一：命令安装（推荐）**

```bash
npx skills add GAATTC0/signoz-query-skill
```

按提示选择目标 Agent，Skill 会自动装入对应 Skills 目录。命令安装取仓库最新版。

**方式二：下载 Release 压缩包**

前往[最新 Release](https://github.com/GAATTC0/signoz-query-skill/releases/latest)，下载 `signoz-query-<版本号>.zip` 并解压，将 `signoz-query/` 目录放入目标 Agent 的 Skills 目录。压缩包为正式发布版。

## 架构设计

![SigNoz Query Skill 架构：Agent 按需读取 Skill 指引，通过 Python CLI 和独立配置查询 SigNoz API，并联网获取官方文档](docs/images/architecture.png)

Agent 按需读取指引并调用本地 Python CLI；查询脚本读取安装副本的配置，直接访问 SigNoz API，官方文档走独立的联网获取路径。

## 环境配置

配置文件固定为：

```text
<Skills 目录>/signoz-query/config/config.json
```

Skill 指引和查询脚本都使用这一文件，路径与当前工作目录无关。默认附带[假配置](skill/signoz-query/config/config.json)，使用前将 `example` 环境替换为实际环境，填写 SigNoz URL 和 API Key，也可以让 Agent 代为保存。

多个安装副本共用一份凭据，或安装目录只读时，可设置环境变量 `SIGNOZ_QUERY_CONFIG` 指向其他配置文件，配置命令和业务查询都改用该文件。

| 配置项 | 含义 |
| --- | --- |
| schemaVersion | 配置结构版本，保持为 1 |
| environments | 环境集合，可按需配置 work、test 等名称 |
| url | 对应环境的 SigNoz 地址，支持基础路径前缀 |
| apiKey | 该环境具有查询权限的 API Key |

假配置会被识别为未配置。当前只有示例环境时，保存用户提供的真实环境会同时移除示例配置。配置多个环境时，由使用者明确当前目标；Agent 不根据顺序或域名猜测。

每个安装副本独立保存真实配置。更新会保留已有的 `config/config.json` 和 `.venv`；旧版根目录配置由安装更新工具迁移到新位置。仓库和生成的 ZIP 只分发假配置，打包时不会复制本机保存的凭据。

## 运行要求

| 项目 | 要求 |
| --- | --- |
| Python | 3.11–3.14 |
| 运行依赖 | Click、httpx 及其锁定的间接依赖，见 requirements.lock |
| 网络 | 可访问目标 SigNoz；读取官方文档时可访问 signoz.io |
| 认证 | 目标环境的 SigNoz URL 与具有查询权限的 API Key |
| Agent 能力 | 支持本地 Skill，并能执行 Python 命令 |

各操作系统使用本机 Python 和本机安装的依赖，共用同一份源码包。虚拟环境在安装后创建，无需随包分发。

## 更新与分发

将[最新 Release](https://github.com/GAATTC0/signoz-query-skill/releases/latest) 地址交给 Agent，下载最新安装包并更新本地安装。仓库提供 `tools/package_skill.py`，用于生成 `dist/signoz-query-<版本>.zip`，也可更新指定安装目录。

发布包包含 Skill 入口、Python 源码、假配置、命令契约、参考说明、依赖锁文件和 LICENSE。更新保留配置与虚拟环境，并清理已退役资源；依赖变化后由 Agent 在安装副本中更新依赖。

## 项目结构

```text
skill/signoz-query/
├── SKILL.md                 Agent 入口与任务路由
├── config/config.json       默认假配置，安装后填写真实环境
├── scripts/                 查询实现与版本定义
├── metadata/                命令契约与索引
├── references/              Agent 按需读取的参数与调查指引
├── requirements.lock        锁定运行依赖
└── licenses/LICENSE         许可与来源说明
```

参数和使用示例由 Agent 在 Skill 内读取。实现设计与维护资料见[架构设计](docs/architecture-design.md)和[实施记录](docs/implementation.md)。

## 兼容范围与许可

当前以 **SigNoz v0.131.0** 的日志、普通 Trace、字段和服务查询接口为目标。官方文档按需从 [signoz.io/docs](https://signoz.io/docs/) 获取，功能适用性由 Agent 结合实际后端版本判断。

本项目使用 [Apache License 2.0](LICENSE)。查询协议和行为参考 [SigNoz MCP Server](https://github.com/SigNoz/signoz-mcp-server)，参考提交、原作者与 Python 改写说明保留在 LICENSE 中。
