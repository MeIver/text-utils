"""
文本处理实用工具 - text-utils

使用Typer库构建的命令行文本处理工具，支持统计、搜索和替换功能。
"""

import sys
from pathlib import Path
from typing import List, Optional, Tuple

import typer

app = typer.Typer(
    name="text-utils",
    help="文本处理实用工具，支持统计、搜索和替换功能",
    add_completion=False,
)


def read_input(file_path: str) -> str:
    """
    读取输入文件内容，支持标准输入（使用 "-" 作为文件名）

    Args:
        file_path: 文件路径，或 "-" 表示标准输入

    Returns:
        文件内容字符串

    Raises:
        typer.Exit: 当文件无法读取时退出程序
    """
    try:
        if file_path == "-":
            return sys.stdin.read()
        path = Path(file_path)
        if not path.exists():
            typer.echo(f"错误：文件 '{file_path}' 不存在", err=True)
            raise typer.Exit(1)
        if not path.is_file():
            typer.echo(f"错误：'{file_path}' 不是一个文件", err=True)
            raise typer.Exit(1)
        return path.read_text(encoding="utf-8")
    except PermissionError:
        typer.echo(f"错误：没有权限读取文件 '{file_path}'", err=True)
        raise typer.Exit(1)
    except typer.Exit:
        raise
    except Exception as e:
        typer.echo(f"读取文件 '{file_path}' 时出错：{str(e)}", err=True)
        raise typer.Exit(1)


def write_output(content: str, output_path: Optional[str] = None) -> None:
    """
    将内容写入文件或打印到标准输出

    Args:
        content: 要写入的内容
        output_path: 输出文件路径，None表示标准输出

    Raises:
        typer.Exit: 当无法写入文件时退出程序
    """
    if output_path is None:
        typer.echo(content)
        return

    try:
        path = Path(output_path)
        path.write_text(content, encoding="utf-8")
    except PermissionError:
        typer.echo(f"错误：没有权限写入文件 '{output_path}'", err=True)
        raise typer.Exit(1)
    except Exception as e:
        typer.echo(f"写入文件 '{output_path}' 时出错：{str(e)}", err=True)
        raise typer.Exit(1)


@app.command()
def count(
    file: str = typer.Argument(..., help="输入文件路径，使用 '-' 表示标准输入"),
    words: bool = typer.Option(False, "-w", "--words", help="只显示单词数"),
    lines: bool = typer.Option(False, "-l", "--lines", help="只显示行数"),
    chars: bool = typer.Option(False, "-c", "--chars", help="只显示字符数"),
) -> None:
    """
    统计给定文本文件的行数、单词数和字符数

    默认显示所有统计信息，可通过选项指定只显示某一项
    """
    content = read_input(file)

    line_count = len(content.splitlines())
    word_count = len(content.split())
    char_count = len(content)

    if not any([words, lines, chars]):
        words = lines = chars = True

    results: List[str] = []
    if lines:
        results.append(f"行数：{line_count}")
    if words:
        results.append(f"单词数：{word_count}")
    if chars:
        results.append(f"字符数：{char_count}")

    typer.echo(" ".join(results))


@app.command()
def search(
    file: str = typer.Argument(..., help="输入文件路径，使用 '-' 表示标准输入"),
    keyword: str = typer.Argument(..., help="要搜索的关键词"),
    ignore_case: bool = typer.Option(
        False, "-i", "--ignore-case", help="忽略大小写"
    ),
    output: Optional[str] = typer.Option(
        None, "-o", "--output", help="将结果输出到指定文件"
    ),
) -> None:
    """
    在文件中搜索指定关键词，输出匹配的行及其行号
    """
    content = read_input(file)
    lines = content.splitlines()

    search_key = keyword.lower() if ignore_case else keyword
    matches: List[Tuple[int, str]] = []

    for idx, line in enumerate(lines, 1):
        line_content = line.lower() if ignore_case else line
        if search_key in line_content:
            matches.append((idx, line))

    if not matches:
        if output:
            write_output(f"未找到关键词 '{keyword}'", output)
        else:
            typer.echo(f"未找到关键词 '{keyword}'")
        return

    output_lines: List[str] = []
    for line_num, line_content in matches:
        output_lines.append(f"{line_num}: {line_content}")

    result = "\n".join(output_lines)
    write_output(result, output)


@app.command()
def replace(
    file: str = typer.Argument(..., help="输入文件路径，使用 '-' 表示标准输入"),
    old_word: str = typer.Argument(..., help="要替换的旧词"),
    new_word: str = typer.Argument(..., help="替换后的新词"),
    in_place: bool = typer.Option(False, "--in-place", help="直接修改原文件（需要确认）"),
    output: Optional[str] = typer.Option(None, "--output", help="指定输出文件"),
) -> None:
    """
    将文件中的某个词替换为另一个词，并保存为新文件

    使用 --in-place 选项将直接修改原文件，需要用户确认
    """
    if file == "-" and in_place:
        typer.echo("错误：不能对标准输入使用 --in-place 选项", err=True)
        raise typer.Exit(1)

    content = read_input(file)

    if old_word not in content:
        typer.echo(f"警告：文件中未找到 '{old_word}'")
        return

    new_content = content.replace(old_word, new_word)
    replace_count = content.count(old_word)

    if in_place:
        confirm_message = (
            f"将直接修改原文件 '{file}'，替换 {replace_count} 处 "
            f"'{old_word}' 为 '{new_word}'，是否继续？"
        )
        confirm = typer.confirm(confirm_message, default=False)
        if not confirm:
            typer.echo("操作已取消")
            raise typer.Exit(0)
        write_output(new_content, file)
        typer.echo(f"已修改原文件：替换 {replace_count} 处 '{old_word}' 为 '{new_word}'")
    else:
        write_output(new_content, output)
        if output:
            typer.echo(f"已将结果写入 '{output}'：替换 {replace_count} 处")
        else:
            typer.echo(new_content)


if __name__ == "__main__":
    app()
