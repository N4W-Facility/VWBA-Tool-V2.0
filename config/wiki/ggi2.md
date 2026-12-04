# GGI2 – Volume treated

Constructed wetlands, bioretention basins or wastewater treatment plants take polluted water and return it cleaner. GGI2 estimates **how many cubic metres per year are treated to the target quality**, counting only the share of the target that is met.

- **Indicator:** Volume treated (m³/yr).
- **Method:** Volume Treated Method, [Appendix A-6 of the VWBA guide](appendix:ggi2).
- **Data:** every value is yours; none comes from the database.

## Before using it

Appendix A-6 asks for four steps:

1. Choose local water quality targets for the pollutants of concern (or those of WHO, US EPA, the European Union…).
2. Confirm that the water entering the system does not meet them.
3. Confirm, with monitoring or a proven design, that the water leaving the system meets them fully or partly.
4. Estimate the annual volume treated: metered, or from the design capacity, the number of beneficiaries or a runoff model.

## Equations

```equation
\mathrm{FI}_i &= \frac{\text{improvement achieved}}{\text{improvement needed}} \le 1 && \text{for each challenge } i
\mathrm{VWB} &= V \cdot \frac{1}{N} \sum_{i=1}^{N} \mathrm{FI}_i && [\text{m}^3/\text{yr}]
```

$V$ is the annual volume treated and $N$ the number of challenges. $(1/N) \sum_i \mathrm{FI}_i$ is the mean of the fractions.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Annual volume of water treated (V) | m³/yr | You | Meter; or design capacity × time at capacity; or beneficiaries × litres per person × days | ≥ 0 |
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
