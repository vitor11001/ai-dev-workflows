"""Leitores do HTML do editor do Plane."""

import re
from html.parser import HTMLParser

type Attributes = list[tuple[str, str | None]]


class UnsupportedFinder(HTMLParser):
    """Coleta os elementos que a conversão para Markdown não preserva."""

    _SUPPORTED = frozenset(
        "p h1 h2 h3 h4 h5 h6 ul ol li strong em code pre a br hr blockquote div label input span "
        "table thead tbody tr th td".split()
    )
    _NAMES = {"img": "imagem", "image-component": "imagem", "mention-component": "menção"}

    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []
        self._open_items = 0

    def handle_starttag(self, tag: str, attrs: Attributes) -> None:
        if tag not in self._SUPPORTED:
            self.found.append(self._NAMES.get(tag, f"<{tag}>"))
        if tag in {"ul", "ol"} and self._open_items:
            self.found.append("lista aninhada")
        if tag == "li":
            self._open_items += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "li":
            self._open_items -= 1


class MarkdownWriter(HTMLParser):
    """Escreve em Markdown o HTML do Plane."""

    _MARKS = {"strong": "**", "em": "*"}

    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []
        self._lists: list[list] = []  # pilha de [tipo, contador]
        self._code_blocks: list[str] = []
        self._links: list[str] = []
        self._language = ""
        self._in_pre = False
        self._in_label = False
        self._in_quote = False
        self._in_cell = False
        self._paragraphs_in_block = 0
        self._table_rows = 0
        self._table_cells = 0

    def handle_starttag(self, tag: str, attrs: Attributes) -> None:
        attributes = dict(attrs)
        if tag == "pre":
            self._in_pre = True
            self._code_blocks.append("")
            self._language = ""
        elif tag == "code":
            self._start_code(attributes.get("class") or "")
        elif tag in self._MARKS:
            self._parts.append(self._MARKS[tag])
        elif tag == "a":
            self._links.append(attributes.get("href") or "")
            self._parts.append("[")
        elif re.fullmatch(r"h[1-6]", tag):
            self._parts.append("\n\n" + "#" * int(tag[1]) + " ")
        elif tag in {"ul", "ol"}:
            self._start_list(tag, attributes)
        elif tag == "li":
            self._start_item(attributes)
        elif tag == "p":
            self._start_paragraph()
        elif tag == "label":
            self._in_label = True
        elif tag == "blockquote":
            self._in_quote = True
            self._paragraphs_in_block = 0
            self._parts.append("\n\n> ")
        elif tag == "hr":
            self._parts.append("\n\n---\n\n")
        elif tag == "br":
            self._parts.append(" " if self._lists or self._in_cell or self._in_quote else "\n")
        elif tag in {"table", "tr", "td", "th"}:
            self._start_table_part(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag == "pre":
            self._end_pre()
        elif tag == "code" and not self._in_pre:
            self._parts.append("`")
        elif tag in self._MARKS:
            self._parts.append(self._MARKS[tag])
        elif tag == "a" and self._links:
            self._parts.append(f"]({self._links.pop()})")
        elif tag in {"ul", "ol"} and self._lists:
            self._lists.pop()
            self._parts.append("" if self._lists else "\n\n")
        elif tag == "label":
            self._in_label = False
        elif tag == "blockquote":
            self._in_quote = False
            self._parts.append("\n\n")
        elif tag in {"td", "th"}:
            self._in_cell = False
            self._parts.append(" |")
        elif tag == "tr":
            self._end_row()
        elif tag == "table" or re.fullmatch(r"h[1-6]", tag):
            self._parts.append("\n\n")

    def handle_data(self, data: str) -> None:
        if self._in_pre:
            self._code_blocks[-1] += data
        elif not self._in_label and not (data.isspace() and "\n" in data):
            self._parts.append(data.replace("|", "\\|") if self._in_cell else data)

    def markdown(self) -> str:
        """Devolve o Markdown, sem linhas em branco em excesso fora dos blocos de código."""
        text = re.sub(r"\n{3,}", "\n\n", "".join(self._parts)).strip()
        return re.sub(r"\0(\d+)\0", lambda match: self._code_blocks[int(match.group(1))], text) + "\n"

    def _start_code(self, css_class: str) -> None:
        if not self._in_pre:
            self._parts.append("`")
            return
        match = re.search(r"language-([\w+-]+)", css_class)
        self._language = match.group(1) if match else ""

    def _end_pre(self) -> None:
        self._in_pre = False
        code = self._code_blocks[-1].rstrip("\n")
        self._code_blocks[-1] = f"```{self._language}\n{code}\n```"
        self._parts.append(f"\n\n\0{len(self._code_blocks) - 1}\0\n\n")

    def _start_list(self, tag: str, attributes: dict[str, str | None]) -> None:
        if not self._lists:
            self._parts.append("\n")
        kind = "task" if attributes.get("data-type") == "taskList" else tag
        self._lists.append([kind, 0])

    def _start_item(self, attributes: dict[str, str | None]) -> None:
        self._paragraphs_in_block = 0
        kind = self._lists[-1][0] if self._lists else "ul"
        if kind == "task" or attributes.get("data-type") == "taskItem":
            self._parts.append("\n- [x] " if attributes.get("data-checked") == "true" else "\n- [ ] ")
        elif kind == "ol":
            self._lists[-1][1] += 1
            self._parts.append(f"\n{self._lists[-1][1]}. ")
        else:
            self._parts.append("\n- ")

    def _start_paragraph(self) -> None:
        inside = bool(self._lists) or self._in_quote or self._in_cell
        if not inside:
            self._parts.append("\n\n")
            return
        if self._paragraphs_in_block:
            self._parts.append("\n> " if self._in_quote else " ")
        self._paragraphs_in_block += 1

    def _start_table_part(self, tag: str) -> None:
        if tag == "table":
            self._table_rows = 0
            self._parts.append("\n")
        elif tag == "tr":
            self._table_cells = 0
            self._parts.append("\n|")
        else:
            self._in_cell = True
            self._paragraphs_in_block = 0
            self._table_cells += 1
            self._parts.append(" ")

    def _end_row(self) -> None:
        if self._table_rows == 0:
            self._parts.append("\n|" + "---|" * self._table_cells)
        self._table_rows += 1
