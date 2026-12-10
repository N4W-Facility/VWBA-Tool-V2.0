# D-4 – Treatment system

For systems **built to treat water** (a wetland, a filter, a bioreactor, a treatment plant), the benefit is a mass balance: the load that enters the system minus the load that leaves it. When only concentrations are known, the benefit is the percent reduction.

- **Indicators:** reduced pollutant load; concentration reduction; temperature reduction.
- **Method:** Treatment System, Appendix D-4 of the WQBA guide. Choose how it is applied in the form.

## Calculation flow

```flow
1. Inlet :: Annual flow and concentration that enter the system (design values or measurements).
2. Outlet :: Annual flow and concentration that leave it.
3. Benefit :: Load in minus load out (kg/yr), or the percent reduction of the concentration or the temperature.
```

## Equations

### Reduced load (mass balance)

```equation
\mathrm{WQB} &= k \times \left(Q_{\text{in}}\,C_{\text{in}} - Q_{\text{out}}\,C_{\text{out}}\right) && [\text{kg/yr}]
```

$Q$ is the annual flow (m³/yr) and $C$ the concentration (mg/L; bacteria in cfu/100 mL). $k$ converts the units: 0.001 for mg/L (1 m³ = 1,000 L) and $10^4$ for cfu/100 mL. The outlet flow can be lower than the inlet flow (infiltration, evaporation).

### Percent reduction

```equation
\mathrm{WQB} &= 100 \times \frac{C_{\text{in}} - C_{\text{out}}}{C_{\text{in}}} && [\%]
```

For temperature, $C$ is the average or peak temperature (°C) at the inlet and the outlet; choose which in the form.

## Parameters

| Parameter | Form | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|---|
| Annual flow at the inlet and at the outlet | Mass balance | m³/yr | You | Design of the system or flow measurements | ≥ 0 |
| Concentration at the inlet and at the outlet | Both | mg/L (cfu/100 mL) | You | Design efficiency or monitoring | ≥ 0; inlet greater than 0 for a percent |
| Temperature at the inlet and at the outlet | Percent | °C | You | Monitoring | Inlet greater than 0 |
| Temperature statistic | Percent | – | Default peak, or you | Average or peak | – |

## Worked example

**Ultraviolet disinfection** of a wastewater treatment plant (example of the guide): {{wqb.d4_percent.c_a}} cfu/100 mL at the inlet and {{wqb.d4_percent.c_b}} at the outlet.

```equation
\mathrm{WQB} = 100 \times \frac{ {{wqb.d4_percent.c_a}} - {{wqb.d4_percent.c_b}} }{ {{wqb.d4_percent.c_a}} } = \mathbf{ {{wqb.d4_percent.result}} }\ \%
```

The result is above 90 %, so the tool saves it with a warning to justify it (Appendix F).

**Treatment wetland**, mass balance: {{wqb.d4_load.q_a}} m³/yr enter with {{wqb.d4_load.c_a}} mg/L of nitrogen and {{wqb.d4_load.q_b}} m³/yr leave with {{wqb.d4_load.c_b}} mg/L.

```equation
\mathrm{WQB} = 0.001 \times ({{wqb.d4_load.q_a}} \times {{wqb.d4_load.c_a}} - {{wqb.d4_load.q_b}} \times {{wqb.d4_load.c_b}}) = \mathbf{ {{wqb.d4_load.result}} }\ \text{kg/yr}
```

## Assumptions

- The inlet is the condition without the project: the water would reach the water body untreated.
- Flows and concentrations are annual values, or averages that represent the year.

## References

- Appendix D-4. Treatment System, Water Quality Benefit Accounting guide (WRI and partners, 2025).
