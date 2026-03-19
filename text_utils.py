#!/usr/bin/env python3
"""
text-utils: 文本处理实用工具

一个基于 Typer 的命令行工具，提供文本文件的统计、搜索和替换功能。

子命令:
    count   - 统计文本文件的行数、单词数和字符数
    search  - 在文件中搜索指定关键词
    replace - 将文件中的某个词替换为另一个词

示例:
    text-utils count myfile.txt
    text-utils count myfile.txt -w
    text-utils search myfile.txt "keyword" -i
    text-utils replace myfile.txt "old" "new" --output output.txt
"""

import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

app = typer.Typer(
    name="text-utils",
    help="文本处理实用工具 - 提供文本统计、搜索和替换功能",
    add_completion=False,
)
console = Console()


def read_file_content(file_path: Path) -> str:
    """
    读取文件内容。

    Args:
        file_path: 文件路径对象

    Returns:
        文件内容字符串

    Raises:
        FileNotFoundError: 文件不存在
        PermissionError: 无读取权限
        OSError: 其他IO错误
    """
    try:
        return file_path.read_text(encoding="utf-8")
    except FileNotFoundError as err:
        raise FileNotFoundError(f"错误: 文件 '{file_path}' 不存在") from err
    except PermissionError as err:
        raise PermissionError(f"错误: 无权限读取文件 '{file_path}'") from err
    except UnicodeDecodeError as err:
        raise OSError(
            f"错误: 无法解码文件 '{file_path}'，请确保文件为UTF-8编码"
        ) from err


def read_from_stdin() -> str:
    """
    从标准输入读取内容。

    Returns:
        标准输入的内容字符串
    """
    return sys.stdin.read()


def get_input_content(input_path: Optional[str]) -> str:
    """
    获取输入内容，支持文件路径或标准输入。

    Args:
        input_path: 输入文件路径，None 或 '-' 表示从标准输入读取

    Returns:
        输入内容字符串

    Raises:
        FileNotFoundError: 文件不存在
        PermissionError: 无读取权限
    """
    if input_path is None or input_path == "-":
        return read_from_stdin()
    return read_file_content(Path(input_path))


def write_output(content: str, output_path: Optional[str]) -> None:
    """
    将内容写入输出目标（文件或标准输出）。

    Args:
        content: 要写入的内容
        output_path: 输出文件路径，None 表示输出到标准输出

    Raises:
        PermissionError: 无写入权限
        OSError: 其他IO错误
    """
    if output_path is None:
        console.print(content, end="")
    else:
        try:
            Path(output_path).write_text(content, encoding="utf-8")
            console.print(f"[green]结果已保存到: {output_path}[/green]")
        except PermissionError as err:
            raise PermissionError(
                f"错误: 无权限写入文件 '{output_path}'"
            ) from err
        except OSError as err:
            raise OSError(f"错误: 无法写入文件 '{output_path}': {err}") from err


def count_lines(text: str) -> int:
    """
    统计文本行数。

    Args:
        text: 输入文本

    Returns:
        行数
    """
    if not text:
        return 0
    return text.count("\n") + (1 if not text.endswith("\n") else 0)


def count_words(text: str) -> int:
    """
    统计文本单词数。

    Args:
        text: 输入文本

    Returns:
        单词数
    """
    if not text.strip():
        return 0
    return len(text.split())


def count_chars(text: str) -> int:
    """
    统计文本字符数。

    Args:
        text: 输入文本

    Returns:
        字符数
    """
    return len(text)


@app.command()
def count(
    input_file: str = typer.Argument(
        "-",
        help="输入文件路径，'-' 表示从标准输入读取",
    ),
    words_only: bool = typer.Option(
        False,
        "-w",
        "--words",
        help="只显示单词数",
    ),
    lines_only: bool = typer.Option(
        False,
        "-l",
        "--lines",
        help="只显示行数",
    ),
    chars_only: bool = typer.Option(
        False,
        "-c",
        "--chars",
        help="只显示字符数",
    ),
) -> None:
    """
    统计文本文件的行数、单词数和字符数。

    默认显示所有统计信息，可通过选项指定只显示某一项。

    示例:
        text-utils count myfile.txt
        text-utils count myfile.txt -w
        text-utils count myfile.txt -l -c
        cat file.txt | text-utils count -
    """
    try:
        content = get_input_content(input_file)

        lines = count_lines(content)
        words = count_words(content)
        chars = count_chars(content)

        if words_only or lines_only or chars_only:
            results = []
            if lines_only:
                results.append(f"行数: {lines}")
            if words_only:
                results.append(f"单词数: {words}")
            if chars_only:
                results.append(f"字符数: {chars}")
            console.print("\n".join(results))
        else:
            console.print(
                Panel(
                    f"[bold]行数:[/bold] {lines}\n"
                    f"[bold]单词数:[/bold] {words}\n"
                    f"[bold]字符数:[/bold] {chars}",
                    title="统计结果",
                    border_style="blue",
                )
            )

    except (FileNotFoundError, PermissionError, OSError) as err:
        console.print(f"[red]{err}[/red]")
        raise typer.Exit(code=1) from None


