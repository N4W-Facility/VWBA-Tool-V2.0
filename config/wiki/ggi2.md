# GGI2 – Volume treated

Constructed wetlands, bioretention basins or wastewater treatment plants take polluted water and return it cleaner. GGI2 estimates **how many cubic metres per year are treated to the target quality**, counting only the share of the target that is met.

- **Indicator:** Volume treated (m³/yr).
- **Method:** Volume Treated Method, [Appendix A-6 of the VWBA guide](appendix:ggi2). Choose in the tab where the annual volume comes from; **Metered or known annual volume** is the default. The methods are the same as in [WASH – Volume treated](wiki:wash_treated).
- **Data:** every value is yours; none comes from the database.

## Before using it

Appendix A-6 asks for four steps:

1. Choose local water quality targets for the pollutants of concern (or those of WHO, US EPA, the European Union…).
2. Confirm that the water entering the system does not meet them.
3. Confirm, with monitoring or a proven design, that the water leaving the system meets them fully or partly.
4. Estimate the annual volume treated: metered, or from the design capacity, the number of beneficiaries or a runoff model.

## Calculation flow

```flow
1. Annual volume :: From the estimation method you choose: metered, design capacity or number of beneficiaries.
2. Fraction improved :: For each water quality challenge, improvement achieved / improvement needed. At most 1.
3. Volume treated :: Annual volume × mean of the fractions of all challenges.
```

## Equations

For every estimation method, the volume counts only the share of the water quality target that is met:

```equation
\mathrm{FI}_i &= \frac{\text{improvement achieved}}{\text{improvement needed}} \le 1 && \text{for each challenge } i
\mathrm{VWB} &= V \cdot \frac{1}{N} \sum_{i=1}^{N} \mathrm{FI}_i && [\text{m}^3/\text{yr}]
```

$V$ is the annual volume treated and $N$ the number of challenges; $(1/N) \sum_i \mathrm{FI}_i$ is the mean of the fractions. The estimation method sets $V$:

### Metered or known annual volume

```equation
V &= \text{metered or known annual volume} && [\text{m}^3/\text{yr}]
```

The appendix prefers this method whenever the volume can be metered.

### Design capacity of the system

```equation
V &= \frac{Q \times \text{hours} \times 3600 \times \text{days}}{1000} && [\text{m}^3/\text{yr}]
```

$Q$ is the treatment or pumping capacity (L/s), run the average hours per day and days per year of operation.

### Number of beneficiaries

```equation
V &= \min\left(\frac{\text{beneficiaries} \times \text{litres per person per day} \times \text{days}}{1000},\ \text{design capacity}\right) && [\text{m}^3/\text{yr}]
```

The design capacity is optional: left empty, the minimum is not applied. The appendix counts the lower volume when both apply.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Annual volume of water treated (V) | m³/yr | You (Metered method) | Meter readings, or a known annual volume | ≥ 0 |
| Design capacity Q, operating time, days per year | L/s, h/day, days | You (Design capacity method) | Design of the system | Q ≥ 0; 0 to 24 h; 0 to 366 days |
| Beneficiaries, per-capita volume, days per year | people, L/person/day, days | You (Beneficiaries method) | People connected; 22 L/person/day by default (Sphere, 2018) | Integer ≥ 0; ≥ 0; 0 to 366 |
| Design capacity (optional) | m³/yr | You (Beneficiaries method) | Annual capacity; caps V | ≥ 0 |
| Fraction improved of each challenge | 0–1 each | You | One value per challenge, separated by ";" (for example 1; 0.5). 1 when the target is fully met | Each from 0 to 1, at least one |

## Worked example

A constructed wetland treats {{ggi2.volume}} m³/yr of agricultural runoff with two challenges. It fully meets the nitrate target ({{ggi2.f1}}) and achieves half of the improvement needed for phosphorus ({{ggi2.f2}}):

```equation
\text{Mean fraction} &= \frac{ {{ggi2.f1}} + {{ggi2.f2}} }{2} = {{ggi2.mean}}
\mathrm{VWB} &= {{ggi2.volume}} \times {{ggi2.mean}} = \mathbf{ {{ggi2.result}} }\ \text{m}^3/\text{yr}
```

## Notes

- **Choose the lower volume.** When both the design capacity and the beneficiaries apply, the appendix recommends the lower of the two, to avoid overclaiming.
- **Same method as WASH.** [WASH – Volume treated](wiki:wash_treated) uses this equation for sanitation.

## References

- [Appendix A-6. Volume Treated Method](appendix:ggi2), VWBA guide.
