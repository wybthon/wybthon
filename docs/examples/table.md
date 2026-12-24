---
description: A table in Wybthon that you can search and sort by any column, built with memos and keyed rows.
---

# Sortable table

Search the list, and click a heading to sort. Click it again to reverse the order.

```python live title="table.py" sample="Sortable table"
from wybthon import For, component, create_memo, create_signal, html, render

SPOTS = [
    {"name": "Jaws", "country": "Hawaii", "height": 18.0},
    {"name": "Mavericks", "country": "California", "height": 15.0},
    {"name": "Nazaré", "country": "Portugal", "height": 24.0},
    {"name": "Teahupo'o", "country": "Tahiti", "height": 7.0},
    {"name": "Snapper Rocks", "country": "Australia", "height": 2.5},
    {"name": "Uluwatu", "country": "Bali", "height": 4.5},
]
COLUMNS = [("name", "Spot"), ("country", "Place"), ("height", "Biggest wave (m)")]


@component
def App():
    search, set_search = create_signal("")
    column, set_column = create_signal("height")
    descending, set_descending = create_signal(True)

    def edit_search(event):
        set_search(event.target.value)

    def matching():
        text = search().lower()
        return [s for s in SPOTS if text in f"{s['name']} {s['country']}".lower()]

    matches = create_memo(matching)

    def in_order():
        return sorted(matches(), key=lambda spot: spot[column()], reverse=descending())

    rows = create_memo(in_order)

    def header(key, label):
        def sort():
            set_descending(lambda value: not value if column() == key else key == "height")
            set_column(key)

        def direction():
            if column() != key:
                return "none"
            return "descending" if descending() else "ascending"

        def arrow():
            return {"none": "", "ascending": " ▲", "descending": " ▼"}[direction()]

        return html(t"""
          <th aria-sort={direction()}>
            <button onclick={sort}>{label}{arrow()}</button>
          </th>
        """)

    def row(spot, index):
        return html(t"""
          <tr>
            <td>{spot["name"]}</td>
            <td>{spot["country"]}</td>
            <td>{spot["height"]}</td>
          </tr>
        """)

    return html(t"""
      <label>Search <input type="search" value={search()} oninput={edit_search}></label>
      <table>
        <thead><tr>{[header(key, label) for key, label in COLUMNS]}</tr></thead>
        <tbody>{For(rows(), row)}</tbody>
      </table>
      <p class="muted">{len(rows())} of {len(SPOTS)} spots</p>
    """)


render(App(), "#app")
```

## How it works

- `matches` and `rows` are [memos][wybthon.create_memo]. Typing in the search box runs `matches`, and then `rows` if the list of matches changed. Changing the sort order runs only `rows`, since `matches` doesn't read the column.
- [`For`][wybthon.For] moves the existing rows into their new order. It creates a row only when a spot comes back into the results.
- `header` is a plain function that returns markup, called once per column.
- `aria-sort` tells screen readers which column the table is sorted by.

For thousands of rows, use [`VirtualFor`][wybthon.virtual.VirtualFor], which keeps only the visible ones on the page.

## Next steps

- Read [Performance](../guides/performance.md) for large lists.
- See [`For`, `Repeat`, and the other flow controls](../api/flow.md).
