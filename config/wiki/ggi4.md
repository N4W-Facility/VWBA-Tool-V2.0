# GGI4 – Volume provided: habitat

Removing a barrier, reconnecting a side channel or changing the operation of a dam can return to a river the minimum flow that a threatened or endemic species needs. GGI4 estimates **how many cubic metres per year of that minimum flow the project adds** during the period that matters for the species.

- **Indicator:** Volume provided (m³/yr).
- **Method:** Habitat Volume Method, [Appendix A-12 of the VWBA guide](appendix:ggi4).
- **Data:** every value is yours; none comes from the database.

## Calculation flow

```flow
1. Target species and period :: The species of the habitat and its period of ecological significance (spawning, rearing, migration…).
2. Minimum flow :: The flow that gives the depth or velocity the species needs, without and with project.
3. Volume :: Difference of flow × days of the period.
```

## Equation

```equation
\mathrm{VWB} &= \frac{Q_{\text{with}} - Q_{\text{without}}}{1000} \times \text{days} \times 86,400 && [\text{m}^3/\text{yr}]
```

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Minimum flow of ecological significance without project | L/s | You | Flow available for the habitat today | ≥ 0 |
| Minimum flow of ecological significance with project | L/s | You | Flow after the project, limited to the minimum the species needs | ≥ 0 |
| Project duration | days | You | Days of the period of ecological significance in which the flow is provided | ≥ 1 |

## Worked example

A side channel reconnection raises the flow for spawning trout from {{ggi4.without}} L/s to {{ggi4.with}} L/s during {{ggi4.days}} days:

```equation
\mathrm{VWB} = \frac{ {{ggi4.with}} - {{ggi4.without}} }{1000} \times {{ggi4.days}} \times 86,400 = \mathbf{ {{ggi4.result}} }\ \text{m}^3/\text{yr}
```

## Notes of the appendix

- **Do not claim the whole river.** Only the minimum flow that sustains the habitat counts, not the full flow of the water body.
- **The habitat must be insufficient without project** and sufficient with it, according to local guidelines or experts.
- **If other barriers remain** upstream or downstream, claim only the share of the habitat that the project fixes.
- Document the period and the minimum flow with a credible source (fisheries experts, studies).

## References

- [Appendix A-12. Habitat Volume Method](appendix:ggi4), VWBA guide.
