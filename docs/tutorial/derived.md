---
description: "Tutorial step 4: compute values from state with memos, and show parts of the page conditionally."
---

# Derived values

Now for a search box and a total. Neither needs new state beyond the search text itself: both can be computed from what the app already has.

```python live title="main.py"
from dataclasses import dataclass, field

from wybthon import For, Show, component, create_memo, create_signal, create_store, html, render


@dataclass
class Session:
    id: int
    spot: str
    waves: int


@dataclass
class Log:
    sessions: list[Session] = field(default_factory=list)


START = [Session(1, "Malibu", 12), Session(2, "Trestles", 7), Session(3, "Malibu", 19)]


@component
def App():
    log, set_log = create_store(Log(START))
    search, set_search = create_signal("")

    def edit_search(event):
        set_search(event.target.value)

    def matching():
        text = search().lower()
        return [session for session in log.sessions if text in session.spot.lower()]

    shown = create_memo(matching)
    total = create_memo(lambda: sum(session.waves for session in shown()))

    def row(session, index):
        return html(t"<li><strong>{session.spot}</strong>, {session.waves} waves</li>")

    def summary():
        return html(t"<p>{total()} waves in {len(shown())} sessions</p>")

    def nothing():
        return html(t"<p class='muted'>No sessions match {search()}.</p>")

    return html(t"""
      <h1>Surf log</h1>
      <label>Search <input type="search" value={search()} oninput={edit_search}></label>
      {Show(shown(), summary, fallback=nothing)}
      <ul>{For(shown(), row)}</ul>
    """)


render(App(), "#app")
```

## Memos remember a result

[`create_memo`][wybthon.create_memo] takes a function and returns another function that gives its result:

```python
shown = create_memo(matching)
total = create_memo(lambda: sum(session.waves for session in shown()))
```

You read a memo like a signal, with parentheses. It notes what its function reads, so `shown` depends on the search text and the sessions, and `total` depends on `shown`. Change the search text and both are worked out again. Until then, every read returns the remembered result.

You never say what a memo depends on, and you never update it yourself. That rules out a whole class of bug: a total that doesn't match its list.

!!! tip "Do I need a memo?"

    For something cheap that's used once, write it in the template: `{waves() * 2}`. Use a memo when several places read the result or when working it out takes real time.

## `Show` chooses what to display

[`Show`][wybthon.Show] takes a condition, what to show when it's true, and a `fallback` for when it isn't. An empty list is false in Python, so `shown()` works as the condition. Here, `summary` and `nothing` are functions that return the markup for each case. Short markup can go straight into the call.

Only the branch in use exists on the page. The other is created when the condition changes.

For a short piece of text, a conditional expression is enough, as in the [wave counter](state.md) from step 2: `{"wave" if waves() == 1 else "waves"}`.

## Try it

- Add a "Best day" line that shows the most waves in one session.
- Bring back the form from the [last step](lists.md). New sessions show up in the total, with no extra code.

## Next steps

- Continue to [Async data](async.md).
- [Reactivity](../concepts/reactivity.md) explains how signals, memos, and effects fit together.
