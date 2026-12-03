# How the tool works

The tool estimates the **volumetric water benefits** (VWB) of water stewardship activities with the methods of the VWBA guide (World Resources Institute and partners). Each indicator follows one appendix of the guide; this wiki explains how the tool applies it, where every parameter comes from and which assumptions it makes.

## From the basin to the report

```flow
Basin project :: Choose the outlet on the map. The tool delineates the basin and clips the global database to it: land cover, soils, climate layers and the daily precipitation and evapotranspiration series.
Portfolio :: For agricultural practices and for conservation, the tool selects the pixels where the activity would be implemented, following a priority, until the area you choose is covered.
Parameters :: Each indicator needs some values. Many have a **Database** button that computes them from the clipped layers; you can always type your own value.
Indicators :: The method of the appendix turns the parameters into a volume (m³ or m³/yr).
Report :: The results, the TNC metrics and the methods are exported to HTML or PDF.
```

## The unit of analysis is the basin

The appendices describe the benefit of each activity over the area where it is implemented. The tool reports the benefit **for the whole basin**:

- the water balance is not solved pixel by pixel inside the portfolio;
- the portfolio is a prioritization that changes with the area you choose;
- volumes therefore use the basin area and basin-average parameters (for example, an area-weighted Curve Number, as in the SCS method).

This is a design decision of the tool, not an error. The difference between the scenario without and with the activity comes only from the pixels of the portfolio, because they are the only ones that change.

## Who sets each value

| Label next to a field | Meaning |
|---|---|
| **From database** | Computed from the project layers with the Database button. |
| **Edited by you** | It had a database value and you changed it. |
| **You enter it** | The tool has no default: the value is yours. |

Every number has limits taken from the appendix or from its physical meaning (for example, a Curve Number is greater than 0 and at most 100). The **Calculate** button stays disabled while a value is outside its limits.

## Data

- [Overview](wiki:data-overview): every layer of the global database, its source and how it is clipped to the basin.
- [Land cover](wiki:data-land-cover), [Curve Number](wiki:data-curve-number), [Soil](wiki:data-soil) and [Climate](wiki:data-climate): how each group of layers was prepared and the decisions behind it.
- [Method parameters](wiki:data-parameters): default values taken from the literature.

## Methods

- [AP1 – Reduced runoff](wiki:ap1) (Appendix A-1, Curve Number method)
