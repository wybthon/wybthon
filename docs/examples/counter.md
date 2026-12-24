---
description: A counter in Wybthon with signals, a memo, and typed props with defaults.
---

# Counter

The smallest useful component: a value that changes, text derived from it, and props with defaults.

```python live title="counter.py"
from wybthon import component, create_memo, create_signal, html, render, untrack


@component
def Counter(initial: int = 0, step: int = 1):
    count, set_count = create_signal(untrack(lambda: initial))
    parity = create_memo(lambda: "even" if count() % 2 == 0 else "odd")

    def increment():
        set_count(lambda n: n + step)

    def reset():
        set_count(initial)

    return html(t"""
      <p>Count: <strong>{count()}</strong>, an {parity()} number. Doubled: {count() * 2}.</p>
      <button onclick={increment}>Add {step}</button>
      <button onclick={reset}>Reset</button>
    """)


render(Counter(initial=5, step=3), "#app")
```

## How it works

- `initial` and `step` are props, written as ordinary parameters. `Counter()` uses the defaults, and `Counter(initial=5, step=3)` sets both.
- `{count()}` and `{count() * 2}` update when `count` changes. Nothing else on the page is touched, and the component function doesn't run again.
- `count() * 2` is written in place because it's cheap. `parity` is a [memo][wybthon.create_memo], which caches its result. Use one when a value is costly to compute or read in several places.
- `increment` passes a function to `set_count`, which receives the current count. `reset` passes a plain value.
- `initial` seeds the signal, so the component reads it once with [`untrack`][wybthon.untrack]. That tells Wybthon, and your readers, that the count doesn't follow later changes to it. `reset` reads `initial` when it runs, so it goes back to the current value.

## Use it in a page

```python
from wybthon import component, html


@component
def App():
    return html(t"""
      <h1>Two counters</h1>
      {Counter()}
      {Counter(initial=10, step=5)}
    """)
```

Each counter has its own state. A misspelled prop, such as `Counter(stpe=5)`, is an error in your type checker, and in development it raises a `TypeError`.

## Test it

```python
from wybthon.testing import fire, render


def test_counter():
    with render(Counter(initial=5, step=2)) as screen:
        fire.click(screen.get_by_role("button", name="Add 2"))
        assert screen.get_by_text("7")
```

## Next steps

- Keep a list of things in the [To-do list](todos.md).
- Read [Reactivity](../concepts/reactivity.md) for signals and memos in depth.
