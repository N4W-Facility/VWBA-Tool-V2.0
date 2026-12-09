# GGI7 – Increased recharge

Infiltration trenches, wells, check dams or ponds capture runoff and let it infiltrate to the aquifer. GGI7 estimates **how many cubic metres per year the structure recharges**.

- **Indicator:** Recharge volume (m³/yr).
- **Method:** Recharge Method, [Appendix A-4 of the VWBA guide](appendix:ggi7). Choose the estimation method in the tab: **Infiltration infrastructure** (the default), **Wetland ponding and infiltration** or **Groundwater storage**.

## Calculation flow

```flow
1. Available supply :: Annual rainfall × catchment area that drains to the structure × runoff coefficient.
2. Storage potential :: Design storage capacity × number of times it fills in a year.
3. Volume captured :: The lower of supply and potential.
4. Recharge :: Volume captured − evaporation − withdrawal.
```

## Equations

### Infiltration infrastructure (supply and storage)

```equation
\text{Supply} &= \frac{P}{1000} \times A \times 10,000 \times C && [\text{m}^3/\text{yr}]
\text{Potential} &= \text{capacity} \times \text{times filled} && [\text{m}^3/\text{yr}]
\text{Captured} &= \min(\text{Supply},\ \text{Potential}) && [\text{m}^3/\text{yr}]
\text{Evaporation} &= \frac{E}{1000} \times S \times 10,000 && [\text{m}^3/\text{yr}]
\text{Recharge} &= \text{Captured} - \text{Evaporation} - \text{Withdrawal} - \text{Recharge}_{\text{without}} && [\text{m}^3/\text{yr}]
```

$S$ is the water surface of the intervention. Without catchment area (projects that do not drain a catchment), the volume captured is the storage potential, as the appendix allows. The recharge without project is 0 for a new structure; write it only if the project improves an existing one (for example, by desilting a pond).

> Evaporation is a depth (mm): it becomes a volume only when it is multiplied by the water surface of the intervention. The catchment area is the area that drains to the intervention, not the whole basin, so you enter it. Projects saved before the water surface field existed must be calculated again after entering it.

### Wetland ponding and infiltration

```equation
\mathrm{VWB} &= (A_{\text{with}} \times D_{\text{with}} - A_{\text{without}} \times D_{\text{without}}) \times 10,000 \times \frac{I}{1000} && [\text{m}^3/\text{yr}]
```

$A$ is the ponded surface area (ha), $D$ the days of ponding per year and $I$ the infiltration rate of the soil under the ponded area (mm/day).

### Groundwater storage (plugging gullies, weirs)

```equation
\mathrm{VWB} &= A_{\text{aquifer}} \times 10,000 \times (h_{\text{with}} - h_{\text{without}}) \times S_y && [\text{m}^3]
```

$A_{\text{aquifer}}$ is the area where the groundwater level rises (ha), $h$ the average saturated groundwater depth (m) and $S_y$ the specific yield. Only for unconfined aquifers where the level has changed over time.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Annual average rainfall (P) | mm/yr | Database, or you | Mean of the yearly totals of P.csv ([Climate](wiki:data-climate)) | ≥ 0 |
| Catchment area (A), optional | ha | You | Area that drains to the intervention, not the whole basin | ≥ 0 |
| Runoff coefficient (C) | – | You (needed with A) | Share of the rain that runs off in that catchment | 0 to 1 |
| Design storage capacity | m³ | You | Design of the structure | ≥ 0 |
| Number of times filled to capacity | per year | You | Design, local experience or rainfall; 1 if unknown but it does fill | Integer ≥ 1 |
| Annual evaporation (E) | mm/yr | You | Evaporation from open water (pan or local data); negligible in pits and wells | ≥ 0 |
| Water surface of the intervention (S) | ha | You | Average area of open water of the structure; 0 for wells or trenches | ≥ 0 |
| Annual withdrawal | m³/yr | You | Water taken from the structure for other uses | ≥ 0 |
| Recharge without project, optional | m³/yr | You | Recharge of the existing structure before the project | ≥ 0 |

### Parameters of the other methods

| Parameter | Method | Unit | Where it comes from | Limits |
|---|---|---|---|---|
| Ponded surface area without and with project ($A$) | Wetland | ha | Average ponded area of the wetland (drained or degraded in the baseline) | ≥ 0 |
| Days of ponding per year without and with project ($D$) | Wetland | days | Average days with ponded water | 0 to 366 |
| Infiltration rate ($I$) | Wetland | mm/day | Soil texture under the ponded area | ≥ 0 |
| Surface area of the aquifer that benefits | Groundwater storage | ha | Area where the groundwater level rises | ≥ 0 |
| Average saturated groundwater depth without and with project ($h$) | Groundwater storage | m | Wells or piezometers that show the change over time | ≥ 0 |
| Specific yield ($S_y$) | Groundwater storage | 0–1 | Aquifer material (for example 0.1–0.3 for sands and gravels) | 0 to 1 |

The groundwater storage method is for plugging gullies or channels and installing weirs that keep groundwater from draining, only in unconfined aquifers where the level has changed over time.

## Worked example

A pond of {{ggi7.capacity}} m³ fills {{ggi7.times}} times a year. It drains {{ggi7.area}} ha with C = {{ggi7.c}} under {{ggi7.rain}} mm of rain; its {{ggi7.pond_ha}} ha of water surface lose {{ggi7.evaporation}} mm of evaporation, and {{ggi7.withdrawal}} m³ are taken for livestock.

```equation
\text{Supply} &= \frac{ {{ggi7.rain}} }{1000} \times {{ggi7.area}} \times 10,000 \times {{ggi7.c}} = {{ggi7.supply}}\ \text{m}^3
\text{Potential} &= {{ggi7.capacity}} \times {{ggi7.times}} = {{ggi7.potential}}\ \text{m}^3
\text{Captured} &= \min({{ggi7.supply}},\ {{ggi7.potential}}) = {{ggi7.captured}}\ \text{m}^3
\text{Evaporation} &= \frac{ {{ggi7.evaporation}} }{1000} \times {{ggi7.pond_ha}} \times 10,000 = {{ggi7.evaporation_m3}}\ \text{m}^3
\text{Recharge} &= {{ggi7.captured}} - {{ggi7.evaporation_m3}} - {{ggi7.withdrawal}} = \mathbf{ {{ggi7.result}} }\ \text{m}^3/\text{yr}
```

## Notes

- **Baseline zero.** For a new structure the recharge without project is 0, so the benefit is the recharge with project (Appendix A-4).

## References

- [Appendix A-4. Recharge Method](appendix:ggi7), VWBA guide.
