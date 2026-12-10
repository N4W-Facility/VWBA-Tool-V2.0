# D-2 – Simple Method

The Simple Method estimates the load that **runoff carries from a small area**, mostly urban: the rain that becomes runoff, from the land cover, times an **event mean concentration** (EMC) of the pollutant. The benefit is the load without the project minus the load with it, when the project changes the land cover.

- **Indicators:** reduced pollutant load; avoided pollutant load.
- **Method:** Simple Method (Schueler 1987), Appendix D-2 of the WQBA guide.

## Calculation flow

```flow
1. Runoff coefficient :: The composite Rv of each condition, from the shares of impervious cover, managed turf, mixed open space and forest, with the Rv of Table D2.1 for the hydrologic soil group.
2. Load :: Concentration × area × rainfall × fraction of rain events that produce runoff × Rv, for each condition.
3. Benefit :: Load without the project minus load with the project (kg/yr).
```

## Equations

```equation
R_v &= \frac{0.95\,\%I + R_{v,\mathrm{MT}}\,\%\mathrm{MT} + R_{v,\mathrm{MO}}\,\%\mathrm{MO} + R_{v,F}\,\%F}{100} && [-]
L &= k \times C \times A \times P \times P_j \times R_v && [\text{kg/yr}]
\mathrm{WQB} &= L_{\text{without}} - L_{\text{with}} && [\text{kg/yr}]
```

- $\%I$, $\%\mathrm{MT}$, $\%\mathrm{MO}$, $\%F$: shares of impervious cover, managed turf, mixed open space and forest (%). They must add up to 100.
- $C$: event mean concentration (mg/L; bacteria in cfu/100 mL); $A$: area (ha); $P$: annual rainfall (mm/yr); $P_j$: fraction of rain events that produce runoff.
- $k$ converts the units: 0.01 for mg/L (1 ha × 1 mm = 10,000 L) and $10^5$ for cfu/100 mL.

Runoff coefficients of Table D2.1:

| Soil group | Forest | Mixed open space | Managed turf | Impervious |
|---|---|---|---|---|
| A | 0.02 | 0.08 | 0.15 | 0.95 |
| B | 0.03 | 0.11 | 0.20 | 0.95 |
| C | 0.04 | 0.13 | 0.22 | 0.95 |
| D | 0.05 | 0.15 | 0.25 | 0.95 |

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Event mean concentration | mg/L (cfu/100 mL) | You | Monitoring of runoff, or literature for the land use | ≥ 0 |
| Area | ha | You | Area of the activity | Greater than 0 |
| Mean annual precipitation | mm/yr | You | Climate records of the site | ≥ 0 |
| Fraction of rain events that produce runoff ($P_j$) | – | Default 0.9, or you | The guide uses 0.9 | 0 to 1 |
| Hydrologic soil group | A to D | You | Soil survey of the site | A, B, C or D |
| Land cover of each condition | % | You | Site plan without and with the project | Sum of 100 % (± 0.5) |

## Worked example

The copper example of the guide, in SI units: {{wqb.d2.area_ha}} ha (100 acres) on soil group C, {{wqb.d2.precipitation_mm}} mm/yr (40 inches), EMC of {{wqb.d2.emc}} mg/L and $P_j$ = {{wqb.d2.runoff_fraction}}. Without the project the area is {{wqb.d2.impervious_a}} % impervious, {{wqb.d2.turf_a}} % turf, {{wqb.d2.open_a}} % open space and {{wqb.d2.forest_a}} % forest; with it, {{wqb.d2.impervious_b}} %, {{wqb.d2.turf_b}} %, {{wqb.d2.open_b}} % and {{wqb.d2.forest_b}} %.

```equation
R_{v,\text{without}} &= \frac{0.95 \times {{wqb.d2.impervious_a}} + 0.22 \times {{wqb.d2.turf_a}} + 0.13 \times {{wqb.d2.open_a}} + 0.04 \times {{wqb.d2.forest_a}}}{100} = {{wqb.d2.rv_a}}
R_{v,\text{with}} &= \frac{0.95 \times {{wqb.d2.impervious_b}} + 0.22 \times {{wqb.d2.turf_b}} + 0.13 \times {{wqb.d2.open_b}} + 0.04 \times {{wqb.d2.forest_b}}}{100} = {{wqb.d2.rv_b}}
L_{\text{without}} &= 0.01 \times {{wqb.d2.emc}} \times {{wqb.d2.area_ha}} \times {{wqb.d2.precipitation_mm}} \times {{wqb.d2.runoff_fraction}} \times {{wqb.d2.rv_a}} = {{wqb.d2.l_a}}\ \text{kg/yr}
L_{\text{with}} &= {{wqb.d2.l_b}}\ \text{kg/yr}
\mathrm{WQB} &= {{wqb.d2.l_a}} - {{wqb.d2.l_b}} = \mathbf{ {{wqb.d2.result}} }\ \text{kg/yr}
```

## Assumptions

- The concentration, the rainfall and $P_j$ are the same in both conditions; only the land cover changes.
- The method suits small areas where runoff leaves the site quickly.
- **Errata of the guide.** The text gives two conversion factors that do not agree with its example; the tool calculates in SI units with exact factors. In the copper example the guide rounds $R_v$ without the project to 0.34; the sum of the covers is 0.3435, which gives 1.389 lb/yr instead of 1.35 (0.63 kg/yr).

## References

- Appendix D-2. Simple Method, Water Quality Benefit Accounting guide (WRI and partners, 2025); Table D2.1 (Virginia Department of Environmental Quality, 2024).
- Schueler, T. R. (1987). Controlling Urban Runoff: A Practical Manual for Planning and Designing Urban BMPs. Metropolitan Washington Council of Governments.
