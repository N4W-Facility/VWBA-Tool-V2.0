"""Data models for the Water Benefit Accounting application."""
from dataclasses import dataclass, field


@dataclass
class InputField:
    """Definition of a single numeric input field.

    Params:
        key     -- Unique identifier used to retrieve the value.
        label   -- Display label shown in the UI.
        unit    -- Physical unit string (e.g. 'acres', '%', 'ac-ft').
        default -- Default numeric value.
    """
    key:     str
    label:   str
    unit:    str
    default: float = 0.0


@dataclass
class MethodInfo:
    """Methodology description shown in the right panel.

    Params:
        title -- Short title of the method.
        body  -- Full explanatory text.
        links -- List of dicts with keys 'label' and 'url'.
    """
    title: str
    body:  str
    links: list = field(default_factory=list)


@dataclass
class SubActivity:
    """A calculable sub-activity within a view.

    Params:
        key    -- Unique string identifier.
        label  -- Display name in the dropdown.
        inputs -- List of InputField definitions.
        method -- Associated MethodInfo.
    """
    key:    str
    label:  str
    inputs: list[InputField]
    method: MethodInfo


@dataclass
class CalcResult:
    """Result of a volume calculation.

    Params:
        volume_m3   -- Computed volume in m³/yr.
        tnc_acres   -- TNC acres entered by the user.
        subactivity -- Key of the sub-activity computed.
    """
    volume_m3:   float
    tnc_acres:   float
    subactivity: str
