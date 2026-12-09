# WCN1 – Legal transactions

Water rights can be leased or bought so that the water stays in the river instead of being diverted. WCN1 estimates **how many cubic metres per year are no longer withdrawn** and stay in-stream.

- **Indicator:** Reduced withdrawal (m³/yr).
- **Method:** Withdrawal Method, [Appendix A-2 of the VWBA guide](appendix:wcn1).
- **Data:** both values are yours; none comes from the database.

## Calculation flow

```flow
1. Flow reallocated :: The diversion flow that the transaction keeps in the river (L/s).
2. Duration :: The days of the year when that flow stays in-stream.
3. Volume :: Flow × duration, converted to cubic metres.
```

## Equations

```equation
\mathrm{VWB} &= \frac{Q}{1000} \times \text{days} \times 86,400 && [\text{m}^3/\text{yr}]
```

$Q$ is in L/s: dividing by 1000 gives m³/s, and 86,400 is the number of seconds in a day.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Diversion flow reallocated to in-stream flow | L/s | You | Water right leased or bought (for example, from the contract) | ≥ 0 |
| Duration | days | You | Days per year the flow is kept in the river | ≥ 1 |

## Worked example

A lease keeps {{wcn1.flow}} L/s in the river during the {{wcn1.days}} driest days of the year:

```equation
\mathrm{VWB} = \frac{ {{wcn1.flow}} }{1000} \times {{wcn1.days}} \times 86,400 = \mathbf{ {{wcn1.result}} }\ \text{m}^3/\text{yr}
```

## Recommendations of the appendix

- **Be conservative with the flow.** The diverted flow changes over the year: use the flow of the dry period.
- **Count only the useful period.** If the goal is a fish population or a dewatered reach, limit the duration to the period of ecological significance (for example, spawning).
- **The benefit is in the primary reach**, the one that was dewatered. Benefits further downstream are real but are not counted here.
- If the right that can be protected is limited to the historic consumptive use, the Consumption method ([WCN4](wiki:wcn4)) may fit better.

## References

- [Appendix A-2. Withdrawal and Consumption Methods](appendix:wcn1), VWBA guide.
