"""按元信息延迟构造 Click 命令，保留显式参数对 JSON 输入的覆盖语义。"""

import importlib

import click
from click.core import ParameterSource

from .catalog import Catalog, read_input
from .client import SigNozClient
from .config import ConfigStore
from .output import emit, result

CATALOG = Catalog()


def invoke(definition, ctx, values):
    supplied = read_input(values.pop("input_file"))
    output_file = values.pop("output_file")
    for name, value in values.items():
        if ctx.get_parameter_source(name) == ParameterSource.COMMANDLINE:
            supplied[name] = value
    args = CATALOG.normalize(definition, supplied)
    module = importlib.import_module(".commands." + definition["command"][0], __package__)
    if definition["requiresEnvironment"]:
        environment, config = ConfigStore().select(ctx.find_root().obj["environment"])
        with SigNozClient(config) as client:
            payload = module.execute(definition["id"], args, client, environment)
    else:
        payload = module.execute(definition["id"], args)
    emit(payload, output_file)


class CommandGroup(click.Group):
    """组帮助只读取索引，叶子命令才载入单项参数定义。"""

    def __init__(self, name=None, **kwargs):
        super().__init__(name=name, **kwargs)

    def list_commands(self, ctx):
        return [item["id"].split(".")[1] for item in CATALOG.index() if item["id"].startswith(self.name + ".")]

    def get_command(self, ctx, name):
        command_id = self.name + "." + name
        if not any(item["id"] == command_id for item in CATALOG.index()):
            return None
        definition = CATALOG.describe(command_id)
        params = [click.Option(["--input", "input_file"], help="JSON 输入文件，- 表示标准输入"),
                  click.Option(["--output-file"], help="将完整结果保存到文件")]
        for parameter in definition["parameters"]:
            params.append(click.Option([parameter["flag"], parameter["name"]], default=None,
                                       help=parameter["description"], type=str))

        @click.pass_context
        def callback(context, **values):
            invoke(definition, context, values)

        return click.Command(name=name, params=params, callback=callback, help=definition["summary"])


@click.group()
@click.option("--env", "environment", help="本次查询的配置环境名称")
@click.pass_context
def cli(ctx, environment):
    """SigNoz 只读查询。commands / describe / doctor / version 无需认证。"""
    ctx.obj = {"environment": environment}


for group_name in ("logs", "traces", "fields", "services", "docs"):
    cli.add_command(CommandGroup(group_name))


@cli.command("commands")
def commands():
    """列出业务命令摘要。"""
    emit(CATALOG.index())


@cli.command("describe")
@click.argument("command_id")
@click.option("--json", "as_json", is_flag=True, help="以 JSON 返回完整契约")
def describe(command_id, as_json):
    """读取单项命令定义。"""
    emit(CATALOG.describe(command_id))


@cli.group("config")
def configuration():
    """管理当前安装副本的环境配置。"""


@configuration.command("list")
def config_list():
    """列出不含 Key 的环境摘要、默认环境、别名和本安装的环境说明。"""
    store = ConfigStore()
    settings = store.settings()
    local = store.local_notes()
    emit(result("config.list", store.list(), notes=[local] if local else None,
                defaultEnvironment=settings["defaultEnvironment"], aliases=settings["aliases"]))


@configuration.command("set")
@click.option("--env", "environment", required=True)
@click.option("--input", "input_file", required=True, help="配置 JSON 文件，- 表示标准输入")
def config_set(environment, input_file):
    """新增环境或更新指定环境的 URL、Key。"""
    emit(result("config.set", ConfigStore().update(environment, read_input(input_file))))


@configuration.command("check")
@click.option("--env", "environment")
@click.pass_context
def config_check(ctx, environment):
    """通过基础字段查询检查认证和连接。"""
    name, entry = ConfigStore().select(environment or ctx.find_root().obj["environment"])
    with SigNozClient(entry) as client:
        client.request("GET", "/api/v1/fields/keys", params={"signal": "logs", "limit": 1})
    emit(result("config.check", {"connected": True}, environment=name))
