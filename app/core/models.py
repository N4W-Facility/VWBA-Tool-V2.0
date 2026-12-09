"""Definitions read from config/texts/*.json."""
from dataclasses import dataclass, field


@dataclass
class InputField:
    """One input of an activity.

    Params:
        key     -- Name of the value for core/actions.py.
        label   -- Text shown in the UI.
        unit    -- Unit shown next to the field.
        type    -- 'number', 'series' (CSV file), 'fractions' (list) or
                   'choice' (one of options).
        default -- Initial text. Empty means the user must fill it.
        min/max -- Limits of a number (included).
        min_exclusive -- The minimum itself is not allowed (e.g. CN > 0).
        integer -- Only whole numbers (counts).
        source  -- Name of the "Global Database" value, if the field has one.
        optional -- It may be left empty (its value is then None).
        options -- For type 'choice': [{"value", "label"}]; the default is
                   the value used when nothing was saved. Each label is a
                   "###" title of the Equations section of the wiki page,
                   whose equations the Method card shows (core/wiki.py).
        when    -- {choice key: [values]}: the field only applies (is shown,
                   checked and passed) when that choice has one of the values.
    """
    key:     str
    label:   str
    unit:    str = ""
    type:    str = "number"
    default: float | str = ""
    min:     float | None = None
    max:     float | None = None
    source:  str = ""
    min_exclusive: bool = False
    integer: bool = False
    optional: bool = False
    options: list = field(default_factory=list)
    when:    dict = field(default_factory=dict)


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
        rules      -- [left, "<=", right, optional message]: the value of the
                      field "left" may not exceed that of "right" (e.g.
                      challenges addressed <= challenges caused).
    """
    key:        str
    label:      str
    inputs:     list[InputField]
    method:     MethodInfo
    indicators: dict = field(default_factory=dict)
    unit:       str = "m³/yr"
    rules:      list = field(default_factory=list)
