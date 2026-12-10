# D-1 – Pollutant reduction efficiency

The simplest method of the guide: a **unit area load** (UAL), the load that one hectare of the drainage area gives per year, and the share of it that the activity removes. It applies to sediment, nutrients, bacteria and metals, and to every activity of Table C-2.

- **Indicators:** reduced pollutant load; avoided pollutant load (only with the UAL of each condition).
- **Method:** Pollutant Reduction Efficiency, Appendix D-1 of the WQBA guide. Choose how it is applied in the form.

## Calculation flow

```flow
1. Unit area load :: From the literature, monitoring or a model of the same land use and region (kg/ha/yr; bacteria in cfu/ha/yr).
2. Reduction :: A reduction efficiency of the activity (%), or the unit area load with the project.
3. Load :: Area of the activity times the load removed per hectare (kg/yr).
```

## Equations

The area is that of the activity, or the area that drains to it.

### UAL and reduction efficiency

```equation
\mathrm{WQB} &= \mathrm{UAL} \times A \times \frac{E}{100} && [\text{kg/yr}]
```

$\mathrm{UAL}$ is the unit area load without the project, $A$ the area (ha) and $E$ the reduction efficiency of the activity (%).

### UAL of each condition

```equation
\mathrm{WQB} &= A \times \left(\mathrm{UAL}_{\text{without}} - \mathrm{UAL}_{\text{with}}\right) && [\text{kg/yr}]
```

For an avoided load, the two conditions are the land **degraded** (without the activity) and as it is **today** (protected): $\mathrm{WQB} = A \times (\mathrm{UAL}_{\text{degraded}} - \mathrm{UAL}_{\text{current}})$.

## Parameters

| Parameter | Form | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|---|
| Area of the activity | Both | ha | You | Area where the activity is implemented, or the area that drains to it | Greater than 0 |
| Unit area load without project | UAL and efficiency | kg/ha/yr (cfu/ha/yr) | You | Literature, monitoring or models of the same land use and region | ≥ 0 |
| Load reduction efficiency | UAL and efficiency | % | You | Studies of the activity; the guide recommends values of the same region | 0 to 100 |
| Unit area load of each condition | UAL of each condition | kg/ha/yr (cfu/ha/yr) | You | As above, for each condition | ≥ 0 |

## Worked example

**Restoration of native vegetation** (Table D1.1 of the guide): {{wqb.d1_ual.area_ha}} ha of degraded land give {{wqb.d1_ual.ual_a}} kg/ha/yr of sediment; restored as forest, {{wqb.d1_ual.ual_b}} kg/ha/yr.

```equation
\mathrm{WQB} = {{wqb.d1_ual.area_ha}} \times ({{wqb.d1_ual.ual_a}} - {{wqb.d1_ual.ual_b}}) = \mathbf{ {{wqb.d1_ual.result}} }\ \text{kg/yr}
```

The guide gives 20.1 t/yr.

**Cover crops**, with an efficiency: {{wqb.d1_factor.area_ha}} ha with {{wqb.d1_factor.ual}} kg/ha/yr of nitrogen, and cover crops that remove {{wqb.d1_factor.reduction_pct}} % of it.

```equation
\mathrm{WQB} = {{wqb.d1_factor.ual}} \times {{wqb.d1_factor.area_ha}} \times \frac{ {{wqb.d1_factor.reduction_pct}} }{100} = \mathbf{ {{wqb.d1_factor.result}} }\ \text{kg/yr}
```

## Assumptions

- The unit area load and the efficiency represent the land use, soils and climate of the project.
- The area is the same in both conditions.

## References

- Appendix D-1. Pollutant Reduction Efficiency, Water Quality Benefit Accounting guide (WRI and partners, 2025); Table D1.1.
