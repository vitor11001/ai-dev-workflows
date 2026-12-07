"""Conversão entre o Markdown das issues e o HTML do editor do Plane."""

import pytest

from plane_mcp.content import count_task_items, html_to_markdown, markdown_to_html, unsupported_elements

FULL_ISSUE = """## Contexto

Texto com **negrito**, *itálico*, `código` e [link](https://exemplo.com/a?b=1&c=2).

- **item com `código`**
- outro

1. primeiro
2. segundo

- [ ] pendente
- [x] feito

> citação

| Campo | Valor |
|---|---|
| a | b \\| c |

---

```python
# não é título

x = "**não é negrito**"


y = 1 < 2
```

### Fim
"""


def test_round_trip_preserves_everything() -> None:
    """Ida e volta devolve o mesmo Markdown."""
    assert html_to_markdown(markdown_to_html(FULL_ISSUE)) == FULL_ISSUE
    assert unsupported_elements(markdown_to_html(FULL_ISSUE)) == []


def test_checklist_uses_plane_task_items() -> None:
    """Checklist vira taskItem, inclusive com item vazio."""
    html = markdown_to_html("- [ ] a\n- [x] b\n- [ ]\n")
    assert count_task_items(html) == 3
    assert html.count('data-checked="true"') == 1


def test_bold_around_code() -> None:
    """Negrito que contém código continua negrito."""
    assert markdown_to_html("**usa `x`**") == "<p><strong>usa <code>x</code></strong></p>"


@pytest.mark.parametrize("url", ["javascript:alert(1)", "data:text/html,x", "file:///etc/passwd"])
def test_unsafe_link_stays_text(url: str) -> None:
    """Só http, https e mailto viram link."""
    assert "<a" not in markdown_to_html(f"[x]({url})")


def test_raw_html_is_escaped() -> None:
    """HTML no Markdown vira texto, dentro e fora de código."""
    html = markdown_to_html('<script>a</script>\n\n`<b>`\n\n[x](https://a.com/"onclick=)')
    assert "<script" not in html and "<b>" not in html and '"onclick' not in html


@pytest.mark.parametrize("text", ["- [ ]", "* [x]", "|---|", "|", "```", "```python\nsem fim", "#", ">", "- ", "1.", "---", ""])
def test_malformed_input_terminates(text: str) -> None:
    """Entrada incompleta não trava nem quebra."""
    assert isinstance(markdown_to_html(text), str)


def test_wrapped_list_item_stays_single() -> None:
    """Item quebrado em duas linhas continua um item."""
    assert markdown_to_html("- começo\n  continuação\n- outro") == (
        "<ul><li><p>começo continuação</p></li><li><p>outro</p></li></ul>"
    )


def test_spaced_ordered_list_keeps_numbering() -> None:
    """Linha em branco entre itens não reinicia a lista."""
    assert markdown_to_html("1. a\n\n2. b").count("<ol>") == 1


@pytest.mark.parametrize(("html", "found"), [
    ('<p>a</p><image-component src="x"></image-component>', ["imagem"]),
    ('<p><img src="x"><img src="y"></p>', ["imagem"]),
    ('<p><mention-component id="x"></mention-component></p>', ["menção"]),
    ("<ul><li><p>a</p><ul><li><p>b</p></li></ul></li></ul>", ["lista aninhada"]),
    ("<p><u>a</u></p>", ["<u>"]),
    ('<p class="x">a</p><ul data-type="taskList"><li data-type="taskItem"><label><input><span></span></label>'
     "<div><p>a</p></div></li></ul><hr>", []),
])
def test_unsupported_elements(html: str, found: list[str]) -> None:
    """Aponta o que a conversão perderia, sem acusar o que ela preserva."""
    assert unsupported_elements(html) == found


def test_multi_paragraph_quote_and_item() -> None:
    """Parágrafos seguidos dentro de citação e item não se colam."""
    assert html_to_markdown("<blockquote><p>a</p><p>b</p></blockquote>") == "> a\n> b\n"
    assert html_to_markdown("<ul><li><p>a</p><p>b</p></li></ul>") == "- a b\n"
