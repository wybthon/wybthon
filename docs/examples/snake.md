---
description: The game of Snake in about 100 lines of Python with Wybthon, SVG, and the keyboard.
---

# Snake

Naturally. Run it, press **Play**, and steer with the arrow keys or the buttons.

```python live title="snake.py" sample="Snake"
import asyncio
import random

from wybthon import component, create_effect, create_signal, html, render

SIZE = 12
MOVES = {
    "ArrowUp": (0, -1),
    "ArrowDown": (0, 1),
    "ArrowLeft": (-1, 0),
    "ArrowRight": (1, 0),
}
CELLS = [(x, y) for y in range(SIZE) for x in range(SIZE)]


@component
def Snake():
    body, set_body = create_signal([(5, 2), (4, 2), (3, 2)])  # head first
    food, set_food = create_signal((9, 2))
    move, set_move = create_signal((1, 0))
    playing, set_playing = create_signal(False)

    def step():
        (x, y), (dx, dy) = body()[0], move()
        head = ((x + dx) % SIZE, (y + dy) % SIZE)  # the edges wrap around
        if head in body():
            set_playing(False)
        elif head == food():
            grown = [head, *body()]
            set_body(grown)
            set_food(random.choice([cell for cell in CELLS if cell not in grown]))
        else:
            set_body([head, *body()[:-1]])

    async def loop():
        while True:
            await asyncio.sleep(0.16)
            step()

    create_effect(playing, lambda on: asyncio.ensure_future(loop()).cancel if on else None)

    def start():
        set_body([(5, 2), (4, 2), (3, 2)])
        set_move((1, 0))
        set_playing(True)

    def steer(dx, dy):
        (x, y), (neck_x, neck_y) = body()[:2]
        # The snake can't turn back on itself.
        if ((x + dx) % SIZE, (y + dy) % SIZE) != (neck_x, neck_y):
            set_move((dx, dy))

    def press(event):
        if event.key in MOVES:
            event.prevent_default()
            steer(*MOVES[event.key])

    def arrow(symbol, label, key):
        def turn():
            steer(*MOVES[key])

        return html(t"<button onclick={turn} aria-label={label}>{symbol}</button>")

    def color(cell):
        if cell == food():
            return "#f6da48"
        if cell in body():
            return "#0f6fb0" if cell == body()[0] else "#1aa5e2"
        return "#8881"

    def square(cell):
        x, y = cell
        return html(t'<rect x={x} y={y} width=".9" height=".9" rx=".2" fill={color(cell)} />')

    return html(t"""
      <div tabindex="0" onkeydown={press} aria-label="Snake: steer with the arrow keys">
        <p>
          <button onclick={start}>{"Restart" if playing() else "Play"}</button>
          Length: {len(body())}
        </p>
        <svg viewBox={f"0 0 {SIZE} {SIZE}"} width="300" style="max-width: 100%">
          {[square(cell) for cell in CELLS]}
        </svg>
        <p>
          {arrow("←", "Left", "ArrowLeft")}
          {arrow("↑", "Up", "ArrowUp")}
          {arrow("↓", "Down", "ArrowDown")}
          {arrow("→", "Right", "ArrowRight")}
        </p>
      </div>
    """)


render(Snake(), "#app")
```

## How it works

- The game is four signals: the body, the food, the direction, and whether it's running. `step` works out the next move.
- The board is SVG in a template, one `<rect>` per square. Each square reads the body and the food for its own `fill`, so a step recomputes the colors and touches only the few that changed.
- An effect starts the loop when `playing` turns true and cancels it when it turns false, as in the [Stopwatch](stopwatch.md).
- `onkeydown` is on the surrounding `<div>`, so it hears the keys while the focus is on any button inside it.

## Try it

Open it in the playground and make the snake speed up as it grows, or make the walls solid.

## Next steps

- Read [Events](../concepts/events.md) for keyboard and pointer events.
- Read [Templates](../concepts/templates.md) for SVG and attributes.
