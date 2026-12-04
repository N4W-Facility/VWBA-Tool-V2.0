# GGI3 – Volume provided: supply

New infrastructure can provide water to people who did not have it: a well, a rainwater harvesting system, a pipe network or a treatment plant. GGI3 estimates **how many cubic metres per year are provided to the beneficiaries**.

- **Indicator:** Volume provided (m³/yr).
- **Method:** Volume Provided Method, beneficiaries approach, [Appendix A-3 of the VWBA guide](appendix:ggi3).

## Equation

```equation
\mathrm{VWB} &= \frac{\text{beneficiaries} \times \text{litres per person per day} \times \text{days}}{1000} && [\text{m}^3/\text{yr}]
```

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Number of beneficiaries | people | You | People who gain reasonable access to the water, counted by someone who knows the project | Integer ≥ 1 |
| Required per-capita availability | L/person/day | Default 20, or you | 20 L/person/day is the reasonable access of WHO and UNICEF (2000), the default of Appendix A-3 ([Method parameters](wiki:data-parameters)) | ≥ 0 |
| Project duration | days | You | Days of access per year: 365 for full access, fewer for schools or community centres | ≥ 1 |

## Worked example

A new supply serves {{ggi3.people}} people with {{ggi3.litres}} L/person/day all year ({{ggi3.days}} days):

```equation
\mathrm{VWB} = \frac{ {{ggi3.people}} \times {{ggi3.litres}} \times {{ggi3.days}} }{1000} = \mathbf{ {{ggi3.result}} }\ \text{m}^3/\text{yr}
```

## Notes

- **Metering is preferred.** The appendix uses the beneficiaries approach only when the volume cannot be metered.
- **Local norms can raise the volume.** If a national rule sets reasonable access above 20 L/person/day and the project meets it, that value can be used.
- **Limited access** (schools, community centres): 20 L is likely too high; the Sphere Handbook gives 2–6 L for basic hygiene and 3 L for drinking and handwashing in schools.
- **Cap with the capacity.** If the pumping or delivery capacity is known, use the lower of the two volumes.
- **Same method as WASH.** [WASH – Volume provided](wiki:wash_provided) uses this equation.

## References

- [Appendix A-3. Volume Provided Method](appendix:ggi3), VWBA guide.
- WHO and UNICEF (2000). Global Water Supply and Sanitation Assessment 2000 Report. Geneva and New York.
- Sphere Association (2018). The Sphere Handbook: Humanitarian Charter and Minimum Standards in Humanitarian Response, 4th edition. [Handbook](https://spherestandards.org/handbook/)
