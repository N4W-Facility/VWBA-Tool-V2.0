# WASH – Volume provided

Water access projects (a tap, a well, a treatment unit, rainwater harvesting) give people water that meets drinking standards. WASH – Volume provided estimates **how many cubic metres per year reach the beneficiaries**.

- **Indicator:** Volume provided (m³/yr).
- **Method:** Volume Provided Method, beneficiaries approach, [Appendix A-3 of the VWBA guide](appendix:wash_provided). Same equation as [GGI3](wiki:ggi3), which gives the details and the notes of the appendix.

## Equation

```equation
\mathrm{VWB} &= \frac{\text{beneficiaries} \times \text{litres per person per day} \times \text{days}}{1000} && [\text{m}^3/\text{yr}]
```

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Number of beneficiaries | people | You | People who gain reasonable access to safe water | Integer ≥ 0 |
| Required per-capita availability | L/person/day | Default 20, or you | WHO and UNICEF (2000): reasonable access is at least 20 L/person/day within 1 km of the home ([Method parameters](wiki:data-parameters)) | ≥ 0 |
| Project duration | days | You | Days of access per year (365 for full access) | ≥ 0 |

## Worked example

A community system serves {{wash_provided.people}} people with {{wash_provided.litres}} L/person/day all year:

```equation
\mathrm{VWB} = \frac{ {{wash_provided.people}} \times {{wash_provided.litres}} \times {{wash_provided.days}} }{1000} = \mathbf{ {{wash_provided.result}} }\ \text{m}^3/\text{yr}
```

## Notes

- The water must meet drinking standards at the point of collection and come from an improved source (WHO/UNICEF).
- If the delivery capacity is known, use the lower of capacity and beneficiaries × litres.

## References

- [Appendix A-3. Volume Provided Method](appendix:wash_provided), VWBA guide.
- WHO and UNICEF (2000). Global Water Supply and Sanitation Assessment 2000 Report. Geneva and New York.
