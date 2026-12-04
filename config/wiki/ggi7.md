# GGI7 – Increased recharge

Infiltration trenches, wells, check dams or ponds capture runoff and let it infiltrate to the aquifer. GGI7 estimates **how many cubic metres per year the structure recharges**.

- **Indicator:** Recharge volume (m³/yr).
- **Method:** Recharge Method, infiltration infrastructure, [Appendix A-4 of the VWBA guide](appendix:ggi7).

## Calculation flow

```flow
1. Available supply :: Annual rainfall × catchment area that drains to the structure × runoff coefficient.
2. Storage potential :: Design storage capacity × number of times it fills in a year.
3. Volume captured :: The lower of supply and potential.
4. Recharge :: Volume captured − evaporation − withdrawal.
```

## Equations

```equation
\text{Supply} &= \frac{P}{1000} \times A \times 10,000 \times C && [\text{m}^3/\text{yr}]
\text{Potential} &= \text{capacity} \times \text{times filled} && [\text{m}^3/\text{yr}]
\text{Captured} &= \min(\text{Supply},\ \text{Potential}) && [\text{m}^3/\text{yr}]
\text{Recharge} &= \text{Captured} - \text{Evaporation} - \text{Withdrawal} && [\text{m}^3/\text{yr}]
```

What the tool subtracts as evaporation (as the original tool):

```equation
\text{Recharge} = \text{Captured} - \frac{E}{1000} - \text{Withdrawal}
```

> Known issue: E is a depth (mm). The tool converts it to metres and subtracts it from a volume **without multiplying by the surface of the structure**, so the evaporation loss is almost zero. It is listed as a possible error of the original tool, pending a decision. Until then, subtract the evaporation yourself in the withdrawal field (E / 1000 × water surface in m²), and enter 0 as evaporation.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Annual average rainfall (P) | mm/yr | Database, or you | Mean of the yearly totals of P.csv ([Climate](wiki:data-climate)) | ≥ 0 |
| Catchment area (A) | ha | Database, or you | The database gives the area of the whole basin; replace it with the area that drains to the structure | ≥ 0 |
| Runoff coefficient (C) | – | You | Share of the rain that runs off in that catchment | 0 to 1 |
| Evaporation (E) | mm/yr | You | Evaporation from the water surface of the structure | ≥ 0 |
| Withdrawal | m³/yr | You | Water taken from the structure for other uses | ≥ 0 |
| Design storage capacity | m³ | You | Design of the structure | ≥ 0 |
| Number of times filled to capacity | per year | You | Design, local experience or rainfall; 1 if unknown but it does fill | Integer ≥ 1 |

## Worked example

A pond of {{ggi7.capacity}} m³ fills {{ggi7.times}} times a year. It drains {{ggi7.area}} ha with C = {{ggi7.c}} under {{ggi7.rain}} mm of rain; it loses {{ggi7.evaporation}} mm of evaporation and {{ggi7.withdrawal}} m³ are taken for livestock.

```equation
\text{Supply} &= \frac{ {{ggi7.rain}} }{1000} \times {{ggi7.area}} \times 10,000 \times {{ggi7.c}} = {{ggi7.supply}}\ \text{m}^3
\text{Potential} &= {{ggi7.capacity}} \times {{ggi7.times}} = {{ggi7.potential}}\ \text{m}^3
\text{Captured} &= \min({{ggi7.supply}},\ {{ggi7.potential}}) = {{ggi7.captured}}\ \text{m}^3
\text{Tool:}\quad \text{Recharge} &= {{ggi7.captured}} - \frac{ {{ggi7.evaporation}} }{1000} - {{ggi7.withdrawal}} = \mathbf{ {{ggi7.result}} }\ \text{m}^3/\text{yr}
```

If the pond had a water surface of {{ggi7.pond_ha}} ha, the real evaporation loss would be ${{ggi7.evaporation}} / 1000 \times 10,000 = {{ggi7.evaporation_m3}}$ m³, which the tool does not subtract.

## Notes

- **Baseline zero.** For a new structure the recharge without project is 0, so the benefit is the recharge with project (Appendix A-4).
- For wetlands, Appendix A-4 also offers a method based on ponded area, infiltration rate and days of ponding; the tool does not implement it.

## References

- [Appendix A-4. Recharge Method](appendix:ggi7), VWBA guide.
