# GGI5 – Increased or maintained inundation

Removing levees or protecting floodplains lets rivers flood their plains, oxbow lakes or wetlands again. That inundation attenuates floods and supports habitat. GGI5 estimates **the change in the volume of water that inundates the area each year**.

- **Indicator:** Inundation volume (m³/yr).
- **Method:** Inundation Method, [Appendix A-11 of the VWBA guide](appendix:ggi5).
- **Data:** every value is yours; none comes from the database.

## Equations

Appendix A-11:

```equation
V   = area × 10,000 × mean depth × number of inundations         [m³/yr]
VWB = V_with − V_without
```

What the tool computes (as the original tool):

```equation
VWB = area × 10,000 × (depth_without − depth_with) × inundations   [m³/yr]
```

> Known issue: the tool subtracts "without − with", the opposite of the appendix. **A project that increases the inundation gives a negative result.** It is listed as a possible error of the original tool, pending a decision. Until then, read the result with the sign changed.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Surface area inundated | ha | You | Area flooded in average conditions (maps, images, hydraulic model) | ≥ 0 |
| Average water depth without project | m | You | Measurements, design or hydraulic model | ≥ 0 |
| Average water depth with project | m | You | The same, after the project | ≥ 0 |
| Average number of inundations | per year | You | Local hydrology or hydraulic model | Integer ≥ 1 |

The tool uses one area for both scenarios. If the area inundated also changes, the appendix computes each volume with its own area.

## Worked example

A levee removal raises the mean depth over {{ggi5.area}} ha from {{ggi5.without}} m to {{ggi5.with}} m, {{ggi5.times}} times a year:

- Appendix: ({{ggi5.with}} − {{ggi5.without}}) × {{ggi5.area}} × 10,000 × {{ggi5.times}} = an increase of 1,800,000 m³/yr.
- Tool: **{{ggi5.result}} m³/yr**, the same value with the opposite sign.

## References

- [Appendix A-11. Inundation Method](appendix:ggi5), VWBA guide.
