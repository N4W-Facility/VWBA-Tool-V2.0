"""Figures (MATLAB: Plot_TS_SWY.m). Uses matplotlib without a GUI backend."""
import numpy as np
from matplotlib.figure import Figure

from .indicators.conservation import SeasonalResult

_DROUGHT_STYLES = (
    ("Wet period", (82, 140, 86), 0.80),
    ("Mild Drought", (255, 230, 153), 0.80),
    ("Moderate Drought", (243, 221, 221), 0.85),
    ("Severe Drought", (217, 134, 134), 0.95),
    ("Extreme Drought", (180, 82, 82), 0.99),
)
_SOIL_COLOR = (0, 0.75, 0.75)


def seasonal_figure(result: SeasonalResult) -> Figure:
    """SPI, precipitation, soil water of both scenarios and recharge benefit."""
    fig = Figure(figsize=(15, 22), facecolor="white", layout="constrained")
    axes = fig.subplots(5, 1)
    spi = result.spi

    ax = axes[0]
    widths = np.diff(np.append(spi.dates, spi.dates[-1] + np.timedelta64(31, "D")))
    for number, (label, rgb, alpha) in enumerate(_DROUGHT_STYLES, start=1):
        height = np.where(spi.drought_class == number, spi.spi, 0.0)
        color = tuple(v / 255 for v in rgb)
        ax.bar(spi.dates, height, width=widths, align="edge", color=color,
               edgecolor=color, alpha=alpha, label=label)
    margin = np.timedelta64(12, "D")
    ax.set_xlim(result.dates.min() - margin, result.dates.max() + margin)
    ax.legend(loc="upper left", ncols=5, fontsize=10)
    ax.set_xlabel("Time (months)", fontweight="bold", fontsize=16)
    ax.set_ylabel("Standardized\nPrecipitation Index", fontweight="bold", fontsize=16)

    panels = (
        (result.precipitation, "Precipitation (mm)", None),
        (result.soil_water_bau, "Soil Water Content - BaU (mm)", _SOIL_COLOR),
        (result.soil_water_nbs, "Soil Water Content - NbS (mm)", _SOIL_COLOR),
        (result.recharge_gain_m3, r"VWB (m$^3$)", None),
    )
    for ax, (values, label, color) in zip(axes[1:], panels):
        ax.plot(result.dates, values, color=color, linewidth=0.8)
        ax.set_xlabel("Time (day)", fontweight="bold", fontsize=16)
        ax.set_ylabel(label, fontweight="bold", fontsize=16)
    for ax in axes:
        ax.tick_params(labelsize=13)
    return fig


def save_seasonal_figure(path, result: SeasonalResult, dpi: int = 100) -> None:
    """Save the figure (SPI.png in the MATLAB project folder)."""
    seasonal_figure(result).savefig(path, dpi=dpi)
