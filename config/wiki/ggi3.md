# GGI3 – Volume provided: supply

New infrastructure can provide water to people who did not have it: a well, a rainwater harvesting system, a pipe network or a treatment plant. GGI3 estimates **how many cubic metres per year are provided to the beneficiaries**.

- **Indicator:** Volume provided (m³/yr).
- **Method:** Volume Provided Method, [Appendix A-3 of the VWBA guide](appendix:ggi3). Choose the estimation method in the tab; **Number of beneficiaries** is the default. The four methods and their parameters are the same as in [WASH – Volume provided](wiki:wash_provided).

## Calculation flow

```flow
1. Annual volume :: From the estimation method you choose: beneficiaries, metered volume, system capacity or rainwater harvesting.
2. Optional limits :: If you enter a limit (capacity or available supply), the lower volume is counted.
3. Volume provided :: The resulting annual volume (m³/yr).
```

## Equations

The appendix prefers a metered volume. When metering is not possible, it gives three estimates. Optional limits left empty are not applied; with them, the appendix counts the lower volume, so that the benefit is not overstated.

### Number of beneficiaries

```equation
\mathrm{VWB} &= \min\left(\frac{\text{beneficiaries} \times \text{litres per person per day} \times \text{days}}{1000},\ \text{supply capacity}\right) && [\text{m}^3/\text{yr}]
```

20 litres per person per day is the reasonable access of WHO and UNICEF (2000), the default of Appendix A-3.

### Metered volume

```equation
\mathrm{VWB} &= \text{metered annual volume} && [\text{m}^3/\text{yr}]
```

### System capacity (pipes and pumps)

```equation
\mathrm{VWB} &= \frac{Q \times \text{hours} \times 3600 \times \text{days}}{1000} && [\text{m}^3/\text{yr}]
```

$Q$ is the delivery or pumping capacity of the system (or the average flow, if it will run below capacity), in L/s.

### Rainwater harvesting

```equation
\mathrm{VWB} &= \min(\text{storage} \times \text{times filled},\ \text{available supply}) && [\text{m}^3/\text{yr}]
```

The available supply is the rain that falls on the catchment surface of the system (roof area × rainfall × runoff coefficient).

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Number of beneficiaries | people | You | People who gain reasonable access to the water, counted by someone who knows the project | Integer ≥ 1 |
| Required per-capita availability | L/person/day | Default 20, or you | 20 L/person/day is the reasonable access of WHO and UNICEF (2000), the default of Appendix A-3 ([Method parameters](wiki:data-parameters)) | ≥ 0 |
| Days of access or operation per year | days | You | 365 for full access, fewer for schools or community centres | 1 to 366 |
| Supply capacity (optional) | m³/yr | You | Maximum delivery or pumping capacity; the lower volume is counted | ≥ 0 |

The parameters of the other methods are those of [WASH – Volume provided](wiki:wash_provided).

## Worked example

A new supply serves {{ggi3.people}} people with {{ggi3.litres}} L/person/day all year ({{ggi3.days}} days):

```equation
\mathrm{VWB} = \frac{ {{ggi3.people}} \times {{ggi3.litres}} \times {{ggi3.days}} }{1000} = \mathbf{ {{ggi3.result}} }\ \text{m}^3/\text{yr}
```

## Notes

- **Metering is preferred.** The appendix uses the beneficiaries approach only when the volume cannot be metered.
- **Local norms can raise the volume.** If a national rule sets reasonable access above 20 L/person/day and the project meets it, that value can be used.
- **Limited access** (schools, community centres): 20 L is likely too high; the Sphere Handbook gives 2–6 L for basic hygiene and 3 L for drinking and handwashing in schools.
- **Cap with the capacity.** If the pumping or delivery capacity is known, write it in **Supply capacity**: the tool counts the lower of the two volumes.
- **Same method as WASH.** [WASH – Volume provided](wiki:wash_provided) uses this equation.

## References

- [Appendix A-3. Volume Provided Method](appendix:ggi3), VWBA guide.
- WHO and UNICEF (2000). Global Water Supply and Sanitation Assessment 2000 Report. Geneva and New York.
- Sphere Association (2018). The Sphere Handbook: Humanitarian Charter and Minimum Standards in Humanitarian Response, 4th edition. [Handbook](https://spherestandards.org/handbook/)
