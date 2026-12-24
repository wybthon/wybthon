---
description: A to-do list in Wybthon with a store of dataclasses, a form, filters, and rows that update in place.
---

# To-do list

A list you can add to, check off, and filter. The data lives in a store of dataclasses.

```python live title="todos.py" sample="To-do list"
from dataclasses import dataclass, field

from wybthon import For, Show, component, create_memo, create_signal, create_store, html, render


@dataclass
class Todo:
    id: int
    title: str
    done: bool = False


@dataclass
class State:
    todos: list[Todo] = field(default_factory=list)


FILTERS = ["All", "Active", "Done"]


@component
def App():
    first = [Todo(1, "Check the tide", done=True), Todo(2, "Wax the board")]
    state, set_state = create_store(State(first))
    title, set_title = create_signal("")
    chosen, set_chosen = create_signal("All")

    def visible():
        wanted = {"All": (True, False), "Active": (False,), "Done": (True,)}[chosen()]
        return [todo for todo in state.todos if todo.done in wanted]

    left = create_memo(lambda: sum(not todo.done for todo in state.todos))

    def edit_title(event):
        set_title(event.target.value)

    def add(event):
        event.prevent_default()
        new_id = max((todo.id for todo in state.todos), default=0) + 1
        todo = Todo(new_id, title())
        set_state(lambda draft: draft.todos.append(todo))
        set_title("")

    def clear_done():
        def edit(draft):
            draft.todos = [todo for todo in draft.todos if not todo.done]

        set_state(edit)

    def row(todo, index):
        def toggle(event):
            checked = event.target.checked

            def edit(draft):
                next(item for item in draft.todos if item.id == todo.id).done = checked

            set_state(edit)

        return html(t"""
          <li>
            <label class={"done" if todo.done else ""}>
              <input type="checkbox" checked={todo.done} onchange={toggle}> {todo.title}
            </label>
          </li>
        """)

    def filter_button(name):
        def choose():
            set_chosen(name)

        return html(t"""
          <button onclick={choose} aria-pressed={"true" if chosen() == name else "false"}>
            {name}
          </button>
        """)

    def clear_button():
        return html(t"<button onclick={clear_done}>Clear done</button>")

    return html(t"""
      <form onsubmit={add}>
        <label>New task <input value={title()} oninput={edit_title} required></label>
        <button>Add</button>
      </form>
      <p>{[filter_button(name) for name in FILTERS]}</p>
      <ul style="list-style: none; padding: 0">{For(visible(), row)}</ul>
      <p class="muted">{left()} left to do</p>
      {Show(left() < len(state.todos), clear_button)}
    """)


render(App(), "#app")
```

## How it works

- [`create_store`][wybthon.create_store] holds the whole list. Reading `todo.done` in a row makes that row depend on that one field, so checking a box updates one class name and one checkbox.
- `set_state` takes a function that edits a **draft**. `draft.todos.append(todo)` and `item.done = checked` are ordinary Python, and all the changes in one edit appear together.
- [`For`][wybthon.For] keeps each row's elements while its to-do stays in the list, so filtering doesn't rebuild the rows that remain.
- `toggle` finds the to-do by `id` and not by its row number. The row's position in a filtered list isn't its position in the store.
- `left` is a [memo][wybthon.create_memo] because two places read it.
- `FILTERS` never changes, so a list comprehension is enough for its buttons. `For` is for lists that do.

## Next steps

- Check fields as people type with [Forms](forms.md).
- Read [Stores](../concepts/stores.md) for drafts, nested data, and reconciling.
- Save the list in the browser, as the [tutorial](../tutorial/ship.md#save-the-log) does.
