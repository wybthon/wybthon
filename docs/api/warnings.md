---
description: "What Wybthon checks in dev mode, how to turn it off in production, and how to silence or fail tests on its warnings."
---

# Dev-mode warnings { #wybthon._warnings }

While you develop, Wybthon watches for common mistakes, such as reading a signal where the read can't be tracked. Some of them raise an error. Others issue a [`WybthonWarning`][wybthon.WybthonWarning] that names the component and suggests the fix. Production builds skip these checks.

```python
from wybthon import is_dev_mode, set_dev_mode

set_dev_mode(False)
is_dev_mode()  # False
```

Dev mode is on by default. `wyb build` turns it off for you before your app starts, and `wyb serve` does the same on the server. Call [`set_dev_mode(False)`][wybthon.set_dev_mode] yourself if you start the app some other way, such as rendering from your own web server.

## What dev mode adds

| Check | Result |
| --- | --- |
| A signal, memo, or prop is read at the top level of a component's body | A warning |
| [`For`][wybthon.For] receives a plain list that can't update | A warning |
| [`on_flush`][wybthon.on_flush] is called while a component is being set up | A warning |
| A value can't be sent from the server to the browser | A warning |
| A signal or store is written where writes aren't allowed, such as inside a memo | [`WriteInScopeError`][wybthon.WriteInScopeError] |
| A component gets an unknown prop, or misses a required one | `TypeError` |
| A template reaches `html` without having been compiled | [`TemplateError`][wybthon.TemplateError] |
| An error is logged | Its traceback is printed, too |

Error messages are still printed to `stderr` in production, without the traceback.

## Handling the warnings

They're ordinary Python warnings, so the [`warnings`](https://docs.python.org/3/library/warnings.html) module and pytest work on them as usual. To make a test run fail on any of them, add this to `pyproject.toml`:

```toml
[tool.pytest.ini_options]
filterwarnings = ["error::wybthon.WybthonWarning"]
```

To silence them in a script, call `warnings.simplefilter("ignore", WybthonWarning)`.

Each warning is issued once per process for the same component and value, so a component that mounts a thousand times doesn't repeat itself. For the same reason, `pytest.warns(WybthonWarning)` sees a given warning only in the first test that triggers it.

The functions below, other than `set_dev_mode`, `is_dev_mode`, and `WybthonWarning`, are internal. Import those three from `wybthon`.

## Reference

::: wybthon._warnings

## Next steps

- [Concepts: Reactivity](../concepts/reactivity.md): which reads are tracked
- [Guides: Testing](../guides/testing.md)
- [Troubleshooting](../meta/troubleshooting.md)
