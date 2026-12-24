"""A Griffe extension: API pages open with their own prose, so module docstrings stay out of them."""

from __future__ import annotations

from typing import Any

import griffe


class DropModuleDocstrings(griffe.Extension):
    """Keep a module's docstring (which its page's introduction covers) from being repeated."""

    def on_module(self, *, mod: griffe.Module, **kwargs: Any) -> None:
        """Forget the docstring of a module Griffe has just read."""
        mod.docstring = None
