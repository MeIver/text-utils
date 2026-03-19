#!/usr/bin/env python3
"""
text-utils: 一个文本处理实用工具命令行程序。

使用 Typer 框架构建，提供统计、搜索和替换文本文件的功能。
"""

import sys
from pathlib import Path
from typing import Optional

import typer
from typer import Argument, Option

# 创建 Typer 应用实例（禁用 Rich 帮助以支持自定义选项隐藏）
app = typer.Typer(
    name="text-utils",
    help="文本处理实用工具 - 支持统计、搜索和替换功能",
    add_completion=False,
    rich_markup_mode=None,
)


def read_input_file(file_path: str) -> str:
    """
    读取输入文件内容。

    Args:
        file_path: 文件路径，使用 "-" 表示从标准输入读取

    Returns:
        文件内容字符串

    Raises:
        typer.Exit: 当文件不存在或无法读取时
    """
    try:
        if file_path == "-":
            return sys.stdin.read()

        path = Path(file_path)
        if not path.exists():
            typer.echo(f"错误: 文件不存在: {file_path}", err=True)
            raise typer.Exit(1)

        if not path.is_file():
            typer.echo(f"错误: 路径不是文件: {file_path}", err=True)
            raise typer.Exit(1)

        return path.read_text(encoding="utf-8")

    except PermissionError:
        typer.echo(f"错误: 没有权限读取文件: {file_path}", err=True)
        raise typer.Exit(1)
    except UnicodeDecodeError:
        typer.echo(f"错误: 无法解码文件内容（请确保是文本文件）: {file_path}", err=True)
        raise typer.Exit(1)
    except Exception as e:
        typer.echo(f"错误: 读取文件时发生错误: {e}", err=True)
        raise typer.Exit(1)


def write_output(content: str, output_file: Optional[str] = None) -> None:
    """
    将内容写入文件或打印到标准输出。

    Args:
        content: 要输出的内容
        output_file: 输出文件路径，为 None 时输出到标准输出
    """
    if output_file:
        try:
            Path(output_file).write_text(content, encoding="utf-8")
            typer.echo(f"结果已保存到: {output_file}")
        except PermissionError:
            typer.echo(f"错误: 没有权限写入文件: {output_file}", err=True)
            raise typer.Exit(1)
        except Exception as e:
            typer.echo(f"错误: 写入文件时发生错误: {e}", err=True)
            raise typer.Exit(1)
    else:
        typer.echo(content)


def confirm_inplace_modification(file_path: str) -> bool:
    """
    询问用户是否确认直接修改原文件。

    Args:
        file_path: 要修改的文件路径

    Returns:
        用户是否确认
    """
    response = typer.prompt(
        f"将直接修改原文件 '{file_path}'，是否继续？[y/N]",
        default="N",
        show_default=False,
    )
    return response.lower() in ("y", "yes")


@app.command()
def count(
    file: str = Argument(..., help="输入文件路径，使用 '-' 表示从标准输入读取"),
    words_only: bool = Option(
        False, "-w", "--words", help="只显示单词数"
    ),
    lines_only: bool = Option(
        False, "-l", "--lines", help="只显示行数"
    ),
    chars_only: bool = Option(
        False, "-c", "--chars", help="只显示字符数"
    ),
) -> None:
    """
    统计文本文件的行数、单词数和字符数。

    默认显示所有统计信息，可以使用选项指定只显示特定统计项。
    """
    content = read_input_file(file)

    # 计算统计信息
    lines = content.splitlines()
    line_count = len(lines)
    char_count = len(content)
    word_count = len(content.split())

    # 确定显示哪些统计项
    show_all = not (words_only or lines_only or chars_only)

    results = []
    if show_all or lines_only:
        results.append(f"行数: {line_count}")
    if show_all or words_only:
        results.append(f"单词数: {word_count}")
    if show_all or chars_only:
        results.append(f"字符数: {char_count}")

    typer.echo("\n".join(results))


@app.command()
def search(
    file: str = Argument(..., help="输入文件路径，使用 '-' 表示从标准输入读取"),
    pattern: str = Argument(..., help="要搜索的关键词"),
    ignore_case: bool = Option(
        False, "-i", "--ignore-case", help="忽略大小写"
    ),
    output: Optional[str] = Option(
        None, "-o", "--output", help="将匹配结果输出到指定文件"
    ),
) -> None:
    """
    在文件中搜索指定关键词，输出匹配的行及其行号。

    支持忽略大小写搜索，可以将结果保存到文件。
    """
    content = read_input_file(file)

    # 准备搜索
    search_pattern = pattern.lower() if ignore_case else pattern
    lines = content.splitlines()
    matches = []

    # 搜索匹配行
    for line_num, line in enumerate(lines, start=1):
        compare_line = line.lower() if ignore_case else line
        if search_pattern in compare_line:
            matches.append(f"{line_num}: {line}")

    # 输出结果
    if matches:
        result_text = "\n".join(matches)
        match_count = len(matches)
        if output:
            write_output(result_text, output)
            typer.echo(f"找到 {match_count} 处匹配")
        else:
            typer.echo(result_text)
            typer.echo(f"\n共找到 {match_count} 处匹配")
    else:
        typer.echo("未找到匹配项")


@app.command()
def replace(
    file: str = Argument(..., help="输入文件路径，使用 '-' 表示从标准输入读取"),
    old: str = Argument(..., help="要被替换的词"),
    new: str = Argument(..., help="用于替换的新词"),
    in_place: bool = Option(
        False, "--in-place", help="直接修改原文件（需要用户确认）"
    ),
    output: Optional[str] = Option(
        None, "--output", help="指定输出文件路径"
    ),
) -> None:
    """
    将文件中的某个词替换为另一个词。

    可以保存为新文件或直接修改原文件（需确认）。
    注意: --in-place 和 --output 不能同时使用。
    """
    # 参数验证
    if in_place and output:
        typer.echo("错误: --in-place 和 --output 选项不能同时使用", err=True)
        raise typer.Exit(1)

    if file == "-" and in_place:
        typer.echo("错误: 无法对标准输入使用 --in-place 选项", err=True)
        raise typer.Exit(1)

    # 读取内容
    content = read_input_file(file)

    # 检查是否有内容可替换
    if old not in content:
        typer.echo(f"提示: 文件中未找到 '{old}'，无需替换")
        return

    # 执行替换
    new_content = content.replace(old, new)
    replacement_count = content.count(old)

    # 确定输出方式
    if in_place:
        if confirm_inplace_modification(file):
            try:
                Path(file).write_text(new_content, encoding="utf-8")
                typer.echo(f"已直接修改原文件，共替换 {replacement_count} 处")
            except PermissionError:
                typer.echo(f"错误: 没有权限写入文件: {file}", err=True)
                raise typer.Exit(1)
        else:
            typer.echo("操作已取消")
    else:
        output_file = output if output else None
        write_output(new_content, output_file)
        if output:
            typer.echo(f"共替换 {replacement_count} 处")


# 版本信息常量
VERSION = "text-utils v1.0.0"


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
) -> None:
    """
    text-utils: 文本处理实用工具

    提供统计、搜索和替换文本文件的功能。
    """
    # 如果没有子命令，显示帮助
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())
        raise typer.Exit()


if __name__ == "__main__":
    app()
