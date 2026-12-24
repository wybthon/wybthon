"""Syntax highlighting for the HTML inside `t"..."` templates.

Pygments colors a template string as one long string. `TemplatePythonLexer`
reads the markup in it as HTML instead: tags, attributes, and values get tokens
of their own, and the interpolations stay Python. `install` makes it the lexer
for every `python` code block, including the ones mkdocstrings renders.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

from pygments.lexers import _mapping
from pygments.lexers.python import PythonLexer
from pygments.token import Comment, Name, Operator, Punctuation, String, Text, Whitespace

# Pygments loads every name listed here as a lexer.
__all__ = ["TemplatePythonLexer"]

_TEXT = re.compile(r"(?P<comment><!--.*?(?:-->|$))|(?P<doctype><![^>]*>)|(?P<open></?)|(?P<text>[^<]+)", re.S)
_TAG = re.compile(
    r"""(?P<space>\s+)|(?P<close>/?>)|(?P<equals>=)|(?P<quote>["'])|(?P<name>[^\s=>/"']+)|(?P<other>.)""", re.S
)


class _Markup:
    """The HTML tokenizer's state, which carries over the interpolations in a template."""

    def __init__(self) -> None:
        self.state = "text"  # "text", "open" (just after `<`), "tag", or a quote character

    def interpolate(self) -> None:
        if self.state == "open":  # `<{Component}`
            self.state = "tag"

    def tokens(self, text: str) -> Iterator[tuple[Any, str]]:
        position = 0
        while position < len(text):
            if self.state in ("'", '"'):
                end = text.find(self.state, position)
                stop = len(text) if end < 0 else end + 1
                if end >= 0:
                    self.state = "tag"
                yield String, text[position:stop]
                position = stop
                continue
            match = (_TEXT if self.state == "text" else _TAG).match(text, position)
            assert match is not None
            position = match.end()
            value, kind = match.group(), match.lastgroup
            if kind == "text":
                yield (Whitespace if value.isspace() else Text), value
            elif kind in ("comment", "doctype"):
                yield Comment, value
            elif kind == "open":
                self.state = "open"
                yield Punctuation, value
            elif kind == "close":
                self.state = "text"
                yield Punctuation, value
            elif kind == "name":
                yield (Name.Tag if self.state == "open" else Name.Attribute), value
                self.state = "tag"
            elif kind == "quote":
                self.state = value
                yield String, value
            elif kind == "equals":
                yield Operator, value
            else:
                yield (Whitespace if kind == "space" else Punctuation), value


class _Template:
    def __init__(self) -> None:
        self.quote = ""
        self.markup = _Markup()
        self.expression = False


class TemplatePythonLexer(PythonLexer):
    """Python whose template strings are highlighted as HTML."""

    name = "Python with templates"

    def get_tokens_unprocessed(self, text: str, stack: Any = ("root",)) -> Iterator[tuple[int, Any, str]]:
        """Relabel the string tokens of each template as the HTML they hold."""
        templates: list[_Template] = []
        for index, token, value in super().get_tokens_unprocessed(text, stack):
            current = templates[-1] if templates else None
            if token is String.Affix and "t" in value.lower():
                templates.append(_Template())
            elif current is None or (current.expression and token is not String.Interpol):
                # Pygments leaves the names of components and calls plain.
                if token is Name and value[0].isupper() and not value.isupper():
                    token = Name.Class
                elif token is Name and text.startswith("(", index + len(value)):
                    token = Name.Function
            elif not current.quote:
                current.quote = value
            elif current.expression:
                current.expression = not value.endswith("}")
            elif token in String and value == current.quote:
                templates.pop()
            elif token is String.Interpol and value == "{":
                current.markup.interpolate()
                current.expression = True
            elif token in String:
                for kind, part in current.markup.tokens(value):
                    yield index, kind, part
                    index += len(part)
                continue
            yield index, token, value


def install() -> None:
    """Make `TemplatePythonLexer` the lexer Pygments finds for `python`."""
    aliases, filenames, mimetypes = _mapping.LEXERS["PythonLexer"][2:]
    _mapping.LEXERS["PythonLexer"] = (__name__, TemplatePythonLexer.name, aliases, filenames, mimetypes)
