---
description: Larger open source apps built with Wybthon, what each one shows, and how to run them on your machine.
---

# Demo apps

These apps are bigger than the [examples](../examples.md) in these docs. Each one has its own repository in the [wybthon organization on GitHub](https://github.com/wybthon), and runs entirely in the browser.

<div class="grid cards" markdown>

-   **[reactive-profiler](https://github.com/wybthon/reactive-profiler)**

    See which expressions run when a signal changes, with live counts of signal writes and DOM changes. Try it at [profiler.wybthon.com](https://profiler.wybthon.com/).

-   **[data-lab](https://github.com/wybthon/data-lab)**

    Explore, chart, and export a data set without uploading it. It uses forms, stores, flow controls, and async data.

-   **[photo-lab](https://github.com/wybthon/photo-lab)**

    Resize, compress, and convert images, and remove their metadata, without uploading them. It handles files and calls JavaScript APIs.

-   **[demo-template](https://github.com/wybthon/demo-template)**

    A minimal app to read or fork.

</div>

!!! note "Check the version"
    Each demo is updated on its own schedule, so it may use an older Wybthon API than these docs describe. If a demo builds markup with functions such as `div(...)`, or declares its props in a class, it was written for an older release. Install the version that its `pyproject.toml` or README names. To start a new app, use `wyb init`, which matches the version you have installed.

## Run one locally

Clone the repository, and look at its top folder:

```bash
git clone https://github.com/wybthon/data-lab.git
cd data-lab
```

- **If there's a `wybthon.toml`,** it's a Wybthon project. Install Wybthon and run `wyb dev --open`.
- **If there's only an `index.html`,** it's a static page that installs Wybthon in the browser. Run `python -m http.server`, and open <http://localhost:8000/>.

## Next steps

- Create an app of your own: [Getting started](../getting-started.md).
- Read smaller, complete programs: [Examples](../examples.md).
- Try code without installing anything: [Playground](../playground.md).
