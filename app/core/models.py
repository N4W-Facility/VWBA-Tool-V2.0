"""Definitions read from config/texts/*.json."""
from dataclasses import dataclass, field


@dataclass
class InputField:
    """One input of an activity.

    Params:
        key     -- Name of the value for core/actions.py.
        label   -- Text shown in the UI.
        unit    -- Unit shown next to the field.
        type    -- 'number', 'series' (CSV file) or 'fractions' (list).
        default -- Initial text. Empty means the user must fill it.
        min/max -- Limits of a number, as in the MATLAB app.
        source  -- Name of the "Global Database" value, if the field has one.
    """
    key:     str
    label:   str
    unit:    str = ""
    type:    str = "number"
    default: float | str = ""
    min:     float | None = None
    max:     float | None = None
    source:  str = ""


@dataclass
class MethodInfo:
    """Methodology description shown in the right panel."""
    title: str
    body:  str


@dataclass
class Activity:
    """One calculation of a view.

    Params:
        key        -- Activity of core/actions.py.
        label      -- Name shown in the selector.
        inputs     -- Fields.
        method     -- Description.
        indicators -- Result keys with the text shown next to each value.
        unit       -- Unit of the results.
    """
    key:        str
    label:      str
    inputs:     list[InputField]
    method:     MethodInfo
    indicators: dict = field(default_factory=dict)
    unit:       str = "m³/yr"
