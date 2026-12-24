---
description: A stopwatch in Wybthon that starts and cancels an asyncio task from an effect.
---

# Stopwatch

State that drives something outside the page, here an `asyncio` task, and stops it again.

```python live title="stopwatch.py" sample="Stopwatch"
import asyncio
from time import perf_counter

from wybthon import For, component, create_effect, create_signal, html, render


@component
def Stopwatch():
    elapsed, set_elapsed = create_signal(0.0)
    running, set_running = create_signal(False)
    laps, set_laps = create_signal([])

    def run(is_running):
        if not is_running:
            return None
        started = perf_counter() - elapsed.peek()

        async def tick():
            while True:
                set_elapsed(perf_counter() - started)
                await asyncio.sleep(0.05)

        task = asyncio.ensure_future(tick())
        return task.cancel  # runs when `running` changes, or the component goes away

    create_effect(running, run)

    def toggle():
        set_running(lambda value: not value)

    def lap():
        set_laps(lambda times: [*times, elapsed()])

    def reset():
        set_running(False)
        set_elapsed(0.0)
        set_laps([])

    def row(time, index):
        return html(t"<li>{time:.2f} s</li>")

    return html(t"""
      <h2><output>{elapsed():.2f}</output> s</h2>
      <button onclick={toggle}>{"Stop" if running() else "Start"}</button>
      <button onclick={lap} disabled={not running()}>Lap</button>
      <button onclick={reset}>Reset</button>
      <ol>{For(laps(), row)}</ol>
    """)


render(Stopwatch(), "#app")
```

## How it works

- [`create_effect`][wybthon.create_effect] takes two functions. The first, `running`, says what to watch. The second, `run`, does the work each time that value changes.
- `run` returns a cleanup function. Wybthon calls it before the next run, and when the component goes away, so no task is left ticking.
- `elapsed.peek()` reads a signal without depending on it.
- `asyncio.sleep` and tasks work in the browser as they do anywhere else in Python.
- `{elapsed():.2f}` uses a format spec, as in an f-string.

The clock updates 20 times a second, and each update changes one piece of text.

## Next steps

- Read [Lifecycle and ownership](../concepts/lifecycle.md) for when cleanups run.
- See the same idea run a game in [Snake](snake.md).
