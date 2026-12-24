---
template: home.html
description: Build reactive web apps in pure Python. Wybthon brings SolidJS's fine-grained signals, HTML templates, routing, and server rendering to Python 3.14 and Pyodide.
hide:
  - navigation
  - toc
  - footer
---

<section class="wyb-hero" markdown>
<div class="wyb-hero__sky" aria-hidden="true"></div>
<div class="wyb-hero__grid" markdown>
<div class="wyb-hero__text" markdown>

# Reactive web apps in pure Python

Wybthon is SolidJS for Python. Components run once, signals update exactly what changed, and markup is HTML in a template string. It all runs in the browser on [Pyodide](https://pyodide.org/), with no JavaScript to write.
{ .wyb-lead }

[Get started](getting-started.md){ .md-button .md-button--primary }
[Open the playground](playground.md){ .md-button }

<div class="wyb-install" markdown>

```bash
pip install wybthon
```

</div>

Python 3.14 or later. MIT licensed.
{ .wyb-fine }

</div>
<div class="wyb-hero__demo" markdown>
<img class="wyb-hero__mascot" src="assets/mascot.svg" alt="The Wybthon mascot, a smiling blue python coiled around a yellow surfboard" width="190" height="320">

```python live title="counter.py" sample="Counter"
from wybthon import component, create_signal, html, render


@component
def Counter():
    count, set_count = create_signal(0)

    def increment():
        set_count(lambda n: n + 1)

    return html(t"""
      <button onclick={increment}>Count: {count()}</button>
      <p>Doubled, that's {count() * 2}.</p>
    """)


render(Counter(), "#app")
```

</div>
</div>
<div class="wyb-waves" aria-hidden="true"><svg viewBox="0 0 1440 190" preserveAspectRatio="none"><path class="wyb-wave wyb-wave--far" d="M0 62c120-34 240-34 360-6s240 38 360 8 240-44 360-14 240 36 360 2v138H0Z"/><path class="wyb-wave wyb-wave--mid" d="M0 104c110-30 230-26 350 2s250 30 370 0 250-40 370-8 230 30 350 4v88H0Z"/><path class="wyb-wave wyb-wave--foam" d="M0 140c130-32 250-24 370 2s230 24 350-4 240-34 360-4 240 26 360 0v14c-120 26-240 30-360 0s-240-24-360 4-230 30-350 4S130 122 0 154Z"/><path class="wyb-wave wyb-wave--near" d="M0 150c130-32 250-24 370 2s230 24 350-4 240-34 360-4 240 26 360 0v46H0Z"/></svg></div>
</section>

<section class="wyb-band" markdown>
<div class="wyb-split" markdown>
<div markdown>

## Only what changed changes

There's no re-render to reason about. `Counter` runs one time, and Wybthon's [compiler](concepts/compiler.md) turns every expression that reads a signal into its own small binding.

- **The component body runs once,** so closures never go stale and setup code stays setup code.
- **`{count()}` updates one text node.** Nothing around it is diffed or rebuilt.
- **Writes batch by themselves.** A handler can set ten signals, and the page updates once, in a single crossing from Python to JavaScript.

[Read the mental model](concepts/mental-model.md)

</div>
<div class="wyb-trace" role="img" aria-label="Clicking the button runs the handler, the signal changes, and only the two expressions that read it update. The component body, the button element, and the paragraph element are left alone.">
<ol>
<li class="wyb-trace__run"><code>increment()</code><span>your handler runs</span></li>
<li class="wyb-trace__run"><code>count</code><span>the signal changes: 0 to 1</span></li>
<li class="wyb-trace__run"><code>{count()}</code><span>one text node updates</span></li>
<li class="wyb-trace__run"><code>{count() * 2}</code><span>one text node updates</span></li>
<li><code>Counter()</code><span>doesn't run again</span></li>
<li><code>&lt;button&gt;</code><span>untouched</span></li>
<li><code>&lt;p&gt;</code><span>untouched</span></li>
</ol>
</div>
</div>
</section>

<section class="wyb-band wyb-band--tint" markdown>

## Everything an app needs, in one package

Each of these is a complete program. Run it here, or open it in the playground and change it.
{ .wyb-lead }

=== "Lists and stores"

    ```python live title="quiver.py" sample="Lists and stores"
    from dataclasses import dataclass, field

    from wybthon import For, component, create_store, html, render


    @dataclass
    class Board:
        name: str
        waxed: bool = False


    @dataclass
    class Quiver:
        boards: list[Board] = field(default_factory=list)


    @component
    def App():
        boards = [Board("Longboard"), Board("Fish"), Board("Foamie")]
        quiver, set_quiver = create_store(Quiver(boards))

        def row(board, index):
            def toggle():
                # Mutate a draft: only the fields you touch notify anyone.
                set_quiver(lambda q: setattr(q.boards[index()], "waxed", not board.waxed))

            return html(t"""
              <li>
                <label>
                  <input type="checkbox" checked={board.waxed} onchange={toggle}>
                  {board.name}
                </label>
              </li>
            """)

        return html(t"""
          <h3>{sum(b.waxed for b in quiver.boards)} of {len(quiver.boards)} boards waxed</h3>
          <ul style="list-style: none; padding: 0">{For(quiver.boards, row)}</ul>
        """)


    render(App(), "#app")
    ```

=== "Async data"

    ```python live title="forecast.py" sample="Async data"
    import asyncio

    from wybthon import Loading, component, create_memo, create_signal, html, is_pending, render

    WAVES = {"Malibu": "1.2 m", "Nazaré": "14 m", "Pipeline": "3.5 m"}


    @component
    def App():
        spot, set_spot = create_signal("Malibu")

        async def load():
            name = spot()  # tracked, so choosing another spot loads again
            await asyncio.sleep(0.8)  # a slow network
            return f"{name}: {WAVES[name]}"

        forecast = create_memo(load)

        def choose(event):
            set_spot(event.target.value)

        options = [html(t"<option>{name}</option>") for name in WAVES]
        return html(t"""
          <label>Spot <select onchange={choose}>{options}</select></label>
          <{Loading} fallback={html(t"<p>Checking the buoys...</p>")}>
            <p class={"muted" if is_pending(forecast) else ""}>{forecast()}</p>
          </{Loading}>
        """)


    render(App(), "#app")
    ```

=== "Forms"

    ```python live title="signup.py" sample="Forms"
    from wybthon import Show, component, create_signal, html, render
    from wybthon.forms import bind_text, email, error_message_attrs, form_state, on_submit_validated, required


    @component
    def Signup():
        fields = form_state({"email": ""})
        rules = {
            "email": [
                required("We need an email address"),
                email("That doesn't look like an email address"),
            ]
        }
        joined, set_joined = create_signal("")
        address = fields["email"]

        def join(values):
            set_joined(values["email"].value())

        return html(t"""
          <form onsubmit={on_submit_validated(rules, join, fields)} novalidate>
            <label for="email">Email</label>
            <input id="email" type="email" {bind_text(address, validators=rules["email"])}>
            <button>Join the lineup</button>
            <p class="error" {error_message_attrs(id="email-error")}>{address.error()}</p>
          </form>
          {Show(joined(), html(t"<p class='success'>See you out there, {joined()}.</p>"))}
        """)


    render(Signup(), "#app")
    ```

=== "Routing"

    ```python live address title="site.py" sample="Routing"
    from wybthon import Children, component, html
    from wybthon.router import Route, create_router

    SPOTS = {
        "malibu": "A long, forgiving right-hander.",
        "pipeline": "A short, unforgiving left-hander.",
    }


    @component
    def Home():
        return html(t"<h2>Pick a spot</h2><p>Links are plain anchors.</p>")


    @component
    def Spot(params: dict[str, str]):
        # Going from one spot to the other changes two text nodes.
        return html(t"<h2>{params['name'].title()}</h2><p>{SPOTS[params['name']]}</p>")


    @component
    def Layout(children: Children = None):
        return html(t"""
          <nav>
            <a href="/">Home</a>
            <a href="/spots/malibu">Malibu</a>
            <a href="/spots/pipeline">Pipeline</a>
          </nav>
          {children}
        """)


    router = create_router([Route("/", Home), Route("/spots/:name", Spot)])


    def app():
        return router(root=Layout)
    ```

</section>

<section class="wyb-band" markdown>

## What's in the box

<div class="wyb-features" markdown>
<div markdown>

### Signals and stores

[Signals, memos, and effects](concepts/reactivity.md) with automatic batching. [Stores](concepts/stores.md) wrap your dataclasses, dicts, and lists, and keep your types.

</div>
<div markdown>

### Real HTML

[Templates](concepts/templates.md) are Python 3.14 t-strings. Errors in the markup surface when the module compiles, with a line number.

</div>
<div markdown>

### Typed components

Props are [ordinary parameters](concepts/components.md), so mypy and pyright check every call without a plugin.

</div>
<div markdown>

### Async first

An `async def` in a memo is a data fetch. [Boundaries](concepts/async-loading.md) handle loading and errors, and transitions keep the page steady.

</div>
<div markdown>

### Full stack

[Server functions](concepts/full-stack.md), form actions that work before Python boots, and [streaming server rendering](concepts/server-rendering.md) under any ASGI server.

</div>
<div markdown>

### Tests without a browser

[`wybthon.testing`](guides/testing.md) mounts components in plain CPython, so a component test takes milliseconds.

</div>
</div>
</section>

<section class="wyb-band wyb-band--deep" markdown>
<div class="wyb-split" markdown>
<div markdown>

## One codebase, both sides

Mark an `async def` with [`server_function`][wybthon.server_function] and call it from a component. In the browser, the call goes over HTTP; on the server, it's a function call. The body never reaches the browser, and arguments are checked against your annotations.

Pages render on the server first, so people see content before Python has started, then the browser takes over.

[Build a full-stack app](concepts/full-stack.md)

</div>
<div markdown>

```python title="app/spots.py"
@query
@server_function
async def list_spots() -> list[Spot]:
    from app.server.db import spots  # stays on the server

    return await spots.all()


@component
def Spots():
    spots = create_memo(lambda: list_spots())

    def row(spot, _index):
        return html(t"<li>{spot.name}: {spot.waves}</li>")

    return Loading(
        html(t"<ul>{For(spots(), row)}</ul>"),
        fallback=html(t"<p>Loading spots...</p>"),
    )
```

</div>
</div>
</section>

<section class="wyb-band" markdown>
<div class="wyb-split wyb-split--start" markdown>
<div markdown>

## From nothing to deployed

The `wyb` command creates a project, serves it, and builds it. Edits show up in the open page without losing its state, and the result is a folder of static files that any host can serve.

[Follow the tutorial](tutorial/index.md){ .md-button .md-button--primary }

</div>
<div markdown>

```bash
wyb init my-app      # create a project
cd my-app
wyb dev --open       # edit and see it live
wyb check            # type-check, component tags included
wyb build            # write dist/, ready for a static host
```

</div>
</div>
</section>

<section class="wyb-band wyb-band--tint" markdown>

## Coming from somewhere else?

<div class="grid cards" markdown>

- **From React**

    No rules of hooks, no dependency arrays, no memoizing to stop re-renders.

    [Migrate from React](guides/migrating-from-react.md)

- **From SolidJS**

    The same model as Solid 2.0, with Python names and Python's own template syntax.

    [Migrate from Solid](guides/migrating-from-solid.md)

- **From Python**

    Never written a front end? The tutorial assumes Python, a little HTML, and nothing else.

    [Start the tutorial](tutorial/index.md)

</div>
</section>

<section class="wyb-shore" markdown>
<div class="wyb-shore__text" markdown>

## The water's fine

[Get started](getting-started.md){ .md-button .md-button--primary }
[Browse the examples](examples.md){ .md-button }

</div>
<div class="wyb-shore__beach" role="img" aria-label="A smiling python on a beach towel beside a surfboard"></div>
</section>
