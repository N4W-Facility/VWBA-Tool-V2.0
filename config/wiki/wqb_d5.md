# D-5 – Water quality monitoring

The benefit comes from **measured** flows and concentrations. The guide accepts three designs: the inlet and the outlet of the activity, the same site before and after the project, or the project site against a similar control site without the project.

- **Indicators:** reduced pollutant load; concentration reduction; temperature reduction.
- **Method:** Water Quality Monitoring, Appendix D-5 of the WQBA guide. Choose the design and the result in the form.

## Calculation flow

```flow
1. Design :: Inlet and outlet, before and after, or control and project sites.
2. Measurements :: Annual flow and concentration (or temperature) of each condition, from a monitoring plan that represents the year.
3. Benefit :: Load of the first condition minus the second (kg/yr), or the percent reduction.
```

## Equations

In every form, $Q$ is the annual flow (m³/yr), $C$ the concentration (mg/L; bacteria in cfu/100 mL) or the temperature (°C), and $k$ is 0.001 for mg/L and $10^4$ for cfu/100 mL.

### Load: inlet and outlet

```equation
\mathrm{WQB} &= k \times \left(Q_{\text{in}}\,C_{\text{in}} - Q_{\text{out}}\,C_{\text{out}}\right) && [\text{kg/yr}]
```

### Load: before and after

```equation
\mathrm{WQB} &= k \times \left(Q_{\text{before}}\,C_{\text{before}} - Q_{\text{after}}\,C_{\text{after}}\right) && [\text{kg/yr}]
```

### Load: control and project sites

```equation
\mathrm{WQB} &= k \times \left(\frac{Q_c}{A_c}\,C_c - \frac{Q_p}{A_p}\,C_p\right) \times A_p && [\text{kg/yr}]
```

The flows are divided by the drainage area of each site, so that sites of different size can be compared; the result is scaled to the area of the project site.

### Percent: inlet and outlet

```equation
\mathrm{WQB} &= 100 \times \frac{C_{\text{in}} - C_{\text{out}}}{C_{\text{in}}} && [\%]
```

### Percent: before and after

```equation
\mathrm{WQB} &= 100 \times \frac{C_{\text{before}} - C_{\text{after}}}{C_{\text{before}}} && [\%]
```

### Percent: control and project sites

```equation
\mathrm{WQB} &= 100 \times \frac{C_c - C_p}{C_c} && [\%]
```

## Parameters

| Parameter | Form | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|---|
| Annual flow of each condition | Loads | m³/yr | You | Flow monitoring | ≥ 0 |
| Concentration or temperature of each condition | All | mg/L, cfu/100 mL or °C | You | Water quality monitoring | ≥ 0; first condition greater than 0 for a percent |
| Drainage area of each site | Control site | ha | You | Area that drains to each monitoring point | Greater than 0 |
| Temperature statistic | Percent | – | Default peak, or you | Average or peak | – |

## Worked example

**Stream temperature** before and after the project (example of the guide): the peak temperature drops from {{wqb.d5_percent.c_a}} °C to {{wqb.d5_percent.c_b}} °C.

```equation
\mathrm{WQB} = 100 \times \frac{ {{wqb.d5_percent.c_a}} - {{wqb.d5_percent.c_b}} }{ {{wqb.d5_percent.c_a}} } = \mathbf{ {{wqb.d5_percent.result}} }\ \%
```

**Restored wetland against a control site:** the control site drains {{wqb.d5_control.area_control_ha}} ha and gives {{wqb.d5_control.q_control}} m³/yr with {{wqb.d5_control.c_control}} mg/L of nitrogen; the project site drains {{wqb.d5_control.area_project_ha}} ha and gives {{wqb.d5_control.q_project}} m³/yr with {{wqb.d5_control.c_project}} mg/L.

```equation
\mathrm{WQB} = 0.001 \times ({{wqb.d5_control.control_per_ha}} \times {{wqb.d5_control.c_control}} - {{wqb.d5_control.project_per_ha}} \times {{wqb.d5_control.c_project}}) \times {{wqb.d5_control.area_project_ha}} = \mathbf{ {{wqb.d5_control.result}} }\ \text{kg/yr}
```

## Assumptions

- The monitoring represents the year (seasons, wet and dry periods), and the two conditions were measured in the same way.
- A control site is similar to the project site in land use, soils and climate.
- **Errata of the guide.** The equation of the control site writes the concentration of the control site in both terms; the project term uses the concentration of the project site, as the method describes.

## References

- Appendix D-5. Water Quality Monitoring, Water Quality Benefit Accounting guide (WRI and partners, 2025).
