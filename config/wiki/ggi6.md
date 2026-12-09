# GGI6 – Volume improved

Green infrastructure such as buffers, grassed waterways or blind inlets can control nonpoint source pollution before it reaches a water body. GGI6 estimates **how many cubic metres per year reach the water body with better quality**.

- **Indicator:** Volume improved (m³/yr).
- **Method:** Nonpoint Source Pollutant Reduction Method, [Appendix A-13 of the VWBA guide](appendix:ggi6).
- **Same method as [AP3](wiki:ap3)**, which explains the steps, parameters, limits and decisions in detail.

## Calculation flow

```flow
1. Post-project runoff :: The runoff that leaves the area of the infrastructure after the project (m³/yr).
2. Fraction improved :: Improvement achieved / improvement needed, in the same units. At most 1.
3. Fraction of challenges addressed :: Challenges the infrastructure addresses / challenges caused by the land use (at most 4).
4. Volume improved :: Runoff × fraction improved × fraction of challenges.
```

## Equations

```equation
\mathrm{FI} &= \frac{\mathrm{IIA}}{\mathrm{TIN}} \le 1
\mathrm{FCA} &= \frac{\mathrm{NA}}{\mathrm{NL}}, \qquad 1 \le \mathrm{NL} \le 4
\mathrm{VWB} &= Q \cdot \mathrm{FI} \cdot \mathrm{FCA} && [\text{m}^3/\text{yr}]
```

## Parameters

| Parameter | Unit | Who sets it | Limits |
|---|---|---|---|
| Post-project runoff (Q) | m³/yr | You: runoff (or recharge, for groundwater) of the land drained by the infrastructure after the project | ≥ 0 |
| Incremental improvement by activity (IIA) | any unit | You | ≥ 0 and ≤ TIN |
| Total improvement needed (TIN) | same unit as IIA | You | > 0 |
| WQ challenges addressed (NA) | – | You | Integer, 0 to NL |
| WQ challenges caused by land use (NL) | – | You | Integer, 1 to 4 |

## Worked example

With the figures of the AP3 example:

```equation
\mathrm{VWB} = {{ap3.runoff}} \times \frac{ {{ap3.iia}} }{ {{ap3.tin}} } \times \frac{ {{ap3.na}} }{ {{ap3.nl}} } = \mathbf{ {{ap3.result}} }\ \text{m}^3/\text{yr}
```

## References

- [Appendix A-13. Nonpoint Source Pollutant Reduction Method](appendix:ggi6), VWBA guide.
