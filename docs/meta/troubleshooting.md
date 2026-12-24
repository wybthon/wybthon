---
description: Fix common Wybthon errors. Find the message or symptom, see what causes it, and copy the fix.
---

# Troubleshooting

Find your error message or symptom below. Each entry gives the cause and the fix. If something fails with no message, look in the browser console first: errors from Python show there with a traceback.

## Installing and importing

### `pip` can't install Wybthon, or a `t"..."` string is a syntax error { #python-version }

Wybthon needs **Python 3.14**. Install it (`uv python install 3.14`, for example), create a new virtual environment with it, and install again.

### `cannot import name ... from 'wybthon'` { #cannot-import-name }

Some parts live in their own modules:

| Import | From |
| --- | --- |
| `Route`, `create_router`, `navigate`, `use_params`, `query` | `wybthon.router` |
| `form_state`, `bind_text`, `on_submit` | `wybthon.forms` |
| `render_to_string`, `render_to_stream` | `wybthon.server` |
| `VirtualFor` | `wybthon.virtual` |
| `map_cooperative` | `wybthon.scheduling` |
| `h` | `wybthon.vnode` |

If the name is in an older tutorial, it may have been removed:

| Removed | Use |
| --- | --- |
| `div`, `p`, `button`, and other element functions | An [`html`][wybthon.html] template |
| `Link` | A plain `<a href="/path">`, with [`use_link_state`][wybthon.router.use_link_state] to style the active one |
| `Router(routes)` | [`create_router(routes)`][wybthon.router.create_router], and then `router()` |
| `use_query`, `use_hash`, `current_path` | [`use_search_params`][wybthon.router.use_search_params], [`use_location`][wybthon.router.use_location] |
| `prop(0)`, `prop(default=0)` | An ordinary default, such as `count: int = 0` |

The [changelog](changelog.md) says when each one changed.

## Templates

### `... was evaluated once instead of becoming reactive, because this template wasn't compiled` { #not-compiled }

```text
TemplateError: {count() * 2} was evaluated once instead of becoming reactive, because this
template wasn't compiled.
```

Components fail in the same way:

```text
TypeError: Component Counter takes props as parameters, which only Wybthon's compiler makes
reactive, and its module wasn't compiled.
```

Wybthon compiles templates and components as their module is imported, and this module was loaded some other way. Find your case:

