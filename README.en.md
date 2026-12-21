[中文](README.md) | **English**

<div align="center">

![SigNoz Query Skill cover: an Agent-oriented alternative to SigNoz MCP, with easy installation, cross-platform support, and direct queries](docs/images/cover.png)

# SigNoz Query Skill

**An Agent-oriented alternative to SigNoz MCP, making log and Trace troubleshooting easier to set up.**

[![Python](https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&logoColor=white)](#runtime-requirements)
[![Platforms](https://img.shields.io/badge/Platforms-Windows%20%7C%20Linux%20%7C%20macOS-0F766E)](#key-benefits)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue)](LICENSE)

Install one Skill · Query SigNoz directly · Manage multiple environments · Structured analysis

[Overview](#overview) · [Key benefits](#key-benefits) · [Install into your Agent](#install-into-your-agent) · [Configuration](#configuration) · [Updates and distribution](#updates-and-distribution)

</div>

---

## Overview

SigNoz Query Skill is an **alternative to SigNoz MCP** for log and trace troubleshooting. It packages query capabilities as a local Skill, allowing Agents to access the SigNoz HTTP API directly through a Python CLI.

After installation, the Agent selects environments, discovers fields, builds queries, correlates logs and Traces, and organizes evidence and conclusions from the results. You only need to provide SigNoz connection details and describe the issue to investigate; the Agent reads specific commands and query syntax as needed.

## Key benefits

| Benefit | What it provides |
| --- | --- |
| **Easy installation** | Place the Skill in your Agent's Skills directory, prepare Python dependencies and connection details, and start using it |
| **An alternative to MCP integration** | No MCP server, launch command, or connection channel to configure; the Agent calls local scripts directly |
| **Cross-platform distribution** | Windows, Linux, and macOS share the same Python source code and ZIP package |
| **Works with multiple Agents** | Suitable for Agents that can load SKILL.md and execute local commands; each Agent determines the installation location |
| **On-demand guidance** | A concise entry point routes tasks to parameter and query guidance as needed, reducing content loaded at once |
| **Centralized environment management** | Environments such as work and test are stored in one configuration file and selected explicitly per task |
| **Structured results** | Preserve original fields, time windows, pagination status, and backend metadata for further Agent analysis |
| **Live official documentation** | Read Markdown and specific sections online as needed, without bundling a documentation database |

The Skill uses an in-process Python HTTP client, without an MCP SDK, Go runtime, or additional background service. Read-only queries cover everyday log analysis, Trace troubleshooting, and aggregate statistics.

## Query capabilities

| Capability | Use cases |
| --- | --- |
| Log search | Find errors, business keywords, and related records |
| Log aggregation | Count, group, and analyze time trends by service or field |
| Trace / span search | Find anomalous spans, slow calls, and matching Traces |
| Single-Trace analysis | Retrieve complete span records and their parent-child hierarchy |
| Trace aggregation | Analyze span counts, duration percentiles, and grouped distributions |
| Field and observed-value discovery | Identify queryable fields, service names, and values in the current environment |
| Active service queries | List services with Trace data in a specified time window |
| Official documentation retrieval | Fetch complete official SigNoz Markdown documents or specific sections |

There are 9 query commands. Detailed parameters, invocation methods, and result-handling rules are kept inside the Skill for Agents.

## Install into your Agent

### Install with your Agent

Give your Agent the latest Release URL and authorize it to download the package and prepare the local runtime:

> Please download the latest Skill package (signoz-query-version.zip) from https://github.com/GAATTC0/signoz-query-skill/releases/latest, install the extracted signoz-query directory into your Skills directory, create a Python virtual environment in the installation directory, install requirements.lock, and check the runtime environment.

Keep the `signoz-query/` directory level in the installation. Each Agent determines its own Skills directory and loading mechanism.

### Manual installation

**Option 1: Install by command (recommended)**

```bash
npx skills add GAATTC0/signoz-query-skill
```

Follow the prompts to choose your Agent; the Skill is installed into its Skills directory automatically. This installs the latest version from the repository.

**Option 2: Download the Release package**

Open the [latest Release](https://github.com/GAATTC0/signoz-query-skill/releases/latest), download `signoz-query-<version>.zip`, extract it, and place the `signoz-query/` directory in your Agent's Skills directory. The package is the official release build.

## Architecture

![SigNoz Query Skill architecture: the Agent reads Skill guidance as needed, queries the SigNoz API through a Python CLI and independent configuration, and retrieves official documentation online](docs/images/architecture.png)

The Agent reads guidance as needed and calls the local Python CLI. Query scripts read the installed copy's configuration and access the SigNoz API directly, while official documentation uses a separate online retrieval path.

## Configuration

The configuration file has a fixed location:

```text
<Skills directory>/signoz-query/config/config.json
```

The Skill guidance and query scripts use this file regardless of the current working directory. A [placeholder configuration](skill/signoz-query/config/config.json) is included by default. Before use, replace the `example` environment with an actual environment and enter its SigNoz URL and API Key. Your Agent can also save these settings for you.

To share one set of credentials across installed copies, or when the installation directory is read-only, set the `SIGNOZ_QUERY_CONFIG` environment variable to another configuration file; configuration commands and queries both use that file.

| Setting | Meaning |
| --- | --- |
| schemaVersion | Configuration schema version; keep it at 1 |
| environments | Environment collection, with names such as work and test as needed |
| url | SigNoz URL for the environment, including support for base path prefixes |
| apiKey | API Key with query permission for the environment |

Placeholder configuration is treated as unconfigured. If only the example environment exists, saving a real environment provided by the user also removes the example. With multiple environments, the user explicitly selects the current target; the Agent does not guess from ordering or domain names.

Each installed copy stores its actual configuration independently. Updates preserve existing `config/config.json` and `.venv` directories; the installation update tool migrates legacy root-level configuration to the new location. The repository and generated ZIP packages distribute only placeholder configuration, and packaging does not copy locally stored credentials.

## Runtime requirements

| Item | Requirement |
| --- | --- |
| Python | 3.11–3.14 |
| Runtime dependencies | Click, httpx, and their locked transitive dependencies; see requirements.lock |
| Network | Access to the target SigNoz instance and, when reading official documentation, signoz.io |
| Authentication | Target environment's SigNoz URL and an API Key with query permission |
| Agent capabilities | Local Skill support and the ability to execute Python commands |

Each operating system uses its own Python installation and locally installed dependencies while sharing the same source package. Virtual environments are created after installation and are not included in the package.

## Updates and distribution

Give your Agent the [latest Release](https://github.com/GAATTC0/signoz-query-skill/releases/latest) URL to download the latest package and update the local installation. The repository provides `tools/package_skill.py` to generate `dist/signoz-query-<version>.zip` and update a specified installation directory.

Packages contain the Skill entry point, Python source, placeholder configuration, command contracts, references, dependency lock file, and LICENSE. Updates preserve configuration and virtual environments and remove retired resources. When dependencies change, the Agent updates them in the installed copy.

## Project structure

```text
skill/signoz-query/
├── SKILL.md                 Agent entry point and task routing
├── config/config.json       Placeholder configuration; enter actual environments after installation
├── scripts/                 Query implementation and version definitions
├── metadata/                Command contracts and indexes
├── references/              Parameters and investigation guidance read by Agents as needed
├── requirements.lock        Locked runtime dependencies
└── licenses/LICENSE         License and attribution
```

Agents read parameters and usage examples inside the Skill. Implementation design and maintenance materials are available in the [architecture design](docs/architecture-design.md) and [implementation record](docs/implementation.md).

## Compatibility and license

The current target is the log, standard Trace, field, and service query APIs in **SigNoz v0.131.0**. Official documentation is retrieved as needed from [signoz.io/docs](https://signoz.io/docs/), and the Agent evaluates feature applicability against the actual backend version.

This project uses the [Apache License 2.0](LICENSE). Query protocols and behavior reference the [SigNoz MCP Server](https://github.com/SigNoz/signoz-mcp-server); the reference commit, original authors, and Python rewrite attribution are retained in LICENSE.
