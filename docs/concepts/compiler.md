---
description: "What Wybthon's compiler changes in your modules, the rule it follows, where it runs, and how to see its output."
---

# The compiler

Wybthon's compiler is why `{count() * 2}` updates. It rewrites your modules just before they run, turning each expression in a template that could change into a small function that Wybthon can call again. You don't call it, configure it, or need to know about it to write components. Read this page when a template doesn't behave as you expect, or when you're curious.

Here's a component:

```python
@component
def Counter(step: int = 1):
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + step)

    return html(t"<button onclick={increment}>{count()} doubled is {count() * 2}</button>")
```

And here's what the compiler turns it into, with the generated names shortened:

```python
def Counter(props, /):
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + props.step)

    return template_0.render((increment, lambda: count(), lambda: count() * 2))


@component
@compiled.props(Counter)
def Counter(step: int = 1): ...
```

It did three things:

- **Expressions became functions.** `count()` and `count() * 2` are now lambdas, called *getters* in these docs. Wybthon runs each one, records what it read, and runs it again when that changes.
- **The markup was parsed.** `template_0` holds the parsed HTML and code that builds it, so the browser never parses your template.
- **The parameter became a prop.** Each read of `step` asks for the parent's current value.

## Try it

Edit the expression to see what the compiler makes of it inside `<p>{...}</p>`. Try `count`, `"hi"`, `price():.2f`, or `Show(count() > 5, html(t"<b>Big</b>"))`.

```python live title="inspect_compiler.py"
import ast

from wybthon import component, create_signal, html, render
from wybthon.compiler import transform

SOURCE = """
from wybthon import Show, component, html

def view():
    return html(t'''<p>{%s}</p>''')
"""


def compiled(expression):
    try:
        tree = transform(ast.parse(SOURCE % expression))
    except SyntaxError as error:
        return error.msg
    call = tree.body[-1].body[0].value
    return ast.unparse(call.args[0].elts[0])


@component
def Inspector():
    source, set_source = create_signal("count() * 2")

    def edit(event):
        set_source(event.target.value)

    return html(t"""
      <label>Expression <input value={source()} oninput={edit}></label>
      <pre>{compiled(source())}</pre>
    """)


render(Inspector(), "#app")
```

## The rule: dynamic or static

An expression is **dynamic** when it contains a call, an attribute access, or a subscript, not counting what's inside a lambda. A component parameter is dynamic, too. Everything else, such as another plain name, a constant, or a lambda, is **static** and is passed along as it is.

The reasoning is that a name can't change by itself, but a call, an attribute, or an item can read a signal, a store, or a prop.

What a dynamic expression becomes depends on where it sits:

| Position | Example | What the compiler does |
| --- | --- | --- |
| Content | `<p>{count() * 2}</p>` | Makes it a getter. |
| A call as content | `{Show(count() > 5, ...)}` | Prepares the call's arguments; see [Calls in a child position](#calls-in-a-child-position). |
| Attribute | `<li class={row_class(id)}>` | Makes it a getter. |
| Part of an attribute | `<div class="card {kind()}">` | Makes that part a getter. |
| Component tag attribute | `<{Card} title={user().name}>` | Makes it a getter, which `Card` reads as `title`. |
| Nested template | `{html(t"<b>{name()}</b>")}` | Compiles the inner template in place. |
| Event handler or `ref` | `onclick={make_handler(id)}` | Nothing. It's evaluated once. |
| Spread | `<input {attrs}>` | Nothing. It's evaluated once. |
| The component in a tag | `<{views["card"]}>` | Nothing. It's evaluated once. |

On a component tag, the event handler row covers any attribute named like a handler (`on_close`, `onClose`).

A conversion or a format spec is part of the expression: `{price():.2f}` formats the new value each time.

Static expressions keep their ordinary meaning, and some of them are reactive anyway. A signal or memo placed without calling it (`{count}`) updates like `{count()}`, and so does a lambda (`{(lambda: count() * 2)}`).

The rule looks only at syntax, so it sometimes makes a getter for an expression that can't change, such as `{item.name}` on a plain object. That costs little. For an expression with no calls, Wybthon runs the getter once, sees that it read nothing reactive, and keeps only the value.

## Calls in a child position

