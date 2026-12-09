# WASH – Volume provided

Water access projects (a tap, a well, a treatment unit, rainwater harvesting) give people water that meets drinking standards. WASH – Volume provided estimates **how many cubic metres per year reach the beneficiaries**.

- **Indicator:** Volume provided (m³/yr).
- **Method:** Volume Provided Method, [Appendix A-3 of the VWBA guide](appendix:wash_provided). Choose the estimation method in the tab; **Number of beneficiaries** is the default and the same equation as [GGI3](wiki:ggi3).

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

| Parameter | Method | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|---|
| Number of beneficiaries | Beneficiaries | people | You | People who gain reasonable access to safe water | Integer ≥ 0 |
| Required per-capita availability | Beneficiaries | L/person/day | Default 20, or you | WHO and UNICEF (2000): reasonable access is at least 20 L/person/day within 1 km of the home ([Method parameters](wiki:data-parameters)). For limited access (schools, community centres) about 2–3 L/person/day | ≥ 0 |
| Days of access or operation per year | Beneficiaries, System capacity | days | You | 365 for full access; fewer for limited access | 0 to 366 |
| Supply capacity (optional) | Beneficiaries | m³/yr | You | Maximum delivery or pumping capacity of the new supply | ≥ 0 |
| Metered volume provided | Metered | m³/yr | You | Meter readings | ≥ 0 |
| Delivery or pumping capacity | System capacity | L/s | You | Design capacity, or the average flow expected | ≥ 0 |
| Operating time | System capacity | h/day | You | Hours per day at that flow | 0 to 24 |
| Storage capacity of the system | Rainwater harvesting | m³ | You | Tanks or cisterns of the system | ≥ 0 |
| Times filled to capacity per year | Rainwater harvesting | times/yr | Default 1, or you | Someone who knows the system; once per year is the conservative value of the appendix | Integer ≥ 1 |
| Available supply from rainfall (optional) | Rainwater harvesting | m³/yr | You | Rain that the catchment can collect in a year | ≥ 0 |

## Worked example

A community system serves {{wash_provided.people}} people with {{wash_provided.litres}} L/person/day all year:

```equation
\mathrm{VWB} = \frac{ {{wash_provided.people}} \times {{wash_provided.litres}} \times {{wash_provided.days}} }{1000} = \mathbf{ {{wash_provided.result}} }\ \text{m}^3/\text{yr}
```

## Notes

- The water must meet drinking standards at the point of collection and come from an improved source (WHO/UNICEF).
- Metering is preferred by the appendix; the other methods are estimates for when it is not possible.

## References

- [Appendix A-3. Volume Provided Method](appendix:wash_provided), VWBA guide.
- WHO and UNICEF (2000). Global Water Supply and Sanitation Assessment 2000 Report. Geneva and New York.
