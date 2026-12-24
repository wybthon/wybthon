---
description: Every public name in Wybthon, by area, with links to the page that documents it.
---

# API reference

Most names come from the top-level package: `from wybthon import component, create_signal, html`. The router, forms, server, and testing helpers live in modules of their own. Every signature here is read from the source, so it matches the release you're reading about.

Looking for one name? Press <kbd>/</kbd> and type it.

## Where things live

<div class="grid cards" markdown>

- **Write components**

    [`component`](component.md), [`templates`](templates.md) (`html`), [`events`](events.md), [`context`](context.md)

- **Hold state**

    [`reactivity`](reactivity.md) (signals, memos, effects, and actions), [`store`](store.md)

- **Choose what shows**

    [`flow`](flow.md) (`Show`, `For`, `Switch`), [`loading`](loading.md), [`error_boundary`](error_boundary.md), [`lazy`](lazy.md), [`portal`](portal.md)

- **Build an application**

    [`router`](router.md), [`forms`](forms.md), [`testing`](testing.md), [Application tools](app-tools.md)

- **Run on a server**

    [`server`](server.md), [`server_functions`](server_functions.md), [`request`](request.md), [`asgi`](asgi.md)

- **Build and debug**

    [`dev`](dev.md) (the `wyb` command), [`compiler`](compiler.md), [`warnings`](warnings.md)

</div>

The [`dom`](dom.md), [`vnode`](vnode.md), [`reconciler`](reconciler.md), and [`kernel`](kernel.md) modules are the layers underneath. `Element`, `Ref`, `render`, and `hydrate` come from there; you'll rarely need the rest.

## What "public" means

- A name in the [`wybthon` package table](wybthon.md) is public API, and so is every name these pages document in the modules above, unless its description says it's internal.
- Anything that starts with an underscore can change in any release.
- Before 1.0, a minor release can still change public API. The [changelog](../meta/changelog.md) records each release, and the [RFCs](../rfcs/index.md) explain the big changes and list what they broke.

## Next steps

- See every top-level name on the [`wybthon` package page](wybthon.md).
- Read about the ideas behind the API in the [mental model](../concepts/mental-model.md).
- Check the exact guarantees in [Runtime contracts](../concepts/runtime-contracts.md).
