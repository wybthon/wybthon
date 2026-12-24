---
description: Fetch JSON in Wybthon with an async memo, a loading message, a retry button, and a reload that keeps the old data.
---

# Async fetch

Load a repository's details from GitHub, with a loading message, a reload button, and an error for the one that doesn't exist.

```python live title="fetch.py"
from wybthon import (
    Errored,
    Loading,
    component,
    create_memo,
    create_signal,
    html,
    is_pending,
    refresh,
    render,
)


async def fetch_repo(name: str) -> dict:
    from js import fetch  # exists only in the browser

    response = await fetch(f"https://api.github.com/repos/{name}")
    if not response.ok:
        raise RuntimeError(f"GitHub answered {response.status} for {name}")
    return (await response.json()).to_py()


@component
def App():
    name, set_name = create_signal("wybthon/wybthon")
    repo = create_memo(lambda: fetch_repo(name()))

    def choose(event):
        set_name(event.target.value)

    def reload():
        refresh(repo)

    def failed(error, reset):
        def retry():
            refresh(repo)
            reset()

        return html(t"""
          <p class="error">{error()}</p>
          <button onclick={retry}>Try again</button>
        """)

    return html(t"""
      <label>Repository
        <select onchange={choose}>
          <option>wybthon/wybthon</option>
          <option>pyodide/pyodide</option>
          <option>solidjs/solid</option>
          <option>wybthon/no-such-repo</option>
        </select>
      </label>
      <{Errored} fallback={failed}>
        <{Loading} fallback={html(t"<p class='muted'>Asking GitHub...</p>")}>
          <div class={"muted" if is_pending(repo) else ""}>
            <h3>{repo()["full_name"]}</h3>
            <p>{repo()["description"] or "No description."}</p>
            <p>Stars: {repo()["stargazers_count"]}</p>
            <p>Open issues: {repo()["open_issues_count"]}</p>
          </div>
          <button onclick={reload} disabled={is_pending(repo)}>Reload</button>
        </{Loading}>
      </{Errored}>
    """)


render(App(), "#app")
```

## How it works

- `create_memo(lambda: fetch_repo(name()))` is the whole data layer. It reads `name`, so choosing another repository fetches again, and the answer to an outdated request is dropped.
- `repo()` in the template is the finished dictionary. Until the first answer arrives, [`Loading`][wybthon.Loading] shows its `fallback`.
- After that, the old repository stays on the page while the next one loads. [`is_pending`][wybthon.is_pending] is true in the meantime, which grays the text and disables the button.
- [`refresh`][wybthon.refresh] fetches again with the same inputs.
- An exception in `fetch_repo` goes to [`Errored`][wybthon.Errored]. The memo keeps its error until it runs again, so `retry` calls `refresh` and then `reset`. Choosing another repository clears the error by itself.
- `from js import fetch` sits inside the function because the `js` module exists only in the browser. The component can then be imported, tested, and prerendered in ordinary Python.

## Wait for the result elsewhere

In an event handler or an action, [`resolve`][wybthon.resolve] waits until a memo has its data, and returns it:

```python
from wybthon import resolve


async def print_stars():
    data = await resolve(repo)
    print(data["stargazers_count"])
```

To read a value where a missing one is fine, use [`latest`][wybthon.latest]. It gives `None` until there's something to show, and no boundary is involved:

```python
from wybthon import html, latest

html(t"<h2>{(latest(repo) or {}).get('full_name', 'Loading')}</h2>")
```

## Next steps

- Read [Async and loading](../concepts/async-loading.md) for actions, optimistic updates, and several boundaries at once.
- See [Error handling](errors.md) for more on recovering.
