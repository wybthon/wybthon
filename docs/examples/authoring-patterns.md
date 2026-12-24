---
description: Compose Wybthon components with children, forwarded attributes, an action, a list, and a timer that cleans up.
---

# Composition

A card that wraps other components, a list with a slow save, and a timer that stops when it leaves the page.

```python live title="composition.py"
import asyncio
from typing import Any

from wybthon import (
    Children,
    For,
    Show,
    action,
    component,
    create_signal,
    create_store,
    html,
    on_settled,
    render,
)


@component
def Card(title: str, children: Children = None, **attrs: Any):
    return html(t"""
      <section class="card" {attrs}>
        <h3>{title}</h3>
        {children}
      </section>
    """)


@component
def Crew():
    crew, set_crew = create_store({"names": ["Ada", "Grace"]})
    name, set_name = create_signal("")

    def edit(event):
        set_name(event.target.value)

    @action
    async def invite(text: str):
        await asyncio.sleep(0.6)  # stands in for a request
        set_crew(lambda draft: draft["names"].append(text))
        set_name("")

    def submit(event):
        event.prevent_default()
        invite(name())

    def row(person, index):
        return html(t"<li>{person}</li>")

    return html(t"""
      <ul>{For(crew["names"], row)}</ul>
      <form onsubmit={submit}>
        <label>Name <input value={name()} oninput={edit} required></label>
        <button disabled={invite.pending()}>
          {"Inviting..." if invite.pending() else "Invite"}
        </button>
      </form>
    """)


@component
def Timer():
    seconds, set_seconds = create_signal(0)

    async def tick():
        while True:
            await asyncio.sleep(1)
            set_seconds(lambda n: n + 1)

    def start():
        return asyncio.ensure_future(tick()).cancel  # called when the timer goes away

    on_settled(start)
    return html(t"<p>On the water for {seconds()} s</p>")


@component
def App():
    surfing, set_surfing = create_signal(True)

    def toggle():
        set_surfing(lambda value: not value)

    return html(t"""
      <{Card} title="Crew" id="crew">
        <{Crew} />
      </{Card}>
      <{Card} title="Session">
        {Show(surfing(), Timer(), fallback=html(t"<p>Back on the beach.</p>"))}
        <button onclick={toggle}>{"Paddle in" if surfing() else "Paddle out"}</button>
      </{Card}>
    """)


render(App(), "#app")
```

## How it works

- **Children.** `Card` places whatever is nested in it at `{children}`. `<{Card} title="Crew">...</{Card}>` is the tag form of a call, and it reads well around a block of markup.
- **Forwarded attributes.** `**attrs` collects the props that `Card` doesn't declare, here `id`, and `<section {attrs}>` puts them on the element.
- **Actions.** [`@action`][wybthon.action] wraps work that takes time. `invite.pending()` is true until it finishes, which changes the button's text and disables it.
- **Cleanup.** [`on_settled`][wybthon.on_settled] runs `start` once the timer is on the page. The function that `start` returns runs when the timer goes away, so **Paddle in** stops the task, and **Paddle out** creates a fresh timer.
- **Lazy branches.** `Timer()` inside [`Show`][wybthon.Show] is created only when the condition is true.

## Next steps

- Read the [Authoring patterns guide](../guides/authoring-patterns.md) for more recipes like these.
- Read [Components](../concepts/components.md) and [Lifecycle and ownership](../concepts/lifecycle.md).
