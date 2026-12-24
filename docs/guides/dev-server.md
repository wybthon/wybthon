---
description: Develop a Wybthon app with wyb dev, which rebuilds on save, updates changed components in place, and reports template errors.
---

# Dev server

`wyb dev` builds your project, serves it, and updates the page when you save a file:

```bash
wyb init my-app
cd my-app
wyb dev --open
```

It prints the address, watches your files, and keeps running until you press ++ctrl+c++:

```text
Project: /home/ada/my-app
Watching: app, public, index.html, wybthon.toml
Serving at: http://127.0.0.1:8000/
```

It needs a directory with a `wybthon.toml`, which `wyb init` creates. To run one script without a project, use `wyb run script.py`.

## What happens when you save

| You changed | What the page does |
| --- | --- |
| A module in the application directory | Replaces the module in place, and starts its components again |
| Anything else: a new or deleted file, `index.html`, `wybthon.toml`, a file in `public/`, a module in a `[chunks]` group | Reloads |
| A file with a mistake | Keeps showing the last version that worked, while the terminal shows the error |

A template mistake is reported when you save, with its file and line, before the page ever sees it:

```text
Build failed: Invalid Python source at app/main.py:13: Closing tag </div> doesn't match <span>
```

### In-place updates

When a module is replaced, each mounted component from it (or from a module that imports one of its components) runs its body again with the same props. The rest of the page stays as it was.

- **Kept:** stores and signals in modules you didn't change, the current address, and the state of every other component.
- **Lost:** local state in the components that ran again. Keep state that should survive your edits in its own module.

The page reloads instead when the new code can't be applied in place: it raises when it runs, it calls [`render`][wybthon.render] at import, or the component it changed was showing nothing. Return the root view from the entry function, as `wyb init`'s starter does, so that no module calls `render`.

The first load of a project takes a second or so while Python starts. Later loads restore a [boot snapshot](deployment.md#boot-snapshots) and are much faster.

## Options

| Option | Default | What it does |
| --- | --- | --- |
| `--dir` | `.` | The project directory |
| `--port` | `8000` | The port. If it's busy, the server tries the next 20. |
| `--host` | `127.0.0.1` | The address to listen on. `0.0.0.0` accepts connections from other devices on your network. |
| `--open` | off | Open the app in your browser |
| `--open-path` | none | Open this path instead, such as `/about` |

The [`wyb` reference](../api/dev.md) lists the options of every command.

## How it differs from production

`wyb dev` uses the same build as `wyb build`, so prerendered pages, the base path, and chunks all behave as they will once deployed. Two things differ:

- [Dev mode](../api/warnings.md) is on, so the browser console reports mistakes, such as an unknown prop or a value read once.
- Files aren't cached, so you always see the latest build.

Use it only for development. To check a production build, run `wyb build`, and then `wyb preview`. See [Deployment](deployment.md).

## Full-stack projects

With `server = true` in `wybthon.toml`, `wyb dev` renders each page on request and runs server functions, as `wyb serve` does in production. Saving a file works the same way, and the server loads the new server code too. Create such a project with `wyb init my-app --server`, and see [Full-stack apps](../concepts/full-stack.md).

## Start it from Python

[`serve`][wybthon.dev.serve] is the function behind the command. It runs until it's interrupted:

```python
from wybthon.dev import serve

serve("my-app", port=8000, open_browser=True)
```

## When something goes wrong

**`has no wybthon.toml`.** Run the command from the project directory, or pass `--dir path/to/project`.

**The page doesn't update.** Look for a build error in the terminal first. Then check that the file is one the server watches: the application directory, `public/`, `index.html`, or `wybthon.toml`. In the browser's network panel, the page should hold a connection to `/__sse` open. If you go through a proxy, turn its response buffering off for that path (`proxy_buffering off;` in nginx).

**404 for every page.** The project sets a `base` path. Open the address the server printed.

**The page is stuck on "Loading...".** The browser console has the error. If Pyodide itself didn't load, check that the browser can reach `cdn.jsdelivr.net`, or host Pyodide yourself with `pyodide-url`.

For errors from your components, see [Troubleshooting](../meta/troubleshooting.md).

## Next steps

- Test components without a browser: [Testing](testing.md).
- Build and host the finished app: [Deployment](deployment.md).
- Read what dev mode's warnings mean: [Warnings](../api/warnings.md).
