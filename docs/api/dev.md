---
description: Reference for the wyb command and wybthon.dev, with every command, option, default, and exit code.
---

# `wybthon.dev` { #wybthon.dev }

`wybthon.dev` is the `wyb` command, which creates, develops, builds, serves, and checks Wybthon projects. A project is a directory with a [`wybthon.toml`](../guides/deployment.md#configuration).

```bash
wyb init my-app          # create a project
cd my-app
wyb dev --open           # develop it
wyb build                # write a production build to dist/
wyb preview              # serve that build locally
```

| Command | What it does |
| --- | --- |
| [`wyb init`](#wyb-init) | Creates a starter project |
| [`wyb dev`](#wyb-dev) | Serves a project, and updates the page when files change |
| [`wyb build`](#wyb-build) | Writes a production build |
| [`wyb preview`](#wyb-preview) | Serves a static production build |
| [`wyb serve`](#wyb-serve) | Serves the build of a `server = true` project |
| [`wyb run`](#wyb-run) | Runs a Python script with its templates compiled |
| [`wyb check`](#wyb-check) | Type-checks code, including component tags |

`wyb --version` (or `-V`) prints the version, and `wyb <command> --help` lists a command's options. A command exits with 2 when it can't run, for example because there's no `wybthon.toml`.

## Commands

### `wyb init`

| Argument | Default | Meaning |
| --- | --- | --- |
| `directory` | `.` | Where to create the project. It must be empty or not exist yet. |
| `--server` | off | Create a full-stack project, with server functions and file routes |

### `wyb dev`

| Option | Default | Meaning |
| --- | --- | --- |
| `--dir` | `.` | The project directory |
| `--host` | `127.0.0.1` | The address to listen on |
| `--port` | `8000` | The first port to try. If it's busy, the next 20 are tried. |
| `--open` | off | Open the app in a browser |
| `--open-path` | none | The path to open instead of the base path |

See [Dev server](../guides/dev-server.md) for what happens when you save a file.

### `wyb build`

| Option | Default | Meaning |
| --- | --- | --- |
| `--dir` | `.` | The project directory |
| `--out` | `<dir>/dist` | Where to write the build. An existing folder is replaced only if an earlier build wrote it. |
| `--base` | `base` in `wybthon.toml` | The URL path the app is served from |

See [Deployment](../guides/deployment.md) for what's in a build and how to host it.

### `wyb preview`

| Option | Default | Meaning |
| --- | --- | --- |
| `--dir` | `dist` | The build directory (not the project's) |
| `--host` | `127.0.0.1` | The address to listen on |
| `--port` | `8000` | The port |

### `wyb serve`

| Option | Default | Meaning |
| --- | --- | --- |
| `--dir` | `.` | The project directory |
| `--host` | `127.0.0.1` | The address to listen on |
| `--port` | `8000` | The port |
| `--build` | off | Build the project first |

The project needs `server = true`. See [Full-stack apps](../concepts/full-stack.md#serving).

### `wyb run`

```bash
wyb run render_page.py --out page.html   # sys.argv[1:] is ["--out", "page.html"]
```

Everything after the script's path goes to the script. Use this command for code outside a project, such as a script that renders with [`wybthon.server`](server.md) or a quick experiment. With `python script.py`, Python compiles the script before Wybthon is imported, so its templates and components aren't compiled, and dev mode raises [`TemplateError`][wybthon.TemplateError]. Modules that the script imports are compiled either way, once Wybthon has been imported.

### `wyb check`

| Argument | Default | Meaning |
| --- | --- | --- |
| `paths` | `.` | Files and directories to check |
| `--checker` | `mypy` | `mypy`, installed in the same environment, or `pyright`, on your `PATH` |

It exits with 0 when it finds nothing, 1 when it finds errors, and 2 when the checker can't run. See [Typing](../guides/typing.md#checking-tag-props-with-wyb-check).

## From Python

| Name | What it does |
| --- | --- |
| [`main`][wybthon.dev.main] | Runs a command line, given as a list of arguments, and returns the exit code |
| [`serve`][wybthon.dev.serve] | Runs the `wyb dev` server |
| [`run_script`][wybthon.dev.run_script] | Does what `wyb run` does |

The functions behind `wyb init`, `wyb build`, and `wyb preview` are in [`wybthon.build`](app-tools.md#wybthon.build).

## Reference

::: wybthon.dev
    options:
      filters: ["!^_", "!^SSEHandler$"]

## Next steps

- [Dev server](../guides/dev-server.md)
- [Deployment](../guides/deployment.md)
- [`wybthon.build`](app-tools.md#wybthon.build): the same tools from Python