| What you did | What to do |
| --- | --- |
| Ran `python script.py` | Run `wyb run script.py` |
| Imported your module before anything imported `wybthon` | Import `wybthon` first |
| Imported an application module at the top of a test | Add `import wybthon` to `conftest.py`. See [Testing](../guides/testing.md#set-up-the-project). |
| Typed a template at a prompt, or passed it to `exec` or `runPython` | Move it to a module, or call [`compile_source`][wybthon.compiler.compile_source] on the code first |
| Used `from wybthon import *` | Import the names you use. The compiler looks for them by name. |

### `name '__wybthon__' is not defined` { #missing-runtime }

A module that has no `@component` and no `html(t"...")` can hit [a compiler bug](https://github.com/wybthon/wybthon/issues/89) when it passes a component call to a control, as in `Loading(Home(), fallback="Loading...")`. Move that call into a component:

```python
@component
def App():
    return Loading(Home(), fallback="Loading...")


def app():
    return App()
```

### `t-string: lambda expressions are not allowed without parentheses` { #bare-lambda }

Python reads the colon in `{lambda: save()}` as the start of a format. Name the handler, or add parentheses:

```python
from wybthon import create_signal, html

is_open, set_open = create_signal(True)


def close():
    set_open(False)


html(t"<button onclick={close}>Close</button>")
html(t"<button onclick={(lambda: set_open(False))}>Close</button>")
```

Values don't need a lambda. `{count() * 2}` stays up to date as written.

### `<tr> can't be a child of <table>`, and other markup errors { #markup-errors }

A browser rearranges some invalid HTML without telling you. Wybthon rejects it, with the file and line:

| Message | Fix |
| --- | --- |
| `<tr> can't be a child of <table> (add a <tbody>)` | Put the rows in a `<tbody>` |
| `<div> can't be inside <p>` | Use a `<div>` outside, or a `<span>` inside |
| `<a> can't be nested inside another <a>` | Take one link out. The same goes for buttons and forms. |
| `Closing tag </div> doesn't match <span>` | Close the inner element first |
| `<textarea> takes static text only` | Set its value with `value={text()}` |

[Templates](../concepts/templates.md) has the complete rules.

### `Write the event handler 'onClick' as onclick-style HTML` { #onclick }

Templates use HTML's names: `onclick`, `oninput`, `onkeydown`. `on:click` attaches a listener straight to the element.

### `class_` or `html_for` shows up in the page { #python-attribute-names }

In a template, write HTML's names: `class`, `for`, and `aria-label`. The Python spellings are for props you build in code, for [`h`][wybthon.vnode.h] or a spread such as `<input {attrs}>`.

### An attribute says `disabled="false"` { #boolean-attributes }

The value is the string `"false"`, and any string turns a boolean attribute on. Pass `False` or `None` to remove the attribute.

## Components and props

### `got unexpected prop(s)`, or `is missing required prop(s)` { #props }

The call doesn't match the component's parameters. Check the spelling first. Then:

- For content between tags, declare `children: Children = None`.
- To accept any other attribute, declare `**rest`.
- To make a prop optional, give it a default.
- If the unexpected prop is `key`, remove it. To start a component over when a value changes, use `{Show(doc_id(), lambda current: Editor(doc_id=current), keyed=True)}`.

[`wyb check`](../guides/typing.md#checking-tag-props-with-wyb-check) finds these mistakes before you run the app.

### `'title' is a component parameter, which is a read-only prop` { #read-only-props }

A component can't assign to its props. Give the new value its own name, in a memo so that it stays up to date:

```python
from wybthon import component, create_memo, html


@component
def Greeting(name: str):
    clean = create_memo(lambda: name.strip())
    return html(t"<p>Hello, {clean()}</p>")
```

### `can't take *args`, or `can't take positional-only parameters` { #component-signature }

Tags pass props by name, so a component's parameters need names. Replace `*args` with `children: Children = None`, and remove a `/`.

### The page doesn't update when a prop or signal changes { #read-once }

A component's body runs once, so a value read there never changes. In dev mode, Wybthon warns about it:

```text
WybthonWarning: Component Card read reactive value prop 'title' at the top level of its body.
```

Move the read into the markup, or into a memo:

```python
from wybthon import component, create_memo, html


@component
def Card(title: str):
    frozen = title.upper()  # never updates
    heading = create_memo(lambda: title.upper())  # updates

    return html(t"<h2 title={title}>{heading()}</h2>")  # both update
```

To read a value once on purpose, such as an initial value, say so: `create_signal(untrack(lambda: initial))`.

### A callback prop is called too early { #callback-props }

`onclick={save(id)}` calls `save` right away. Pass a function: `onclick={(lambda: save(id))}`, or a named one.

If you pass a signal or a memo to a component and want the accessor itself, not its value, annotate the parameter as `Accessor[int]` or another callable type. See [Typing](../guides/typing.md#callbacks-and-accessors).

## Signals and effects

### A signal has its old value right after I set it { #staged-writes }

Writes apply together when the event handler finishes. To build on a pending write, pass a function: `set_count(lambda n: n + 1)`. In a test or a script, call [`flush`][wybthon.flush] after writing.

### `Cannot write a signal inside a tracking scope` { #write-in-scope }

A memo or an expression in markup set a signal. That can loop forever, so dev mode raises [`WriteInScopeError`][wybthon.WriteInScopeError]. Calculate the value with [`create_memo`][wybthon.create_memo] instead of storing it. If the write really is a side effect, do it in an event handler, an [`action`][wybthon.action], or the second function of [`create_effect`][wybthon.create_effect].

### `reactive update did not stabilize` { #did-not-stabilize }

An effect changes something that it depends on, so it keeps running. Usually, the value should be a memo and the effect shouldn't exist. If you need the effect, make sure that its first function doesn't read what its second function writes.

### An effect didn't run { #effect-timing }

Effects first run on the next flush, after the page has updated. In a test, call [`flush`][wybthon.flush]. If an effect ran once and never again, check that its first function reads the signal: only those reads are tracked.

### `For received a plain list` { #plain-list }

[`For`][wybthon.For] was called in Python code with a list, which can't tell it about changes. Pass the accessor, `For(items, row)`, or move the call into a template: `{For(items(), row)}`.

### `Async computation has no value yet` { #not-ready }

A handler, a script, or the body of a component read an async memo before its data arrived, which raises [`NotReadyError`][wybthon.NotReadyError].

- **In markup,** read it inside a [`Loading`][wybthon.Loading]. Without one, the spot stays empty until the data arrives.
- **In an async function,** `await resolve(user)`.
- **In a handler,** `latest(user)` returns `None` while there's no value.

### `use_context(...) found no provider above the caller` { #no-provider }

The component isn't inside the provider, or the context was read outside a component. Wrap an ancestor in `Theme(value, ...)`, read the context in the component's body, or give the context a default: `create_context("light")`.

## Events and elements

### A handler never runs { #handler-never-runs }

- **Check the name.** `onclik={save}` listens for an event called `clik`.
- **Check whether the event reaches the element.** `focus`, `blur`, `mouseenter`, and `scroll` go only to the element they happen on. To hear about a child's focus, use `onfocusin`.
- **Check the element.** A disabled button doesn't send clicks.
- **Check the console.** A handler that raises is logged there, and the page keeps working.

### `ref.current` is `None` { #ref-is-none }

The element doesn't exist until the component is on the page. Read the ref in [`on_settled`][wybthon.on_settled], an effect, or an event handler, and not in the body.

## Building and serving

### The page stays on "Loading..." { #stuck-loading }

The console has the reason. If it's a network error for `pyodide.mjs`, the browser can't reach `cdn.jsdelivr.net`. Allow it, or host Pyodide yourself and set `pyodide-url` in `wybthon.toml`. If it's a Python traceback, your application raised an error as it started.

### `has no wybthon.toml` { #no-project }

`wyb dev` and `wyb build` work on a project. Run them in its directory, pass `--dir`, or create one with `wyb init`. In the wrong directory, `wyb build` says `app-dir must name a directory inside the project`.

### `wyb dev` doesn't update the page { #no-updates }

Look for `Build failed` in the terminal. [Dev server](../guides/dev-server.md#when-something-goes-wrong) lists the other causes.

### Prerendering fails with an `ImportError` { #prerender-import }

The build runs your app in ordinary Python, where there's no `js` or `pyodide` module. Import them inside the functions that use them.

### Reloading a page returns 404 in production { #deep-links }

The host looks for a file at that address. Tell it to serve `200.html` instead. See [Deployment](../guides/deployment.md#deploy-to-a-static-host).

### Warnings disappeared after deploying { #no-warnings }

Production builds skip the development checks. Reproduce the problem with `wyb dev`.

## Still stuck?

Write the smallest component that shows the problem. A [test](../guides/testing.md) or the [playground](../playground.md) works well for this. Then [open an issue](https://github.com/wybthon/wybthon/issues/new) with that code, what you expected, and what happened.

## Next steps

- Browse common questions: [FAQ](faq.md).
- Learn when expressions run: [Reactivity](../concepts/reactivity.md).
- Look up what each warning means: [Warnings](../api/warnings.md).