`{Card(title=user().name)}` and `{badge(user())}` look alike, but one builds a component and the other calls a function. A naming convention can't settle it (`Decimal(...)` is capitalized, too), so the compiler prepares both forms and Wybthon picks one when the template is created:

- **The callee is a component or a built-in** such as [`Show`][wybthon.Show] or [`For`][wybthon.For]. It's called once, and each dynamic argument arrives as a getter, the same as with `<{Card} title={user().name}>`. Nested calls get the same treatment, so `{Errored(Loading(...))}` works as you'd expect. Where a built-in takes a callback, as in `{For(rows(), make_row(kind))}`, the argument is evaluated once.
- **It's any other function.** The whole call becomes one expression that runs again when something it read changes.

This applies when the callee is a name (`Card`, `badge`) or a dotted name that ends with a capital (`ui.Card`), and the call has arguments. A method call such as `{item.upper()}`, or a call with no arguments such as `{Header()}`, is an ordinary dynamic expression.

## Component parameters

In a function decorated with [`component`][wybthon.component], each read of a parameter becomes a read of the component's props, which returns the parent's current value and records the read. That's why a parameter stays reactive in the markup, in memos, in effects, and in handlers, and when you pass it on to a child (`<{Badge} label={title} />`). A read at the top level of the body still runs once; [Components](components.md) covers what that means and how to do it on purpose.

The rewrite follows Python's scoping rules. Nested functions, lambdas, and comprehensions see the parameter, unless they bind the same name themselves. Annotations are left alone.

Your original `def` line stays, with an empty body, so type checkers, `inspect`, and the dev-mode prop checks still see the real signature. The docstring stays, too. A component with no parameters needs no change and gets none.

[`is_static`][wybthon.is_static] is part of this: `is_static(title)` asks whether the parent passed a plain value, so the compiler rewrites it into a question about the prop instead of a read of its value.

## Lazy branches

Python evaluates arguments before a call, so in `Show(open(), Dialog())`, the dialog would be built even while it's hidden. The compiler prevents that. When the content or fallback of a flow control is written as markup or a component call, it's wrapped in a function and built only when it shows:

```python
Show(open(), Dialog(title=name()), fallback=html(t"<p>Closed</p>"))

# compiles to, roughly:
Show(open(), lambda: Dialog(title=name()), fallback=lambda: template_0.render(()))
```

| Flow control | Lazy arguments |
| --- | --- |
| [`Show`][wybthon.Show], [`Match`][wybthon.Match] | Content (second positional argument or `children=`), and `Show`'s `fallback` |
| [`Switch`][wybthon.Switch] | `fallback` |
| [`Loading`][wybthon.Loading], [`Errored`][wybthon.Errored], [`client_only`][wybthon.client_only] | Content (first positional argument or `children=`) and `fallback` |

"A component call" here means a call whose name is capitalized, ignoring leading underscores: `Dialog(...)`, `ui.Dialog(...)`, `_Dialog(...)`. Anything else (a name, a lambda, or a call such as `render_rows()`) is passed as you wrote it. You can always pass your own zero-argument function to make a branch lazy.

Content is built right away, not lazily, in these places:

- In the tag form, `<{Show} when={...}>content</{Show}>`.
- At module level and directly in a class body, where a delayed call could see different names.
- Where a local function or variable hides the imported name, such as your own nested `def Show(...)`.

## Captured names

A getter runs later, and by then a loop variable has moved on. The compiler handles the usual late-binding surprise by capturing such names when it creates the getter:

```python
def rows(items):
    out = []
    for item in items:
        out.append(html(t"<li>{item.name}</li>"))  # lambda *, item=item: item.name
    return out
```

Each row keeps its own `item`. This covers loop and comprehension variables, and any name that's assigned more than once. It applies to lazy branches as well.

## Where it runs

| When you | What gets compiled |
| --- | --- |
| Run `wyb build` or `wyb dev` | Every module in the application directory. A template mistake fails the build. |
| Run `wyb run script.py` | The script and everything it imports. |
| Run pytest | Test modules and `conftest.py`, through a plugin that's installed with Wybthon. Turn it off with `-p no:wybthon`. |
| Import a module after `import wybthon` | The module, through an import hook. This also covers prerendering and the server. |