@app.command()
def search(
    input_file: str = typer.Argument(
        "-",
        help="输入文件路径，'-' 表示从标准输入读取",
    ),
    keyword: str = typer.Argument(
        ...,
        help="要搜索的关键词",
    ),
    ignore_case: bool = typer.Option(
        False,
        "-i",
        "--ignore-case",
        help="忽略大小写",
    ),
    output_file: Optional[str] = typer.Option(
        None,
        "-o",
        "--output",
        help="将匹配结果输出到指定文件",
    ),
) -> None:
    """
    在文件中搜索指定关键词，输出匹配的行及其行号。

    支持忽略大小写搜索，可将结果输出到文件或标准输出。

    示例:
        text-utils search myfile.txt "keyword"
        text-utils search myfile.txt "keyword" -i
        text-utils search myfile.txt "keyword" -o results.txt
        cat file.txt | text-utils search - "keyword" -i
    """
    try:
        content = get_input_content(input_file)
        lines = content.split("\n")

        matches = []
        search_keyword = keyword.lower() if ignore_case else keyword

        for line_num, line in enumerate(lines, start=1):
            search_line = line.lower() if ignore_case else line
            if search_keyword in search_line:
                matches.append(f"{line_num}: {line}")

        if not matches:
            console.print("[yellow]未找到匹配的行[/yellow]")
            return

        result = "\n".join(matches)

        if output_file:
            write_output(result + "\n", output_file)
        else:
            console.print(
                Panel(
                    result,
                    title=f"搜索结果 (关键词: {keyword})",
                    border_style="green",
                )
            )
            console.print(f"\n[dim]共找到 {len(matches)} 行匹配[/dim]")

    except (FileNotFoundError, PermissionError, OSError) as err:
        console.print(f"[red]{err}[/red]")
        raise typer.Exit(code=1) from None


@app.command()
def replace(
    input_file: str = typer.Argument(
        "-",
        help="输入文件路径，'-' 表示从标准输入读取",
    ),
    old_text: str = typer.Argument(
        ...,
        help="要被替换的文本",
    ),
    new_text: str = typer.Argument(
        ...,
        help="替换后的新文本",
    ),
    in_place: bool = typer.Option(
        False,
        "--in-place",
        help="直接修改原文件（需要用户确认）",
    ),
    output_file: Optional[str] = typer.Option(
        None,
        "--output",
        help="指定输出文件路径",
    ),
) -> None:
    """
    将文件中的某个词替换为另一个词，并保存为新文件。

    支持 --in-place 直接修改原文件（需确认）或 --output 指定输出文件。
    如果两者都未指定，则输出到标准输出。

    示例:
        text-utils replace myfile.txt "old" "new" --output output.txt
        text-utils replace myfile.txt "old" "new" --in-place
        text-utils replace myfile.txt "old" "new"
        cat file.txt | text-utils replace - "old" "new"
    """
    try:
        if input_file == "-":
            if in_place:
                console.print("[red]错误: 不能对标准输入使用 --in-place 选项[/red]")
                raise typer.Exit(code=1)
            content = read_from_stdin()
        else:
            content = read_file_content(Path(input_file))

        if in_place and output_file:
            console.print(
                "[yellow]警告: 同时指定了 --in-place 和 --output，"
                "将忽略 --output 选项[/yellow]"
            )

        new_content = content.replace(old_text, new_text)
        replace_count = content.count(old_text)

        if replace_count == 0:
            console.print(f"[yellow]未找到要替换的文本: '{old_text}'[/yellow]")
            return

        if in_place:
            confirm = typer.confirm(
                f"将直接修改原文件 '{input_file}'，"
                f"共替换 {replace_count} 处，是否继续？",
                default=False,
            )
            if not confirm:
                console.print("[yellow]操作已取消[/yellow]")
                return

            try:
                Path(input_file).write_text(new_content, encoding="utf-8")
                console.print(
                    f"[green]成功替换 {replace_count} 处，"
                    f"原文件已更新: {input_file}[/green]"
                )
            except PermissionError as err:
                raise PermissionError(
                    f"错误: 无权限写入文件 '{input_file}'"
                ) from err

        elif output_file:
            write_output(new_content, output_file)
            console.print(f"[green]成功替换 {replace_count} 处[/green]")
        else:
            console.print(
                Panel(
                    new_content,
                    title=f"替换结果 (共替换 {replace_count} 处)",
                    border_style="blue",
                )
            )

    except (FileNotFoundError, PermissionError, OSError) as err:
        console.print(f"[red]{err}[/red]")
        raise typer.Exit(code=1) from None


if __name__ == "__main__":
    app()
