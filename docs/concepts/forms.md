---
description: Build forms in Wybthon with bound fields, sync and async validation, submission state, and accessible error messages.
---

# Forms

A form control needs a signal for its value and a handler that updates it. That's all a small form takes:

```python live title="search.py"
from wybthon import DomEvent, component, create_signal, html, render

BREAKS = ["Mavericks", "Pipeline", "Jeffreys Bay", "Teahupo'o", "Snapper Rocks"]


@component
def Search():
    query, set_query = create_signal("")

    def update(event: DomEvent):
        set_query(event.target.value)

    def matches():
        return [name for name in BREAKS if query().lower() in name.lower()]

    return html(t"""
      <label>Find a break <input value={query()} oninput={update}></label>
      <p>{", ".join(matches()) or "No match"}</p>
    """)


render(Search(), "#app")
```

Larger forms also need validation, error messages, and a way to submit. `wybthon.forms` has helpers for those. They aren't part of the top-level `wybthon` package, so import them from there.

## A form with validation

[`form_state`][wybthon.forms.form_state] makes a field for each entry of a dict. The `bind_*` helpers connect a field to a control, and [`on_submit_validated`][wybthon.forms.on_submit_validated] calls your function once every field passes its rules:

```python live title="signup.py"
from wybthon import component, create_signal, html, render
from wybthon.forms import (
    a11y_control_attrs,
    bind_checkbox,
    bind_text,
    email,
    error_message_attrs,
    form_state,
    min_length,
    on_submit_validated,
    required,
)


@component
def Signup():
    result, set_result = create_signal("")
    fields = form_state({"name": "", "email": "", "news": False})
    rules = {"name": [required(), min_length(2)], "email": [required(), email()]}

    def save(form):
        set_result(f"Saved {form.data()}")

    def text_field(name, label):
        field = fields[name]
        control = bind_text(field, validators=rules[name])
        described = a11y_control_attrs(field, described_by_id=f"{name}-err")
        return html(t"""
          <p>
            <label for={name}>{label}</label> <input id={name} {control} {described}>
            <span class="error" {error_message_attrs(id=f"{name}-err")}>{field.error()}</span>
          </p>
        """)

    return html(t"""
      <form novalidate onsubmit={on_submit_validated(rules, save, fields)}>
        {text_field("name", "Name")}
        {text_field("email", "Email")}
        <label><input type="checkbox" {bind_checkbox(fields["news"])}> Send me news</label>
        <button>Sign up</button>
      </form>
      <p>{result()}</p>
    """)


render(Signup(), "#app")
```

Submit it empty, and then start typing: each keystroke checks its field again.

- The helpers return dicts of props, which you spread onto the control with `{...}`.
- `novalidate` turns off the browser's own checks. Without it, the browser can block a submit before your handler sees it, for example over `type="email"`.
- Create the form's state inside the component, so each instance has its own.

## Fields

`form_state` returns a [`FormState`][wybthon.forms.FormState], a dict of [`Field`][wybthon.forms.Field] objects. Each field has signals you can read in the markup:

| Read | Change it with | Meaning |
| --- | --- | --- |
| `value()` | `set_value(value)` | The current value. |
| `error()` | `set_error(message)` | The latest message, or `None`. |
| `touched()` | `set_touched(flag)` | Whether the user has changed the control or the field has been validated. |
| `dirty()` | `reset()` | Whether the value differs from the starting one. |
| `validating()` | | Whether an async check is running. |

`set_value` updates the control on the page as well. It doesn't run the rules or clear the current error; call `field.validate(rules)` for that.

The form as a whole has `dirty()` and `validating()`, true when they're true for any field. `form.data()` returns the current values as a plain dict.

### Resetting

`field.reset()` and `form.reset()` go back to the starting values and clear the errors. Pass new values, and those become the starting point: `form.reset({"name": "Ada", "email": "ada@example.com"})` takes a value for every field.

Because `reset` has an optional parameter, `onclick={form.reset}` would pass it the click event. Wrap it:

```python
def clear():
    form.reset()


html(t'<button type="button" onclick={clear} disabled={not form.dirty()}>Reset</button>')
```

## Bindings

| Helper | Control | The field holds |
| --- | --- | --- |
| [`bind_text(field)`][wybthon.forms.bind_text] | A text `<input>` or a `<textarea>` | `str` |
| [`bind_number(field)`][wybthon.forms.bind_number] | An `<input>`, which becomes `type="number"` | `float`, or `None` when it's empty |
| [`bind_checkbox(field)`][wybthon.forms.bind_checkbox] | A checkbox | `bool` |
| [`bind_select(field)`][wybthon.forms.bind_select] | A `<select>` | The chosen option's value, a `str` |
| [`bind_multiselect(field)`][wybthon.forms.bind_multiselect] | A `<select>`, which becomes `multiple` | `list[str]` |

`bind_text` and `bind_number` take `validators=` and check on every keystroke. The others clear the field's error when the user makes a choice.

To store something other than the text itself, give `bind_text` a pair of functions:

```python
from datetime import date

html(t"<input {bind_text(fields['due'], parse=date.fromisoformat, format=str)}>")
```

