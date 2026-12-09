"""Frozen-control behaviour of the shared pill (Flet 1.1 component contract)."""

from __future__ import annotations

import dataclasses

import flet as ft

from components.ui import pill_dropdown


def _walk(value):
    if dataclasses.is_dataclass(value):
        yield value
        for field in dataclasses.fields(value):
            if not field.metadata.get("skip", False):
                yield from _walk(getattr(value, field.name))
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _walk(item)


def _freeze(value) -> None:
    """The marker Flet's component/frozen diff puts on every control."""
    for item in _walk(value):
        if isinstance(item, ft.Control):
            object.__setattr__(item, "_frozen", True)


def _face(button: ft.PopupMenuButton, value: str) -> ft.Text:
    return next(item for item in _walk(button) if isinstance(item, ft.Text) and item.value == value)


def test_pill_updates_its_face_in_an_imperative_dialog():
    selected: list[str] = []
    button = pill_dropdown("Limit", ft.Icons.FILTER_ALT, ["25", "50"], "25", selected.append)
    face = _face(button, "25")

    button.items[1].on_click(None)

    assert selected == ["50"]
    assert face.value == "50"
    assert button.items[1].content.controls[1].visible is True


def test_pill_does_not_mutate_a_frozen_component_control():
    selected: list[str] = []
    button = pill_dropdown("Limit", ft.Icons.FILTER_ALT, ["25", "50"], "25", selected.append)
    face = _face(button, "25")
    _freeze(button)

    # The owner re-renders from state; the old frozen instance must be left
    # alone and, above all, must not raise out of the click handler.
    button.items[1].on_click(None)

    assert selected == ["50"]
    assert face.value == "25"
