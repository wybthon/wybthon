---
description: A sign-up form in Wybthon with validation, accessible error messages, and a select and checkbox bound to state.
---

# Forms

A sign-up form that checks each field as you type and won't submit until everything is right. Try pressing **Sign up** straight away.

```python live title="forms.py"
from wybthon import Show, component, create_signal, html, render
from wybthon.forms import (
    a11y_control_attrs,
    bind_checkbox,
    bind_select,
    bind_text,
    email,
    error_message_attrs,
    form_state,
    min_length,
    on_submit_validated,
    required,
)


@component
def SignupForm():
    fields = form_state({"name": "", "email": "", "plan": "free", "news": False})
    name, mail, plan, news = (fields[key] for key in ("name", "email", "plan", "news"))
    rules = {"name": [required(), min_length(2)], "email": [required(), email()]}
    saved, set_saved = create_signal("")

    def save(fields):
        set_saved(f"Welcome, {name.value()}! You're on the {plan.value()} plan.")

    return html(t"""
      <form onsubmit={on_submit_validated(rules, save, fields)}>
        <p>
          <label for="name">Name</label>
          <input id="name" {bind_text(name, validators=rules["name"])}
            {a11y_control_attrs(name, described_by_id="name-error")}>
          <span class="error" {error_message_attrs(id="name-error")}>{name.error()}</span>
        </p>
        <p>
          <label for="email">Email</label>
          <input id="email" type="email" {bind_text(mail, validators=rules["email"])}
            {a11y_control_attrs(mail, described_by_id="email-error")}>
          <span class="error" {error_message_attrs(id="email-error")}>{mail.error()}</span>
        </p>
        <p>
          <label for="plan">Plan</label>
          <select id="plan" {bind_select(plan)}>
            <option value="free">Free</option>
            <option value="pro">Pro</option>
          </select>
          {Show(plan.value() == "pro", html(t"<small>Billed monthly.</small>"))}
        </p>
        <p><label><input type="checkbox" {bind_checkbox(news)}> Send me the newsletter</label></p>
        <button>Sign up</button>
      </form>
      <p class="success" role="status">{saved()}</p>
    """)


render(SignupForm(), "#app")
```

## How it works

- [`form_state`][wybthon.forms.form_state] makes one [`Field`][wybthon.forms.Field] per entry. A field has a `value`, an `error`, and a `touched`, each with a setter, such as `name.set_value("Ada")`.
- `{bind_text(name, ...)}` inside a tag is a **spread**: it adds the input's value and its handler together. [`bind_select`][wybthon.forms.bind_select] and [`bind_checkbox`][wybthon.forms.bind_checkbox] do the same for the other controls.
- [`on_submit_validated`][wybthon.forms.on_submit_validated] stops the browser from loading a new page, checks every field in `rules`, and calls `save` only when all of them pass.
- [`a11y_control_attrs`][wybthon.forms.a11y_control_attrs] and [`error_message_attrs`][wybthon.forms.error_message_attrs] connect each input to its message, so a screen reader announces the error with the field.

## Write your own rule

A validator is a function that takes the value and returns a message, or `None` when the value is fine:

```python
def no_spaces(value: str) -> str | None:
    return "Leave out the spaces" if " " in value else None


rules = {"username": [required(), no_spaces]}
```

## Describe the rules as data

[`rules_from_schema`][wybthon.forms.rules_from_schema] builds the same rules from a dictionary, which is handy when they come from a configuration file:

```python
from wybthon.forms import rules_from_schema

rules = rules_from_schema(
    {
        "name": {"required": True, "min_length": 2},
        "email": {"required": "We need your email", "email": True},
    }
)
```

## Next steps

- Read [Forms](../concepts/forms.md) for every binding and validator.
- Send a form to a Python function on your server with [form actions](../concepts/full-stack.md#form-actions).
