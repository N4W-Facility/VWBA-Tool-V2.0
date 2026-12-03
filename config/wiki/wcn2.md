# WCN2 – Water use efficiency

Operational efficiency, low-flow fixtures, water reuse or changes in industrial processes reduce the water withdrawn from the source. WCN2 estimates **how many cubic metres per year are no longer withdrawn**.

- **Indicator:** Reduced withdrawal (m³/yr).
- **Method:** Withdrawal Method, [Appendix A-2 of the VWBA guide](appendix:wcn2).
- **Data:** every value is yours; none comes from the database.

## Calculation flow

```flow
1. Withdrawal without project :: Mean flow withdrawn today, the baseline (L/s).
2. Withdrawal with project :: Mean flow withdrawn after the measures (L/s).
3. Volume :: Difference × duration, converted to cubic metres.
```

## Equation

```equation
VWB = (Q_without − Q_with) / 1000 × days × 86,400        [m³/yr]
```

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Withdrawal without project | L/s | You | Meters, water bills or the water provider | ≥ 0 |
| Withdrawal with project | L/s | You | The same sources after the measures, or a design estimate | ≥ 0 |
| Project duration | days | You | Days per year the reduction applies (365 for a permanent change) | ≥ 1 |

## Worked example

A plant reduces its withdrawal from {{wcn2.without}} L/s to {{wcn2.with}} L/s all year ({{wcn2.days}} days):

VWB = ({{wcn2.without}} − {{wcn2.with}}) / 1000 × {{wcn2.days}} × 86,400 = **{{wcn2.result}} m³/yr**

## Notes

- **Use average conditions**, not those of a wet or a dry year (Appendix A-2).
- **Reuse counts only off-site.** Treated wastewater reused inside the same site does not count; it counts when it is supplied to others in the catchment and replaces their freshwater withdrawals.
- The tool does not check that the withdrawal with project is lower: if it is higher, the result is negative.

## References

- [Appendix A-2. Withdrawal and Consumption Methods](appendix:wcn2), VWBA guide.
