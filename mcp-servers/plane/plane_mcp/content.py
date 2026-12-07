"""Conversão entre Markdown e o HTML do editor do Plane.

Cobre o que as issues usam: títulos, parágrafos, listas, checklist, citação, tabela simples,
links, linha horizontal e bloco de código. O que fica de fora é apontado por
`unsupported_elements`, para uma edição não apagar conteúdo sem aviso.
"""

import html
import re
from collections.abc import Callable

from plane_mcp.html_readers import MarkdownWriter, UnsupportedFinder

_HEADING = re.compile(r"^\s*(#{1,6})\s+(.+)$")
_CHECK = re.compile(r"^\s*[-*]\s+\[(?P<mark>[ xX])\](?:\s+(?P<text>.*))?$")
_BULLET = re.compile(r"^\s*[-*]\s+(?!\[[ xX]\](?:\s|$))(?P<text>.*\S.*)$")
_ORDERED = re.compile(r"^\s*\d+\.\s+(?P<text>.*\S.*)$")
_FENCE = re.compile(r"^\s*```\s*([\w+-]*)\s*$")
_RULE = re.compile(r"^\s*(?:-{3,}|\*{3,})\s*$")
_QUOTE = re.compile(r"^\s*>")
_TABLE = re.compile(r"^\s*\|")
_BLOCK_STARTS = (_HEADING, _CHECK, _BULLET, _ORDERED, _FENCE, _RULE, _QUOTE, _TABLE)
_CODE_OR_LINK = re.compile(r"`([^`]+)`|\[([^\]]+)\]\(((?:https?://|mailto:)[^\s)]+)\)")

# Cada leitor recebe as linhas e a posição e devolve o HTML do bloco e a próxima posição.
_BlockReader = Callable[[list[str], int], tuple[str, int]]


def markdown_to_html(markdown: str) -> str:
    """Converte o Markdown de uma issue para o HTML que o editor do Plane persiste."""
    lines = markdown.replace("\0", "").splitlines()
    blocks: list[str] = []
    index = 0
    while index < len(lines):
        if not lines[index].strip():
            index += 1
            continue
        block, index = _reader_for(lines[index])(lines, index)
        blocks.append(block)
    return "".join(blocks)


def html_to_markdown(content: str) -> str:
    """Converte o HTML do Plane para Markdown."""
    writer = MarkdownWriter()
    writer.feed(content)
    writer.close()
    return writer.markdown()


def count_task_items(content: str) -> int:
    """Conta os checkboxes no HTML do Plane."""
    return len(re.findall(r'data-type="taskItem"', content))


def unsupported_elements(content: str) -> list[str]:
    """Lista, em nomes legíveis, o que se perderia ao converter o HTML para Markdown."""
    finder = UnsupportedFinder()
    finder.feed(content)
    finder.close()
    return list(dict.fromkeys(finder.found))


def _reader_for(line: str) -> _BlockReader:
    readers: list[tuple[re.Pattern[str], _BlockReader]] = [
        (_FENCE, _read_code), (_RULE, _read_rule), (_HEADING, _read_heading), (_CHECK, _read_checklist),
        (_BULLET, _read_bullets), (_ORDERED, _read_ordered), (_QUOTE, _read_quote), (_TABLE, _read_table),
    ]
    return next((reader for pattern, reader in readers if pattern.match(line)), _read_paragraph)


def _inline(text: str) -> str:
    """Converte `código`, links, **negrito** e *itálico*, escapando todo o resto."""
    protected: list[str] = []

    def protect(match: re.Match[str]) -> str:
        code, label, url = match.groups()
        if code is not None:
            protected.append(f"<code>{html.escape(code)}</code>")
        else:
            protected.append(f'<a href="{html.escape(url)}">{_inline(label)}</a>')
        return f"\0{len(protected) - 1}\0"

    result = html.escape(_CODE_OR_LINK.sub(protect, text), quote=False)
    result = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", result)
    result = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", result)
    return re.sub(r"\0(\d+)\0", lambda match: protected[int(match.group(1))], result)


