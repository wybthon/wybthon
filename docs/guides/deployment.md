---
description: Build a Wybthon app with wyb build, host it on a static host or serve it from Python, and configure wybthon.toml.
---

# Deployment

`wyb build` turns a project into a folder of files, and `wyb preview` serves that folder on your machine so that you can check it:

```bash
wyb build     # writes dist/
wyb preview   # serves dist/ at http://127.0.0.1:8000/
```

Where the result can run depends on one setting in `wybthon.toml`:

| Project | Runs on | Use it when |
| --- | --- | --- |
| Static (the default) | [Any static host](#deploy-to-a-static-host) | The app has no server functions, and its pages can be rendered at build time or in the browser |
| `server = true` | [A Python server](#serving-a-full-stack-app) | Pages are rendered per request, or the app has server functions, form actions, or HTTP handlers |

!!! warning "The browser gets your code"
    Everything in the application directory is public once it's deployed, including constants and configuration. Keep secrets on a server, in environment variables or `server-only` modules.

## Deploy to a static host

Upload the contents of `dist/`, and then set up three things:

1. **The fallback page.** Serve `200.html` with status 200 for addresses that match no file, so that the app's router can handle them. Without this, reloading a page such as `/users/7` shows the host's 404 page.
2. **The base path.** If the app lives in a subfolder, build it for that path: `wyb build --base /dashboard/`, or `base = "/dashboard/"` in `wybthon.toml`.
3. **Caching.** Files in `assets/` whose names contain a content hash never change, so cache them for a year (`public, max-age=31536000, immutable`). Revalidate everything else (`no-cache`). `wyb preview` uses the same rules.

Here's how that looks on common hosts:

=== "nginx"

    ```nginx
    root /srv/my-app/dist;

    location / {
        add_header Cache-Control "no-cache";
        try_files $uri $uri/index.html /200.html;
    }

    location /assets/ {
        add_header Cache-Control "public, max-age=31536000, immutable";
    }
    ```

=== "Netlify"

    Files in `public/` are copied into the build, so add these two:

    ```text title="public/_redirects"
    /*  /200.html  200
    ```

    ```text title="public/_headers"
    /assets/*
      Cache-Control: public, max-age=31536000, immutable
    ```

=== "GitHub Pages"

    A project site lives in a subfolder named after the repository, and GitHub Pages falls back to `404.html` instead of `200.html`:

    ```bash
    wyb build --base /my-repo/
    cp dist/200.html dist/404.html
    ```

    Addresses that weren't prerendered still work, although the host sends them with status 404. Prerender the pages that search engines should index.

Serve the site over HTTPS. Boot snapshots, which make repeat visits fast, need it.

## Prerendering

Prerendered pages show their content right away, before Python has started. List the routes to render at build time:

```toml title="wybthon.toml"
prerender = ["/", "/pricing"]
crawl = true
```

With `crawl = true`, the build also renders every in-app page that those pages link to. Each route is written to `<route>/index.html`, and the page becomes interactive once Python is ready. See [Server rendering](../concepts/server-rendering.md) for how it works and which code runs where.

Prerendering imports your application in ordinary Python, outside the browser. Import `js` and `pyodide` inside the functions that use them, or the build stops with the failing import.

## Serving a full-stack app

A project with `server = true` needs a running Python process. Build it, and then serve the build:

```bash
wyb build
wyb serve --port 8000
```

`wyb serve` runs a small built-in HTTP server, which is enough behind a reverse proxy. For production traffic, run the same app under an ASGI server, such as uvicorn or Hypercorn:

```bash
WYBTHON_PROJECT=/srv/my-app uvicorn --factory wybthon.asgi:create_app --workers 4
```

- **Install the server's dependencies there.** The server imports your application, including the modules that server functions and `server-only` modules use.
- **Put a CDN in front if you like.** The app sends a year of caching for hashed assets and `no-cache` for files that can change.
- **Authorize every server function.** Each one is a public endpoint, whoever calls it.

The build keeps server code out of the browser's files: the bodies of server functions, HTTP handlers, the imports only they use, and `server-only` modules. Pages listed under `prerender` are served as they were built, and all the others are rendered per request. For middleware and HTTP handlers, see [Full-stack apps](../concepts/full-stack.md#serving).

## Explicit lazy chunks

The browser downloads all of your application at startup unless you move part of it into a chunk. Name the chunk and its files, and load the component with [`lazy`][wybthon.lazy]:

```toml title="wybthon.toml"
[chunks]
charts = ["app/charts/**"]
```

```python
from wybthon import lazy

Chart = lazy(lambda: ("app.charts.main", "Chart"), chunk="charts")
```

The first time `Chart` renders, its chunk is fetched once and its module is imported, while the nearest [`Loading`][wybthon.Loading] shows its fallback. To start earlier, call `Chart.preload()`. The router does that for a lazy route when the pointer rests on a link to it. If a load fails, `Chart.retry()` tries again.

Three rules keep chunks working:

- A file belongs to at most one chunk, and the entry module can't be in one.
- Don't import a chunk's modules at the top of a module outside the chunk. Its files aren't there at startup.
- Keep code that several chunks share outside all of them. The build packages the files you name, and doesn't follow imports.

[`load_chunk`][wybthon.assets.load_chunk] fetches a chunk without rendering anything.

## Packages

Wybthon and your application are part of the build. Name other packages in `wybthon.toml`:

```toml title="wybthon.toml"
packages = ["numpy"]
wheels = ["humanize==4.9.0"]
```

`packages` names [packages that Pyodide builds](https://pyodide.org/en/stable/usage/packages-in-pyodide.html). `wheels` lists pure Python packages from PyPI, each with an exact version, or the URLs of wheels. They're downloaded and installed at every startup, and turn off [boot snapshots](#boot-snapshots) and the [trimmed standard library](#a-trimmed-standard-library), so the app starts more slowly.

## Configuration

Every key in `wybthon.toml` is optional. Keep every key above the `[chunks]` line that starter projects end with. TOML reads whatever comes after it as a chunk.

| Key | Default | Meaning |
| --- | --- | --- |
| `entry` | `"app.main:app"` | The function that returns the root view, as `module:function`. It can be `async`. |
| `mount` | `"#app"` | A CSS selector for the element the app renders into |
| `app-dir` | `"app"` | The directory of application code |
| `base` | `"/"` | The URL path the app is served from. `wyb build --base` overrides it. |
| `prerender` | `[]` | Routes to render at build time |
| `crawl` | `false` | Also prerender the pages that prerendered pages link to |
| `server` | `false` | Build for a Python server |
| `server-only` | `[]` | File patterns that must never reach the browser |
| `routes` | `<app-dir>/routes` | The directory of file routes |
| `middleware` | `[]` | Middleware functions, as `module:function` |
| `packages` | `[]` | Pyodide packages to load |
| `wheels` | `[]` | Exact PyPI requirements or wheel URLs to install |
| `[chunks]` | none | File patterns for each named chunk |
| `pyodide-version` | `"314.0.6"` | The Pyodide release to load |
| `pyodide-url` | jsDelivr's copy | Where to load Pyodide from, to host it yourself |
| `bytecode` | `true` | Include [compiled bytecode](#bytecode) |
| `stdlib` | `"trim"` | `"full"` ships [the whole standard library](#a-trimmed-standard-library) |
| `snapshot` | `true` | Use [boot snapshots](#boot-snapshots) |

`index.html` is the page's template. It needs one `<!-- wyb:bootstrap -->` marker, where the build puts the tags that start the app. Prerendering and `server = true` also need one `<!-- wyb:app -->...<!-- /wyb:app -->` region inside the mount element, where the rendered page goes. Files in `public/` are copied next to it, except that `public/assets/` is reserved for the build.

## What the build does

- **Checks your templates.** Every module goes through the [compiler](../concepts/compiler.md), so a mistake in a template fails the build with its file and line. The browser never parses a template.
- **Turns dev mode off.** Production pages skip the development checks and warnings. [`is_dev_mode`][wybthon.is_dev_mode] reads the mode.
- **Starts downloads early.** Each page preloads Pyodide and the app's archives while it's being parsed.
- **Replaces the output only when it succeeds.** A failed build leaves the previous one in place. The build refuses to replace a folder that it didn't create.
- **Gives the same output for the same input.** Unchanged code keeps its file names, and so stays cached.

## How startup is made faster

### Bytecode

A build includes compiled bytecode, so the browser doesn't compile Wybthon or your app at startup. This needs the build to run on the same Python version as the page: Python 3.14 for Pyodide 314. A build on another version works, but ships source only.

### A trimmed standard library

Pyodide's standard library is a 2.5 MB download, and an app uses a fraction of it. The build ships only the modules that Pyodide, Wybthon, and your app import at startup, which is about 1 MB for a small app.

Nothing breaks if the app needs another module later. That import fetches the rest of the library first, once, and a note in the console says so. To avoid the pause, import the module at the top of a file, and the next build includes it.

The build downloads Pyodide's library once and caches it. When it can't, it prints a message and ships the whole library.

### Boot snapshots

On a first visit, starting Python takes most of a second. When the app is ready and the page is idle, a background worker saves a snapshot of a started Python, and later visits restore that instead. On a recent laptop, a repeat visit to the starter app is ready in about 100 ms instead of about 800 ms.

- **It holds Python and Wybthon, not your app.** It stays valid when you deploy a new version of your app, and it's rebuilt after an upgrade of Wybthon or Pyodide.
- **It costs storage, not downloads.** A snapshot takes about 30 MB of the browser's Cache Storage and about a second of a background thread, once.
- **It's optional.** Without HTTPS (or `localhost`), without room to store it, or with `packages` or `wheels`, the app starts the normal way.

## Measure startup

`window.__WYB` reports on the running app. `status` is `"loading"`, `"ready"`, or `"error"`, `error` holds the message, and `timings` holds these durations in milliseconds:

| Timing | What it covers |
| --- | --- |
| `pyodide_ms` | Loading and starting Pyodide |
| `archives_ms` | Downloading Wybthon and the application |
| `unpack_ms` | Unpacking them |
| `application_ms` | Importing the application and rendering it |
| `ready_ms` | Everything, until the app responds |

The first two overlap, so the parts don't add up to the total. `timings.snapshot` says whether a snapshot was restored. The page dispatches `wybthon:ready` on `window` when the app is ready, and `wybthon:snapshot` after it saves a snapshot.

## Next steps

- Find what else slows an app down: [Performance](performance.md).
- Render pages before Python starts: [Server rendering](../concepts/server-rendering.md).
- Look up every command's options in the [`wyb` reference](../api/dev.md).
