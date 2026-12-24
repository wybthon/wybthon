---
description: "Reference for wybthon.compiler: compile a module's templates and components from Python, and manage the import hook."
---

# `wybthon.compiler` { #wybthon.compiler }

The compiler makes the expressions in your templates reactive before a module runs. It works by itself in every normal setup, so you import this module only to compile source code that you create at run time, or to see what the compiler produces. [Concepts: The compiler](../concepts/compiler.md) explains its rules.

```python
from wybthon.compiler import compile_source

source = """
from wybthon import create_signal, html

count, set_count = create_signal(2)
view = html(t"<p>{count() * 2}</p>")
"""

namespace = {}
exec(compile_source(source, "generated.py"), namespace)  # {count() * 2} is reactive.
```

| Name | Description |
| --- | --- |
| [`compile_source`][wybthon.compiler.compile_source] | `compile_source(source, filename)`: a code object, ready for `exec`. |
| [`transform`][wybthon.compiler.transform] | `transform(tree, filename="<unknown>", source="")`: rewrite a parsed module in place and return it. Pass the result to `ast.unparse` to read it. |
| [`install`][wybthon.compiler.install], [`uninstall`][wybthon.compiler.uninstall] | Add or remove the hook that compiles modules as they're imported. `import wybthon` adds it. |
| [`is_dynamic`][wybthon.compiler.is_dynamic] | Whether an expression contains a call, an attribute access, or a subscript. |
| [`defers`][wybthon.compiler.defers] | Whether the compiler would make a getter of an expression in a given position. |
| [`is_candidate`][wybthon.compiler.is_candidate] | Whether a module's source might need compiling. The hook uses it to skip the rest. |
| `COMPILER_TAG` | The tag in the names of cached files (`*.opt-wyb4.pyc`). It changes when the compiler's output does. |

- The compiler finds `html`, `component`, and the flow controls through a module's imports, aliases included, so a function of your own that happens to be called `html` is left alone. Star imports aren't recognized.
- A mistake in a template or a component definition raises a `SyntaxError` with the file and line.

## Reference

::: wybthon.compiler

## Next steps

- [Concepts: The compiler](../concepts/compiler.md)
- [Templates](templates.md): what `html` does with a compiled template
- [Dev server (CLI)](dev.md): `wyb build`, `wyb dev`, and `wyb run`