def _read_code(lines: list[str], index: int) -> tuple[str, int]:
    language = _FENCE.match(lines[index]).group(1)
    end = index + 1
    while end < len(lines) and lines[end].strip() != "```":
        end += 1
    attribute = f' class="language-{language}"' if language else ""
    code = html.escape("\n".join(lines[index + 1:end]), quote=False)
    return f"<pre><code{attribute}>{code}</code></pre>", end + 1


def _read_rule(lines: list[str], index: int) -> tuple[str, int]:
    return "<hr>", index + 1


def _read_heading(lines: list[str], index: int) -> tuple[str, int]:
    marks, text = _HEADING.match(lines[index]).groups()
    return f"<h{len(marks)}>{_inline(text.strip())}</h{len(marks)}>", index + 1


def _collect_items(lines: list[str], index: int, pattern: re.Pattern[str]) -> tuple[list[tuple[re.Match[str], str]], int]:
    """Junta os itens seguidos da mesma lista, com as linhas de continuação indentadas."""
    items: list[tuple[re.Match[str], str]] = []
    while index < len(lines):
        line = lines[index]
        match = pattern.match(line)
        if match:
            items.append((match, (match["text"] or "").strip()))
        elif not line.strip():
            if index + 1 == len(lines) or not pattern.match(lines[index + 1]):
                break
        elif line.startswith("  ") and not _starts_block(line):
            items[-1] = (items[-1][0], f"{items[-1][1]} {line.strip()}")
        else:
            break
        index += 1
    return items, index


def _read_checklist(lines: list[str], index: int) -> tuple[str, int]:
    items, index = _collect_items(lines, index, _CHECK)
    rendered = "".join(_task_item(match["mark"] != " ", text) for match, text in items)
    return f'<ul data-type="taskList">{rendered}</ul>', index


def _task_item(checked: bool, text: str) -> str:
    return (
        f'<li data-type="taskItem" data-checked="{"true" if checked else "false"}">'
        f'<label contenteditable="false"><input type="checkbox"{" checked" if checked else ""}><span></span></label>'
        f"<div><p>{_inline(text)}</p></div></li>"
    )


def _read_bullets(lines: list[str], index: int) -> tuple[str, int]:
    return _read_list(lines, index, _BULLET, "ul")


def _read_ordered(lines: list[str], index: int) -> tuple[str, int]:
    return _read_list(lines, index, _ORDERED, "ol")


def _read_list(lines: list[str], index: int, pattern: re.Pattern[str], tag: str) -> tuple[str, int]:
    items, index = _collect_items(lines, index, pattern)
    rendered = "".join(f"<li><p>{_inline(text)}</p></li>" for _, text in items)
    return f"<{tag}>{rendered}</{tag}>", index


def _read_quote(lines: list[str], index: int) -> tuple[str, int]:
    quoted: list[str] = []
    while index < len(lines) and _QUOTE.match(lines[index]):
        quoted.append(lines[index].strip().lstrip(">").strip())
        index += 1
    return f"<blockquote><p>{_inline(' '.join(quoted))}</p></blockquote>", index


def _read_table(lines: list[str], index: int) -> tuple[str, int]:
    start = index
    rows: list[list[str]] = []
    while index < len(lines) and _TABLE.match(lines[index]):
        row = re.sub(r"(?<!\\)\|$", "", lines[index].strip()[1:])
        cells = [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", row)]
        if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            rows.append(cells)
        index += 1
    if not rows:
        return f"<p>{_inline(' '.join(line.strip() for line in lines[start:index]))}</p>", index
    rendered = [_table_row(rows[0], "th"), *(_table_row(row, "td") for row in rows[1:])]
    return f"<table><tbody>{''.join(rendered)}</tbody></table>", index


def _table_row(cells: list[str], tag: str) -> str:
    return "<tr>" + "".join(f"<{tag}><p>{_inline(cell)}</p></{tag}>" for cell in cells) + "</tr>"


def _read_paragraph(lines: list[str], index: int) -> tuple[str, int]:
    start = index
    index += 1
    while index < len(lines) and lines[index].strip() and not _starts_block(lines[index]):
        index += 1
    return f"<p>{_inline(' '.join(line.strip() for line in lines[start:index]))}</p>", index


def _starts_block(line: str) -> bool:
    return any(pattern.match(line) for pattern in _BLOCK_STARTS)
