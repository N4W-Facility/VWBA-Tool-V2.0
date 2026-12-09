# WCN3 – Non-revenue water

Non-revenue water (NRW) is water that a utility produces but loses before it reaches the customer, mostly through leaks. Repairing leaks reduces what has to be withdrawn. WCN3 estimates **how many cubic metres per year of losses are avoided**.

- **Indicator:** Reduced withdrawal (m³/yr).
- **Method:** Withdrawal Method applied to NRW, [Appendix A-2 of the VWBA guide](appendix:wcn3). Same equation as [WCN2](wiki:wcn2).
- **Data:** every value is yours; none comes from the database.

## Calculation flow

```flow
1. Losses without the project :: Non-revenue water before the repairs (L/s), from the water balance of the utility.
2. Losses with the project :: Non-revenue water expected after the repairs (L/s).
3. Avoided losses :: (Without − with) / 1000 × days per year × 86,400 s.
```

## Equations

```equation
\mathrm{VWB} &= \frac{\mathrm{NRW}_{\text{without}} - \mathrm{NRW}_{\text{with}}}{1000} \times \text{days} \times 86,400 && [\text{m}^3/\text{yr}]
```

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Withdrawal without project | L/s | You | Mean losses (NRW) before the repairs, from the utility's water balance | ≥ 0 |
| Withdrawal with project | L/s | You | Mean losses after the repairs | ≥ 0 |
| Project duration | days | You | Days per year the reduction applies | ≥ 1 |

The fields keep the names of the withdrawal method, but here they are the **losses**, not the total production of the utility.

## Worked example

Leak repair lowers the losses from {{wcn3.without}} L/s to {{wcn3.with}} L/s for {{wcn3.days}} days:

```equation
\mathrm{VWB} = \frac{ {{wcn3.without}} - {{wcn3.with}} }{1000} \times {{wcn3.days}} \times 86,400 = \mathbf{ {{wcn3.result}} }\ \text{m}^3/\text{yr}
```

## Notes

- For leaks of irrigation canals, the benefit is the reduction of the withdrawal at the point of diversion.
- The tool does not check that the losses with project are lower: if they are higher, the result is negative.

## References

- [Appendix A-2. Withdrawal and Consumption Methods](appendix:wcn3), VWBA guide.
