---
description: API reference for wybthon.forms, covering form state, control bindings, validators, submit handlers, and ARIA attributes.
---

# `wybthon.forms` { #wybthon.forms }

Form state built on signals, bindings for controls, validators, and submit handlers. Import these names from `wybthon.forms`; the top-level `wybthon` package doesn't export them. For a guided tour, see [Forms](../concepts/forms.md).

```python
from wybthon import component, html
from wybthon.forms import (
    bind_checkbox,
    bind_text,
    email,
    form_state,
    on_submit_validated,
    required,
)


@component
def Signup():
    fields = form_state({"email": "", "agree": False})
    rules = {"email": [required(), email()]}

    def save(form):
        print(form.data())

    return html(t"""
      <form novalidate onsubmit={on_submit_validated(rules, save, fields)}>
        <label>Email <input {bind_text(fields["email"], validators=rules["email"])}></label>
        <span role="alert">{fields["email"].error()}</span>
        <label><input type="checkbox" {bind_checkbox(fields["agree"])}> I agree</label>
        <button>Sign up</button>
      </form>
    """)
```

## State

| Name | Description |
| --- | --- |
| [`form_state`][wybthon.forms.form_state] | `{name: initial value}` to a [`FormState`][wybthon.forms.FormState]. |
| [`FormState`][wybthon.forms.FormState] | A dict of fields, with `dirty`, `validating`, `submitting`, and `submit_error` signals, and `data()`, `reset()`, and `await submit(handler, rules=...)`. |
| [`Field`][wybthon.forms.Field] | One field: `value`, `error`, `touched`, `dirty`, and `validating` signals; `set_value`, `set_error`, and `set_touched`; and `validate()`, `validate_async()`, and `reset()`. |

Editing a field, resetting it, or disposing the component that created it cancels async validation in progress.

## Bindings

Each returns a dict of props to spread onto a control (`<input {bind_text(field)}>`) or to pass to [`h()`][wybthon.vnode.h].

| Name | Props | Notes |
| --- | --- | --- |
| [`bind_text`][wybthon.forms.bind_text] | `value`, `on_input`, `on_compositionend` | Takes `validators=`, `parse=`, and `format=`. Waits for an input method to finish composing. |
| [`bind_number`][wybthon.forms.bind_number] | `bind_text`'s, `type`, and `step` | Stores a `float`, or `None` for an empty input. Takes `validators=`. |
| [`bind_checkbox`][wybthon.forms.bind_checkbox] | `checked`, `on_change` | Stores a `bool`. |
| [`bind_select`][wybthon.forms.bind_select] | `value`, `on_change` | Stores the chosen option's value. |
| [`bind_multiselect`][wybthon.forms.bind_multiselect] | `multiple`, `selected_values`, `on_change` | Stores a list of the chosen options' values. |

Every binding marks the field touched. `bind_text` and `bind_number` replace the error on each input; the others clear it.

## Validation

| Name | Description |
| --- | --- |
| `Validator` | The type `(value) -> str | None`. |
| `AsyncValidator` | The same, or a function that returns an awaitable of it. |
| [`required`][wybthon.forms.required], [`min_length`][wybthon.forms.min_length], [`max_length`][wybthon.forms.max_length], [`email`][wybthon.forms.email] | Make validators, with an optional message. `email()` accepts empty text. |
| [`rules_from_schema`][wybthon.forms.rules_from_schema] | Make a rules dict from data such as `{"name": {"required": True}}`. |
| [`validate`][wybthon.forms.validate] | The first message for a value, or `None`. |
| [`validate_field`][wybthon.forms.validate_field], [`validate_form`][wybthon.forms.validate_form] | Validate a field or a form, storing the errors and marking fields touched. |

## Submitting and accessibility

| Name | Description |
| --- | --- |
| [`on_submit`][wybthon.forms.on_submit] | `on_submit(handler, form)`: prevent the browser's submit, and call `handler(form)`. |
| [`on_submit_validated`][wybthon.forms.on_submit_validated] | `on_submit_validated(rules, handler, form)`: the same, only when every rule passes. |
| [`a11y_control_attrs`][wybthon.forms.a11y_control_attrs] | `aria_invalid` and `aria_describedby` for a control, live. |
| [`error_message_attrs`][wybthon.forms.error_message_attrs] | `id`, `role="alert"`, and `aria_live="polite"` for the element that shows the message. |

`handler` may be an `async def` function.

## Reference

::: wybthon.forms

## Next steps

- [Forms](../concepts/forms.md): the guide, with examples you can run.
- [Forms example](../examples/forms.md): a complete form.
- [Events](events.md): the `DomEvent` these handlers receive.
