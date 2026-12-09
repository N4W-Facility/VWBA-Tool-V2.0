# GGI4 – Volume provided: habitat

Removing a barrier, reconnecting a side channel or changing the operation of a dam can return to a river the minimum flow that a threatened or endemic species needs. GGI4 estimates **how many cubic metres per year of that minimum flow the project adds** during the period that matters for the species.

- **Indicator:** Volume provided (m³/yr).
- **Method:** Habitat Volume Method, [Appendix A-12 of the VWBA guide](appendix:ggi4). Choose the estimation method in the tab: **Change of minimum flow** (same duration in both conditions, the default) or **Minimum flow and duration for each condition**.
- **Data:** every value is yours; none comes from the database.

## Calculation flow

```flow
1. Target species and period :: The species of the habitat and its period of ecological significance (spawning, rearing, migration…).
2. Minimum flow :: The flow that gives the depth or velocity the species needs, without and with project.
3. Volume :: Difference of flow × days of the period.
```

## Equations

The appendix computes the volume provided in each condition (minimum flow × flow duration) and subtracts the baseline.

### Change of minimum flow (same duration)

```equation
\mathrm{VWB} &= \frac{Q_{\text{with}} - Q_{\text{without}}}{1000} \times \text{days} \times 86,400 && [\text{m}^3/\text{yr}]
```

$Q$ is the minimum flow (L/s) during the period of ecological significance, which lasts the same days in both conditions.

### Minimum flow and duration for each condition

```equation
\mathrm{VWB} &= \frac{Q_{\text{with}} \times D_{\text{with}} - Q_{\text{without}} \times D_{\text{without}}}{1000} \times 86,400 && [\text{m}^3/\text{yr}]
```

For projects that extend the days with the minimum flow (in the case study of the appendix, 153 days with project and 0 before).

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Minimum flow of ecological significance without project | L/s | You | Flow available for the habitat today | ≥ 0 |
| Minimum flow of ecological significance with project | L/s | You | Flow after the project, limited to the minimum the species needs | ≥ 0 |
| Duration of the period of ecological significance | days | You (Change of minimum flow) | Days of the period in which the flow is provided | ≥ 1 |
| Days per year with the minimum flow, without and with project ($D$) | days | You (Flow and duration per condition) | Days of the period in which each condition provides the minimum flow | 0 to 366 |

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
