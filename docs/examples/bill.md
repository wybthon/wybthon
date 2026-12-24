---
description: A bill splitter in Wybthon, where every total is worked out from three inputs.
---

# Bill splitter

Change any number, and the totals follow.

```python live title="bill.py" sample="Bill splitter"
from wybthon import component, create_signal, html, render


@component
def App():
    bill, set_bill = create_signal(84)
    tip, set_tip = create_signal(15)
    people, set_people = create_signal(3)

    def edit_bill(event):
        set_bill(float(event.target.value or 0))

    def edit_tip(event):
        set_tip(int(event.target.value))

    def edit_people(event):
        set_people(max(1, int(float(event.target.value or 1))))

    def total():
        return bill() * (1 + tip() / 100)

    return html(t"""
      <p><label>Bill
        <input type="number" min="0" step="0.01" value={bill()} oninput={edit_bill}>
      </label></p>
      <p><label>Tip
        <input type="range" max="30" value={tip()} oninput={edit_tip}>
      </label> {tip()}%</p>
      <p><label>People
        <input type="number" min="1" value={people()} oninput={edit_people}>
      </label></p>
      <p>Total: {total():.2f}</p>
      <p><strong>Each pays {total() / people():.2f}</strong></p>
    """)


render(App(), "#app")
```

## How it works

- Only what the reader enters is a signal. The totals are worked out from the three signals, so they can't get out of step with them.
- `total` is a plain function. Markup that calls it reads `bill` and `tip` through it, and updates when either one changes. For slower work, use [`create_memo`][wybthon.create_memo], which remembers the result.
- `{total():.2f}` uses Python's own format syntax. An expression in a template can also take a conversion such as `!r`.
- An input's value is always text, so each handler converts it. A number input that's empty, or that holds something that isn't a number, gives an empty string, and `or` supplies a fallback.

## Next steps

- Read [Templates](../concepts/templates.md) for formatting, attributes, and inputs.
- See a [form with validation](forms.md).
