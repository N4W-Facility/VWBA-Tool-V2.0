# How the tool works

The tool estimates two kinds of benefits of water stewardship activities, each with the methods of its guide (World Resources Institute and partners):

- **Volumetric water benefits** (VWB, VWBA guide): cubic metres of water captured, provided, treated or restored. They are calculated over a basin with the global database. Each indicator follows one appendix of the guide.
- **Water quality benefits** (WQB, WQBA guide): pollution that no longer reaches a water body, as a load (kg/yr) or a percent reduction. They need no basin: you enter the values. See [Water quality benefits](wiki:wqba).

A project accounts for one kind or both. This wiki explains how the tool applies each method, where every parameter comes from and which assumptions it makes. The rest of this page is about volumetric benefits.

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

Each tab opens with a **Method** card: what the indicator estimates, its equations and, under **Calculation steps**, the steps of the calculation. They are the same as in the page of the indicator in this wiki, which adds the parameters, a worked example and the references.

Some tabs start with an **Estimation method** selector. The first option is the default; the others are options of the same appendix (for example, a metered volume instead of beneficiaries). The tab shows only the fields of the chosen method, and the **Method** card shows its equations. Fields marked **optional** may be left empty: the text of the field says what happens then (usually, a cap is not applied).

Every number has limits taken from the appendix or from its physical meaning (for example, a Curve Number is greater than 0 and at most 100). The **Calculate** button stays disabled while a value is outside its limits.

## Data

- [Overview](wiki:data-overview): every layer of the global database, its source and how it is clipped to the basin.
- [Land cover](wiki:data-land-cover), [Curve Number](wiki:data-curve-number), [Soil](wiki:data-soil) and [Climate](wiki:data-climate): how each group of layers was prepared and the decisions behind it.
- [Method parameters](wiki:data-parameters): default values taken from the literature.

## Methods

| Block | Indicator | Appendix |
|---|---|---|
| Agricultural practices | [AP1 – Reduced runoff](wiki:ap1) | A-1 Curve Number |
| | [AP2 – Volume captured](wiki:ap2) | A-14 Soil water holding capacity |
| | [AP3 – Volume improved](wiki:ap3) | A-13 Nonpoint source pollutant reduction |
| Demand management | [WCN1](wiki:wcn1), [WCN2](wiki:wcn2), [WCN3](wiki:wcn3), [WCN4](wiki:wcn4) | A-2 Withdrawal and consumption |
| | [WCN5 – Land cover restoration](wiki:wcn5) | A-2 with the ET of Zhang et al. |
| Green and gray infrastructure | [GGI1 – Volume captured](wiki:ggi1) | A-5 Volume captured |
| | [GGI2 – Volume treated](wiki:ggi2) | A-6 Volume treated |
| | [GGI3 – Volume provided: supply](wiki:ggi3) | A-3 Volume provided |
| | [GGI4 – Volume provided: habitat](wiki:ggi4) | A-12 Habitat volume |
| | [GGI5 – Inundation](wiki:ggi5) | A-11 Inundation |
| | [GGI6 – Volume improved](wiki:ggi6) | A-13 Nonpoint source pollutant reduction |
| | [GGI7 – Increased recharge](wiki:ggi7) | A-4 Recharge |
| Land conservation and restoration | [CR – Avoided runoff](wiki:cr_runoff) | A-1 Curve Number |
| | [CR – Recharge and seasonal storage](wiki:cr_seasonal) | A-15 Recharge and seasonal water availability |
| WASH | [WASH – Volume provided](wiki:wash_provided) | A-3 Volume provided |
| | [WASH – Volume treated](wiki:wash_treated) | A-6 Volume treated |

## How the tool applies the appendices

Each method follows its appendix. Where the appendix leaves room for interpretation, these are the choices of the tool, and why:

