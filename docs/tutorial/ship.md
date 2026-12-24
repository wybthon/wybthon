---
description: "Tutorial step 7: save the log in the browser, test it with pytest, and build it for production."
---

# Save, test, and ship

The app works. Three things are left: it forgets everything when you reload, nothing checks it, and it's only on your machine. This step needs a project on your computer, so follow [Set up a project](index.md#set-up-a-project) if you haven't yet.

## Save the log

Browsers can keep text for a site in [`localStorage`](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage). Pyodide's `js` module gives Python access to it, so the layout can load the log when the app starts and save it after every change.

```python title="app/main.py" hl_lines="3 12-33"
import json

from wybthon import Children, component, create_effect, deep, html, on_settled
from wybthon.router import Route, create_router

from app.log import Session, log, set_log
from app.pages import Home, NotFound, Spot


@component
def Layout(children: Children = None):
    def load():
        from js import localStorage

        saved = localStorage.getItem("surf-log")
        if saved:
            sessions = [Session(**session) for session in json.loads(saved)]

            def replace(draft):
                draft.sessions = sessions

            set_log(replace)

    def to_json():
        return json.dumps([vars(session) for session in deep(log).sessions])

    def save(text):
        from js import localStorage

        localStorage.setItem("surf-log", text)

    on_settled(load)
    create_effect(to_json, save, defer=True)

    return html(t"""
      <nav><a href="/">Log</a></nav>
      {children}
    """)


routes = [
    Route("/", Home),
    Route("/spots/:name", Spot),
    Route("*404", NotFound),
]
router = create_router(routes)


def app():
    return router(root=Layout)
```

- [`on_settled`][wybthon.on_settled] runs `load` once, after the page first appears.
- [`create_effect`][wybthon.create_effect] connects your state to something outside the page. It takes two functions. The first reads the state and returns a value. The second receives that value and does the work. When the state changes, both run again.
- [`deep`][wybthon.deep] reads everything in the store, so any change to any session triggers a save. `defer=True` skips the save at startup, when nothing has changed.
- `js` exists only in the browser. Importing it inside the functions that use it means the module also loads in ordinary Python, for tests and for the build.

## Test it

Components run in ordinary Python too, against a small in-memory version of the page. Tests need no browser and take milliseconds.

```bash
python -m pip install pytest
```

```python title="tests/test_pages.py"
from wybthon.testing import fire, render

from app.pages import Home


def test_adding_and_removing_a_session():
    with render(Home()) as screen:
        fire.input(screen.get_by_label_text("Spot"), "Pipeline")
        fire.input(screen.get_by_label_text("Waves"), "3")
        fire.submit(screen.get_by_role("button", name="Add"))
        assert screen.get_by_text("Pipeline")

        fire.click(screen.get_all_by_role("button", name="Remove")[-1])
        assert screen.query_by_text("Pipeline") is None
```

```bash
python -m pytest
```

The test finds things the way a person does, by their labels and text. It keeps working when you rearrange the markup.

## Build it

```bash
wyb build
wyb preview
```

`wyb build` writes the finished site to `dist/`, with your Python compiled and the front page already rendered as HTML. That page appears at once, and Python takes over when it has loaded. `wyb preview` serves the result on your machine so that you can check it.

`dist/` holds ordinary files. Upload it to any static host, such as GitHub Pages, Netlify, or Cloudflare Pages. [Deployment](../guides/deployment.md) covers serving from a subfolder and sending unknown addresses to your app.

## You've finished

You've used most of what a Wybthon app is made of: components and templates, signals, stores, memos, effects, async data, error handling, and routes.

## Next steps

- Read [Mental model](../concepts/mental-model.md) to see how the pieces fit together.
- Browse the [Examples](../examples.md) for forms with validation, error recovery, and more.
- Add a server with [Full-stack apps](../concepts/full-stack.md): Python functions that the browser calls and that run beside your database.
