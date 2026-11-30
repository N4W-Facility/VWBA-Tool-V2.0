"""Widget factories so that every screen uses the theme in the same way."""
import customtkinter as ctk

from app.core.paths import THEME

C = THEME["colors"]
F = THEME["fonts"]
L = THEME["layout"]


def font(size: str = "size_body", bold: bool = False):
    return (F["family"], F[size], "bold") if bold else (F["family"], F[size])


def label(master, text="", size="size_body", bold=False, color="text_secondary", **kwargs):
    kwargs.setdefault("anchor", "w")
    kwargs.setdefault("justify", "left")
    return ctk.CTkLabel(master, text=text, font=font(size, bold), text_color=C[color], **kwargs)


def entry(master, variable, width=140, **kwargs):
    return ctk.CTkEntry(
        master, textvariable=variable, width=width, height=L["input_height"],
        fg_color=C["bg_input"], border_color=C["border"], border_width=1,
        text_color=C["text_primary"], font=font(), corner_radius=L["corner_radius_sm"], **kwargs)


def primary_button(master, text, command, width=160, height=36, **kwargs):
    return ctk.CTkButton(
        master, text=text, command=command, width=width, height=height,
        font=font("size_body", True), fg_color=C["accent"], hover_color=C["accent_hover"],
        text_color="#FFFFFF", corner_radius=L["corner_radius_sm"], **kwargs)


def secondary_button(master, text, command, width=90, height=32, **kwargs):
    return ctk.CTkButton(
        master, text=text, command=command, width=width, height=height,
        font=font("size_label"), fg_color=C["bg_nav_active"], hover_color=C["border"],
        text_color=C["accent"], corner_radius=L["corner_radius_sm"], **kwargs)


def checkbox(master, text, variable, **kwargs):
    return ctk.CTkCheckBox(
        master, text=text, variable=variable, font=font("size_label"),
        text_color=C["text_primary"], fg_color=C["accent"], hover_color=C["accent_hover"],
        border_color=C["text_secondary"], checkbox_width=18, checkbox_height=18, **kwargs)


def card(master, **kwargs):
    return ctk.CTkFrame(master, fg_color=C["bg_card"], corner_radius=L["corner_radius"], **kwargs)


def format_value(value) -> str:
    """Text of a number placed in an input field (never loses precision visibly)."""
    return value if isinstance(value, str) else f"{value:.10g}"
