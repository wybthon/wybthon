---
description: Short answers about Wybthon, covering production readiness, Python versions, packages, performance, props, state, and building apps.
---

# FAQ

Short answers, with links to the pages that say more. If something isn't working, start with [Troubleshooting](troubleshooting.md).

## About Wybthon

### Is it ready for production? { #production }

Not yet. Wybthon is at version 0.x, and a minor release can change or remove an API. It's a good fit for prototypes, internal tools, and learning. If you ship something with it, pin the exact version, and read the [changelog](changelog.md) before upgrading.

### Why write a web interface in Python? { #why-python }

So that you can use what you already know and have. The language, your own modules, and packages such as NumPy and pandas all work in the browser, next to the page they feed. An app can also analyze a file without sending it to a server.

### What does it cost? { #startup-cost }

Startup time. A page has to download and start Python, which takes most of a second on a first visit even from a warm cache, and about a tenth of that on later visits. [Prerendering](../guides/deployment.md#prerendering) shows the page's content in the meantime. If a page needs to respond the instant it appears, use JavaScript.

### How is it related to SolidJS? { #solid }

It follows SolidJS 2.0's design: components run once, signals update the exact places that read them, and a compiler keeps the expressions in your markup up to date. The syntax is Python. See [Migrating from Solid](../guides/migrating-from-solid.md), or [from React](../guides/migrating-from-react.md).

### Why is there a virtual DOM? { #virtual-dom }

Crossing between Python and JavaScript is slow, so Wybthon collects an update's DOM changes and sends them across together. It doesn't re-render components to find those changes, as React does. See [Virtual DOM](../concepts/vdom.md).

### Which versions of Python and Pyodide does it need? { #versions }

Python 3.14 and Pyodide 314. Markup uses template strings, which arrived in Python 3.14. A project from `wyb init` already pins the right Pyodide.

### Does it run outside the browser? { #outside-the-browser }

Yes. The same components run in ordinary Python for [tests](../guides/testing.md) and for [server rendering](../concepts/server-rendering.md).

## Building apps

### Do I need Node.js or a bundler? { #bundler }

No. `wyb dev` and `wyb build` do everything, and they come with the package. See [Dev server](../guides/dev-server.md) and [Deployment](../guides/deployment.md).

### Can I use packages from PyPI? { #packages }

Yes, if they're pure Python or [built for Pyodide](https://pyodide.org/en/stable/usage/packages-in-pyodide.html), as NumPy and pandas are. Name them in `wybthon.toml`. See [Packages](../guides/deployment.md#packages).

### Can I call JavaScript? { #javascript }

Yes, with `from js import fetch` and the like, inside the function that needs it. See [Pyodide](../guides/pyodide.md#use-browser-apis).

### Can I have a backend in the same project? { #backend }

Yes. Create the project with `wyb init --server`, and mark a function with [`@server_function`][wybthon.server_function]. The browser calls it like any async function, and its body stays on the server. See [Full-stack apps](../concepts/full-stack.md).

### Where are the router and forms? { #modules }

In `wybthon.router` and `wybthon.forms`. The top-level package has only the core. See [Router](../concepts/router.md) and [Forms](../concepts/forms.md).

### Do type checkers understand components? { #type-checking }

Yes, with no plugin. A call such as `Card(title="Hi")` is checked against the component's signature. For component tags, which are inside strings, run `wyb check`. See [Typing](../guides/typing.md).

## Writing components

### Why does my component's body run only once? { #runs-once }

The body sets the component up, and the expressions in its markup stay live. That's why there are no dependency arrays or rules of hooks. It's also why a value that you read in the body doesn't change later. Read it in the markup, or in a [`create_memo`][wybthon.create_memo]. See [Mental model](../concepts/mental-model.md).

### Why does a signal still have its old value after I set it? { #old-value }

Writes apply together, when the event handler finishes. Pass a function to build on a pending write: `set_count(lambda n: n + 1)`. There's no `batch` function, because every write is batched.

### How do I share state between components? { #sharing-state }

Create the signal or store where both can reach it: in a parent that passes it down, in a [context](../concepts/context.md), or at the top of a module. A module-level value is shared by every request on a server, so use a context there.

### How do I fetch data? { #fetching }

Pass an `async def` to [`create_memo`][wybthon.create_memo], and read it inside a [`Loading`][wybthon.Loading]. There's no effect to write and no flag to keep. See [Async and loading](../concepts/async-loading.md).

### How do I reset a component? { #reset }

Show it keyed on a value, and it starts over when the value changes: `{Show(doc_id(), lambda current: Editor(doc_id=current), keyed=True)}`. Components don't take a `key`.

### How do I highlight one row without updating them all? { #selection }

Use a projection, so that each row follows only its own key. [Performance](../guides/performance.md#change-less) has a live example.

### Where did `div(...)` and `p(...)` go? { #element-functions }

Older releases built markup with functions, and [Engine v4](../rfcs/0004-engine-v4.md) removed them. A function's arguments are evaluated before it's called, so Wybthon had no way to keep them up to date. Write an [`html`][wybthon.html] template, or use [`h`][wybthon.vnode.h] when code builds the markup.

## Next steps

- Look up an error message: [Troubleshooting](troubleshooting.md).
- Start building: [Getting started](../getting-started.md).
- See how it looks in practice: [Examples](../examples.md).
