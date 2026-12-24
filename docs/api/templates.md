---
description: API reference for wybthon.templates, covering html(), which turns a t-string into a node, and TemplateError.
---

# `wybthon.templates` { #wybthon.templates }

[`html`][wybthon.html] turns a t-string into a node. For the syntax and the markup rules, see [Templates](../concepts/templates.md).

| Name | Description |
| --- | --- |
| [`html`][wybthon.html] | `html(template)`: the node for a `t"..."` literal. |
| [`TemplateError`][wybthon.TemplateError] | A `ValueError` for markup that's malformed or that the HTML parser would rewrite. |

```python
from wybthon import component, html


@component
def Price(amount: float, currency: str = "$"):
    return html(t'<span class="price">{currency}{amount:.2f}</span>')
```

- `html` takes a t-string and nothing else. An f-string or a `str` isn't a template, which is also why text from a user can't turn into markup.
- In a compiled module, the [compiler](compiler.md) replaces each `html(t"...")` call with the literal's ready-made template, so nothing is parsed at run time.
- In a REPL or under `exec`, `html` compiles a literal the first time it sees it, then reuses the result. There, an expression such as `{count()}` has already been evaluated, so dev mode raises `TemplateError` instead of rendering markup that would never update. See [Templates that weren't compiled](../concepts/compiler.md#templates-that-werent-compiled).

## Reference

::: wybthon.templates
    options:
      members:
        - html
        - TemplateError

## Next steps

- [Templates](../concepts/templates.md): the guide, with examples you can run.
- [Compiler](compiler.md): what happens to each interpolation.
- [VNode](vnode.md): the node type, and `h()` for markup built in code.