If `parse` raises `ValueError` or `TypeError`, the field keeps its last good value, and the exception's message becomes the error.

## Validators

A validator takes a value and returns a message, or `None` when the value is fine. The built-in ones are functions that make validators, so you can word the message yourself:

| Validator | Rejects |
| --- | --- |
| [`required()`][wybthon.forms.required] | `None` and blank text. An unchecked box is `False`, which passes. |
| [`min_length(n)`][wybthon.forms.min_length], [`max_length(n)`][wybthon.forms.max_length] | Values whose text is too short or too long. |
| [`email()`][wybthon.forms.email] | Text that doesn't look like an address. Empty text passes, so add `required()` if you need one. |

Each takes a message as its last argument, as in `required("Please enter a name")`. The first message in the list wins.

A validator of your own is an ordinary function. This one compares two fields:

```python
def matches(other):
    def check(value):
        return None if value == other.value.peek() else "The passwords don't match"

    return check


rules = {"confirm": [required(), matches(fields["password"])]}
```

[`rules_from_schema`][wybthon.forms.rules_from_schema] builds the same kind of `rules` dict from plain data, such as `{"name": {"required": True, "min_length": 2}}`.

## Submitting

There are three ways to handle a submit:

| Use | When | Your function receives |
| --- | --- | --- |
| [`on_submit(save, form)`][wybthon.forms.on_submit] | There's nothing to check. | The form |
| [`on_submit_validated(rules, save, form)`][wybthon.forms.on_submit_validated] | The rules are ordinary functions. | The form |
| `await form.submit(save, rules=rules)` | A rule is async, or you want to show progress and failures. | A dict of values |

The first two return a handler for `onsubmit` that prevents the browser's own submit. With `form.submit`, you write the handler:

```python live title="reserve.py"
import asyncio
from contextlib import suppress

from wybthon import component, create_signal, html, render
from wybthon.forms import bind_text, form_state, required

TAKEN = {"ada", "grace"}


async def is_free(name):
    await asyncio.sleep(0.6)  # ask a server
    return f"{name} is taken" if name.lower() in TAKEN else None


async def reserve(values):
    await asyncio.sleep(0.6)
    if len(values["name"]) > 12:
        raise ValueError("The server doesn't like long names")


@component
def Reserve():
    form = form_state({"name": "Ada"})
    done, set_done = create_signal(False)

    async def submit(event):
        event.prevent_default()
        set_done(False)

        async def send(values):
            await reserve(values)
            set_done(True)

        with suppress(ValueError):  # shown below, from form.submit_error()
            await form.submit(send, rules={"name": [required(), is_free]})

    return html(t"""
      <form onsubmit={submit}>
        <label>Username <input {bind_text(form["name"])}></label>
        <button disabled={form.submitting()}>
          {"Checking..." if form.submitting() else "Reserve"}
        </button>
      </form>
      <p class="error">{form["name"].error() or form.submit_error()}</p>
      <p class="success">{"It's yours!" if done() else None}</p>
    """)


render(Reserve(), "#app")
```

`form.submit` runs in this order:

1. It validates every field. If one fails, it stops and returns `None`.
2. It calls your function with a copy of the values, and returns the result.
3. If your function raises, the exception is kept in `submit_error()` and raised again.

`submitting()` is `True` throughout. Calling `submit` again before it finishes raises `RuntimeError`, so disable the button. If the user edits a field while it's being checked, the submit stops without sending anything.

When a server rejects one field in particular, put its message there with `form["name"].set_error("That name is taken")`.

## Async validation

To check one field against a server, call `await field.validate_async(rules)`, where a rule may be an `async def`. For example, check when the user leaves the field:

```python
async def check_name():
    await form["name"].validate_async([required(), is_free])


html(t"""
  <input {bind_text(form["name"])} onblur={check_name}>
  <span>{"Checking..." if form["name"].validating() else form["name"].error()}</span>
""")
```

Editing the field cancels a check that's still running, so an old answer never replaces a newer one. So does removing the component.

## Accessible errors

- **Label every control.** Use `<label for="name">` with a matching `id`, or put the control inside its label.
- **Mark invalid controls.** Spread [`a11y_control_attrs(field, described_by_id="name-err")`][wybthon.forms.a11y_control_attrs] onto the control. While there's an error, it sets `aria-invalid="true"` and points `aria-describedby` at the message.
- **Announce the message.** Spread [`error_message_attrs(id="name-err")`][wybthon.forms.error_message_attrs] onto the element that shows it. A screen reader then reads the message when it appears. Keep the element on the page while it's empty.

`bind_text` shows an error from the first keystroke if you give it validators. To wait until the user leaves the field, bind it without them and validate on blur:

```python
def check():
    name.validate(rules["name"])


html(t"<input {bind_text(name)} onblur={check}>")
```

## Next steps

- [Forms example](../examples/forms.md): a complete form to copy from.
- [Form actions](full-stack.md#form-actions): forms that post to a server and work before Python has loaded.
- [Events](events.md): the event object and async handlers.
- [`forms` API reference](../api/forms.md): every helper.