| Where | What the tool does | Why |
|---|---|---|
| [CR – Recharge and seasonal storage](wiki:cr_seasonal) | Daily soil water balance with the equations of SWAT: actual evapotranspiration limited by the soil water, canopy storage within the same demand, percolation every day the soil is above field capacity, one year of spin-up. | Appendix A-15 asks for evapotranspiration, soil water and recharge "as calculated by a method such as SWAT". The balance closes every day: no water is created or lost. |
| [CR – Recharge and seasonal storage](wiki:cr_seasonal) | Soil water is averaged over the dry days; recharge is added. | Soil water is a stock: 1 mm more during the whole season is 1 mm, not 1 mm per day. Recharge is a flow. |
| [CR – Recharge and seasonal storage](wiki:cr_seasonal) | Net differences, with project minus baseline, also on days when the project gives less. | Appendix A-15: VWB = with project − baseline. Setting negative days to zero would count shifts in time as gains. |
| Conservation portfolio | Only forest of today that is lost in the baseline (BaU) is conserved. | Forest that would remain forest gives no benefit. |
| [AP3](wiki:ap3) and [GGI6](wiki:ggi6) | You enter the post-project runoff; limits of Appendix A-13. | The runoff without practices of the whole basin is neither post-project nor the area of the activity. |
| [GGI5 – Inundation](wiki:ggi5) | With minus without project, each condition with its own area, depth and inundations. | Appendix A-11: more inundation is the benefit. |
| [GGI7 – Increased recharge](wiki:ggi7) | Evaporation × water surface of the intervention; you enter the catchment that drains to it. | Evaporation is a depth; the catchment of the appendix is that of the intervention. |
| [GGI2](wiki:ggi2) and WASH – Volume treated | Every fraction improved is required. | An empty fraction leaves the mean undefined. |
| Basin, portfolio and soil water | The real area of each pixel on the WGS 84 ellipsoid. | A pixel in degrees covers less ground away from the equator: 12 % less at 28°, half at 60°. |
| Basin averages (CN, soil, canopy) | Averages weighted by the real area of each pixel. | Each pixel weighs as much as the ground it covers. |
| Daily precipitation and evapotranspiration of the basin | Each climate cell weighs the area of the basin inside it. | A cell that holds most of the basin counts most; a cell that only touches the box around the basin does not count ([Climate](wiki:data-climate)). |
| Carbon of the report in several countries | Factor of each country weighted by the real area of the basin in it. | A pixel near the poles covers less ground; counting pixels would overweight the country nearer the pole ([Report](wiki:report)). |
| Lakes and wetlands of the report | Share of each cell covered (GLWD v2) × its real area, on the grid of the layer. | Each cell counts once and with its own area ([Overview](wiki:data-overview)). |

Projects saved before a change of a form are updated when they are opened: GGI5 keeps its values in both conditions; GGI7 with evaporation must be calculated again after entering the water surface. CR – Recharge and seasonal storage must be calculated again: the results of the earlier soil water balance are removed. Projects saved before the real pixel areas get their basin area again when they are opened, and AP1, AP2, WCN5 and CR must be calculated again; the wetland area is updated when the global database is connected. Create the portfolios again to choose them with the real pixel areas.

### Estimation options

| Indicator | Options besides the default |
|---|---|
| [GGI1](wiki:ggi1) | Waterbody restoration or protection (area × depth) and sediment removed (Appendix A-5). |
| [GGI2](wiki:ggi2), [WASH – Volume treated](wiki:wash_treated) | Annual volume from the design capacity or from the beneficiaries, capped by the capacity (Appendix A-6). |
| [GGI3](wiki:ggi3), [WASH – Volume provided](wiki:wash_provided) | Metered volume, system capacity, rainwater harvesting, and a cap by the supply capacity (Appendix A-3). Days per year up to 366. |
| [GGI4](wiki:ggi4) | Minimum flow and duration for each condition (Appendix A-12). |
| [GGI7](wiki:ggi7) | Without catchment area, recharge without project, wetland ponding and groundwater storage (Appendix A-4). |

### Decisions of the tool

- **The basin is the unit of analysis** (see above).
- **Only dry periods count in CR – Recharge and seasonal storage.** Appendix A-15 lets the user choose a season of interest; the tool takes the days of the months with SPI < 0, when the water is most needed.
- **The baseline of conservation and restoration is the future land cover without project (BaU).** The scenario with project is that same land cover with the portfolio, so the difference comes only from the portfolio.
- **Simplified hydrology.** The Curve Number is fixed, the evapotranspiration is the reference one and canopy storage is the same in both scenarios; the appendices allow more detailed models.
