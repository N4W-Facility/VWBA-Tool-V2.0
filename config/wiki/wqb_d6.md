# D-6 – Modeling

The benefit comes from a **model** of the field or the watershed (for example SWAT, HSPF, APEX or PLET), run twice: once without the project and once with it. The tool takes the results of both runs; the model itself is run outside the tool.

- **Indicators:** reduced pollutant load; avoided pollutant load; concentration reduction; temperature reduction.
- **Method:** Modeling, Appendix D-6 of the WQBA guide. Choose which results of the model you enter.

## Calculation flow

```flow
1. Model :: A model calibrated for the site, with the land use and practices of each condition. Name it and its source in the form.
2. Runs :: One run without the project (or with the land degraded, for an avoided load) and one with it.
3. Benefit :: Difference of loads (kg/yr) or percent reduction of concentration or temperature.
```

## Equations

For an avoided load, the conditions are the land degraded and as it is today (protected).

### Flow and concentration of each run

```equation
\mathrm{WQB} &= k \times \left(Q_{\text{without}}\,C_{\text{without}} - Q_{\text{with}}\,C_{\text{with}}\right) && [\text{kg/yr}]
```

$Q$ is the annual flow (m³/yr), $C$ the concentration (mg/L; bacteria in cfu/100 mL), and $k$ is 0.001 for mg/L and $10^4$ for cfu/100 mL.

### Unit area loads of each run

```equation
\mathrm{WQB} &= A \times \left(\mathrm{UAL}_{\text{without}} - \mathrm{UAL}_{\text{with}}\right) && [\text{kg/yr}]
```

### Percent reduction

```equation
\mathrm{WQB} &= 100 \times \frac{C_{\text{without}} - C_{\text{with}}}{C_{\text{without}}} && [\%]
```

## Parameters

| Parameter | Form | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|---|
| Model and source of the results | All | – | You (optional) | Model, version and report of the runs | – |
| Annual flow of each run | Flow and concentration | m³/yr | You | Model output | ≥ 0 |
| Concentration or temperature of each run | Flow and concentration, Percent | mg/L, cfu/100 mL or °C | You | Model output | ≥ 0; first run greater than 0 for a percent |
| Area | Unit area loads | ha | You | Area modeled | Greater than 0 |
| Unit area load of each run | Unit area loads | kg/ha/yr (cfu/ha/yr) | You | Model output | ≥ 0 |
| Temperature statistic | Percent | – | Default peak, or you | Average or peak | – |

## Worked example

**Grassland conservation** (example of the guide): a SWAT model of {{wqb.d6.area_ha}} ha (1,000 acres) gives {{wqb.d6.ual_a}} kg/ha/yr of sediment if the grassland were degraded, and practically {{wqb.d6.ual_b}} if it is protected.

```equation
\mathrm{WQB} = {{wqb.d6.area_ha}} \times ({{wqb.d6.ual_a}} - {{wqb.d6.ual_b}}) = \mathbf{ {{wqb.d6.result}} }\ \text{kg/yr}
```

That is about 1,800 short tons per year, as in the guide.

## Assumptions

- The model is calibrated or validated for the region, and both runs use the same climate and parameters except those the project changes.
- **Errata of the guide.** The text asks for "a separate simulation for without-project conditions" twice; the second run is the condition with the project.

## References

- Appendix D-6. Modeling, Water Quality Benefit Accounting guide (WRI and partners, 2025).