The hook leaves the standard library alone and compiles only source files that mention `wybthon` along with a template, `component`, or a flow control name. It caches the result next to Python's own bytecode with a tag of its own (`views.cpython-314.opt-wyb4.pyc`), so compiled and plain versions never mix.

`wyb build` also ships the compiled bytecode when it can, so the browser compiles nothing; see [Deployment](../guides/deployment.md#bytecode).

For source code you create at run time, use [`compile_source`][wybthon.compiler.compile_source]. It returns a code object ready for `exec`.

## Templates that weren't compiled

If a template reaches [`html`][wybthon.html] without having been compiled, Python has already evaluated `{count() * 2}` to a number that can never update. Rather than show you a frozen page, dev mode raises a [`TemplateError`][wybthon.TemplateError]:

```text
wybthon.templates.TemplateError: {count() * 2} was evaluated once instead of becoming
reactive, because this template wasn't compiled. Templates compile automatically in
modules imported after wybthon, in wyb build and wyb dev, and under pytest; run a
script with `wyb run script.py`, or wrap the expression in a lambda.
  in template: t'<p>{...}</p>'
```

An uncompiled component that takes parameters raises a `TypeError` with the same advice. These are the usual causes:

- **You ran `python script.py`.** Python compiles the main script itself. Use `wyb run script.py`.
- **The module was the first one to import Wybthon.** The hook compiles modules that are imported *after* `import wybthon` has run, so the very first one is missed. Import `wybthon` earlier, for example in your entry point or `conftest.py`.
- **The module uses `from wybthon import *`.** The compiler finds `html`, `component`, and the rest by their imports, and it doesn't see through a star import. Import the names you use, or use `import wybthon` and write `wybthon.html(...)`.
- **The template isn't written inside the `html(...)` call.** `page = t"..."; html(page)` isn't compiled. Put the t-string in the call.
- **You're in the REPL or using `exec`.** Compile the source with `compile_source` first.

A lambda, as in `{(lambda: count() * 2)}`, is reactive with or without the compiler.

## Errors it reports

Because the compiler parses your markup, mistakes surface when the module is imported or built, with the file and line:

```text
  File "app/views.py", line 5
    return html(t"<i>{count()} <input>")
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
SyntaxError: Unclosed tag <i>
  in template: t'<i>{...} <input>'
```

It also checks component definitions. These are all a `SyntaxError`:

| In a component | Why |
| --- | --- |
| Assigning to a parameter, or rebinding it with `+=`, `del`, a `for` target, an import, `global`, or `nonlocal` | Props are read-only. Use a new name, or a signal for something that changes. |
| `*args` | Content arrives in a `children` parameter. |
| Positional-only parameters (`/`) | Props are passed by name. |

## Limitations

- **The component in `{Card(...)}` is looked up once.** Reassigning `Card` later changes nothing. Use [`dynamic`][wybthon.dynamic] to switch components reactively.
- **`await`, `yield`, and `:=` are left alone.** Moving them into a lambda would change what they mean, so an expression that contains one is evaluated once.
- **Type checkers can't see inside the markup.** `{Card(title=user().name)}` is ordinary Python and is checked, but the attributes in `<{Card} title={...} />` aren't. [`wyb check`](../guides/typing.md#checking-tag-props-with-wyb-check) covers those.

Tracebacks aren't affected: generated functions keep the line numbers of the expressions they came from.

## See a whole module's output

[`transform`][wybthon.compiler.transform] rewrites a parsed module in place, so you can print what any source becomes:

```python
import ast

from wybthon.compiler import transform

source = """
from wybthon import html

def view(count):
    return html(t"<p>{count()}</p>")
"""

print(ast.unparse(transform(ast.parse(source))))
```

At the top of the output are three things the example at the start of this page left out:

- `import wybthon._compiled as __wybthon__`, the helpers that compiled code calls.
- `__wybthon_m0__`, a function that builds the template. It clones the parsed HTML and connects each getter to its place.
- `__wybthon_t0__`, the template itself, whose `render` method takes one value per expression.

All generated names start with `__wybthon`, so they can't collide with yours.

## Next steps

- Read [Templates](templates.md) for the markup syntax.
- Read [Components](components.md) for how parameters behave.
- Read [Virtual DOM](vdom.md) for what happens after a getter runs.
- Browse the [`wybthon.compiler`](../api/compiler.md) API reference.
