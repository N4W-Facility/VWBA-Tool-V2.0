# WASH – Volume treated

Sanitation projects connect households to a septic system, a sewer or a fecal sludge treatment plant, so that their wastewater is treated before it reaches the environment. WASH – Volume treated estimates **how many cubic metres per year of wastewater are treated to the target quality**.

- **Indicator:** Volume treated (m³/yr).
- **Method:** Volume Treated Method, [Appendix A-6 of the VWBA guide](appendix:wash_treated). Same equation as [GGI2](wiki:ggi2).

## Equation

```equation
\mathrm{VWB} &= V \cdot \frac{1}{N} \sum_{i=1}^{N} \mathrm{FI}_i && [\text{m}^3/\text{yr}]
```

$V$ is the annual volume of wastewater treated and $\mathrm{FI}_i$ the fraction of the target met for each challenge i.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Annual volume of water treated (V) | m³/yr | You | Meter; or design capacity; or beneficiaries × litres per person per day × days | ≥ 0 |
| Fraction improved of each challenge | 0–1 each | You | One value per challenge, separated by ";". 1 when the treatment meets the target | Each from 0 to 1 |

### Litres per person for the beneficiaries approach

Appendix A-6 suggests minimum volumes of the Sphere Handbook (2018), in litres per person per day:

| Use | Volume |
|---|---|
| Basic hygiene | 2–6 |
| Handwashing (public) | 1–2 |
| Conventional flushing toilet | 20–40 |
| Pour-flush toilet | 3–5 |
| Toilet cleaning | 2–8 per toilet |

For example, a household with a conventional flushing toilet connected to a septic system can use 22 L/person/day (minimum hygiene + toilet).

## Worked example

{{wash_treated.people}} people are connected to a septic system, with {{wash_treated.litres}} L/person/day: $V = {{wash_treated.people}} \times {{wash_treated.litres}} \times 365 / 1000 = {{wash_treated.volume}}$ m³/yr. The system meets the target for fecal coliforms ({{wash_treated.f1}}) and achieves {{wash_treated.f2}} of the improvement needed for nutrients:

```equation
\mathrm{VWB} = {{wash_treated.volume}} \times \frac{ {{wash_treated.f1}} + {{wash_treated.f2}} }{2} = \mathbf{ {{wash_treated.result}} }\ \text{m}^3/\text{yr}
```

## Notes

- **Direct beneficiaries** are the people who discharge their wastewater to the system, not the people downstream.
- Sanitation must be on the premises and not shared with other households (WHO/UNICEF JMP basic service).
- When both capacity and beneficiaries apply, use the lower volume.

## References

- [Appendix A-6. Volume Treated Method](appendix:wash_treated), VWBA guide.
- Sphere Association (2018). The Sphere Handbook: Humanitarian Charter and Minimum Standards in Humanitarian Response, 4th edition. [Handbook](https://spherestandards.org/handbook/)
- WHO and UNICEF (2023). Progress on household drinking water, sanitation and hygiene 2000–2022: special focus on gender. [Report](https://www.unwater.org/publications/who/unicef-joint-monitoring-program-update-report-2023)
