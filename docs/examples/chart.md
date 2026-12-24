---
description: An interactive SVG line chart in Wybthon, drawn in a template without a charting library.
---

# Chart

Drag the slider to read the tide at any time of day.

```python live title="chart.py" sample="Chart"
from math import cos, pi

from wybthon import component, create_signal, html, render

WIDTH, HEIGHT = 480, 160


def tide(hour):
    """The water's height in meters: high about every 12 and a half hours."""
    return 1.5 + 1.2 * cos(2 * pi * (hour - 4) / 12.4)


def across(hour):
    return hour / 24 * WIDTH


def up(meters):
    return HEIGHT - meters / 3 * HEIGHT


LINE = " ".join(f"{across(n / 4):.1f},{up(tide(n / 4)):.1f}" for n in range(97))
AREA = f"0,{HEIGHT} {LINE} {WIDTH},{HEIGHT}"


@component
def App():
    hour, set_hour = create_signal(9.0)

    def move(event):
        set_hour(float(event.target.value))

    def clock():
        return f"{int(hour()):02}:{int(hour() % 1 * 60):02}"

    def trend():
        return "rising" if tide(hour() + 0.1) > tide(hour()) else "falling"

    return html(t"""
      <p><strong>{clock()}</strong> {tide(hour()):.1f} m and {trend()}</p>
      <svg viewBox="0 0 480 160" width="100%" role="img" aria-label="Tide over a day">
        <polygon points={AREA} fill="#1aa5e2" opacity="0.25"></polygon>
        <polyline points={LINE} fill="none" stroke="#1aa5e2" stroke-width="3"></polyline>
        <circle cx={across(hour())} cy={up(tide(hour()))} r="9" fill="#f6da48"></circle>
      </svg>
      <label>Time
        <input type="range" max="23.75" step="0.25" value={hour()} oninput={move}>
      </label>
    """)


render(App(), "#app")
```

## How it works

- SVG is markup, so it goes in a template like any other element, and its attributes take expressions.
- The curve and the area under it never change, so they're worked out once, outside the component. Only the dot's `cx` and `cy` and the line of text read `hour`, so moving the slider changes those and nothing else.
- The text above the chart says what the dot shows. A reader who can't see the chart gets the same information from it.

A chart of live data works the same way: compute the points in a [memo][wybthon.create_memo], and put its value in `points`.

## Next steps

- See [Snake](snake.md), which draws its board with SVG.
- Read [Templates](../concepts/templates.md) for SVG and attributes.
