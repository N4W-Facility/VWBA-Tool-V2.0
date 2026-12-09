# GGI5 – Increased or maintained inundation

Removing levees or protecting floodplains lets rivers flood their plains, oxbow lakes or wetlands again. That inundation attenuates floods and supports habitat. GGI5 estimates **the change in the volume of water that inundates the area each year**.

- **Indicator:** Inundation volume (m³/yr).
- **Method:** Inundation Method, [Appendix A-11 of the VWBA guide](appendix:ggi5).
- **Data:** every value is yours; none comes from the database.

## Calculation flow

```flow
1. Inundation without the project :: Area × mean depth × inundations per year of the baseline.
2. Inundation with the project :: The same, with the area, depth and frequency expected with the project.
3. Inundation benefit :: With − without: more water on the floodplain gives a positive benefit.
```

## Equations

Appendix A-11 computes the annual inundation volume of each condition, each with its own data, and subtracts them:

```equation
V &= \text{area} \times 10,000 \times \text{mean depth} \times \text{inundations per year} && [\text{m}^3/\text{yr}]
\mathrm{VWB} &= V_{\text{with}} - V_{\text{without}} && [\text{m}^3/\text{yr}]
```

**The benefit is more water on the floodplain.** Reconnection: the disconnected floodplain (baseline) floods little or never, and the project makes it flood again. Protection: the baseline is what would happen without protection (the floodplain is disconnected and the inundation lost), and the project keeps it. Both give a positive result; a negative result means that the project reduces the inundation.

> The order matters: with project minus without project, so that more inundation gives a positive benefit. Each condition has its own area and number of inundations because, when a floodplain is reconnected, what usually changes is the area that floods and how often, more than the depth. Projects saved with the earlier form (one area and one number of inundations) keep those values in both conditions.

## Parameters

| Parameter | Condition | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|---|
| Surface area inundated | Without and with project | ha | You | Area flooded in average conditions (maps, images, hydraulic model) | ≥ 0 |
| Average water depth | Without and with project | m | You | Measurements, design or hydraulic model | ≥ 0 |
| Average number of inundations per year | Without project | times/yr | You | Local hydrology or hydraulic model; 0 for a floodplain that no longer floods | Integer ≥ 0 |
| Average number of inundations per year | With project | times/yr | You | Project design, local hydrology or hydraulic model | Integer ≥ 1 |

## Worked example

A levee removal reconnects a floodplain. Before, {{ggi5.area_without}} ha flooded {{ggi5.times_without}} time a year with {{ggi5.without}} m of mean depth; after, {{ggi5.area}} ha flood {{ggi5.times}} times a year with {{ggi5.with}} m:

```equation
V_{\text{without}} &= {{ggi5.area_without}} \times 10,000 \times {{ggi5.without}} \times {{ggi5.times_without}} = {{ggi5.v_without}}\ \text{m}^3/\text{yr}
V_{\text{with}} &= {{ggi5.area}} \times 10,000 \times {{ggi5.with}} \times {{ggi5.times}} = {{ggi5.v_with}}\ \text{m}^3/\text{yr}
\mathrm{VWB} &= {{ggi5.v_with}} - {{ggi5.v_without}} = \mathbf{ {{ggi5.result}} }\ \text{m}^3/\text{yr}
```

## References

- [Appendix A-11. Inundation Method](appendix:ggi5), VWBA guide.
