# D-3 – Universal Soil Loss Equation

The Universal Soil Loss Equation (USLE) estimates the **soil that erosion removes** from a field each year. The activity changes the cover factor (C) or the practice factor (P), and the benefit is the sediment that is no longer lost. Nutrients bound to the sediment, such as phosphorus, follow with a **potency factor**.

- **Indicators:** reduced pollutant load; avoided pollutant load.
- **Pollutants:** sediment and nutrients (Table C-1).
- **Method:** Universal Soil Loss Equation, Appendix D-3 of the WQBA guide.

## Calculation flow

```flow
1. Soil loss :: A = R × K × LS × C × P for each condition (t/ha/yr).
2. Sediment :: Area × (A without − A with) × 1000 (kg/yr).
3. Bound pollutant :: For nutrients, the sediment times the potency factor (kg of pollutant per kg of sediment).
```

## Equations

```equation
A &= R \times K \times \mathrm{LS} \times C \times P && [\text{t/ha/yr}]
\mathrm{WQB} &= \text{Area} \times \left(A_{\text{without}} - A_{\text{with}}\right) \times 1000 && [\text{kg/yr}]
\mathrm{WQB}_{\text{bound}} &= \mathrm{WQB} \times \mathrm{PF} && [\text{kg/yr}]
```

$R$, $K$ and $\mathrm{LS}$ are the same in both conditions. If the activity changes the erodibility $K$ (the guide admits it when the soil is monitored), enter $K$ with the project and it replaces $K$ in $A_{\text{with}}$.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Area | ha | You | Area of the activity | Greater than 0 |
| R, rainfall and runoff erosivity | MJ·mm/(ha·h·yr) | You | Erosivity maps or rainfall records | ≥ 0 |
| K, soil erodibility | t·ha·h/(ha·MJ·mm) | You | Soil survey | ≥ 0 |
| LS, slope length and steepness | – | You | Terrain of the field | ≥ 0 |
| C, cover and management, each condition | – | You | Tables for the crop and its management | 0 to 1 |
| P, conservation practice, each condition | – | You | Tables for the practice (contouring, terraces…) | 0 to 1 |
| K with the project (optional) | t·ha·h/(ha·MJ·mm) | You | Only if the activity changes the soil | ≥ 0 |
| Potency factor | kg/kg | You | Content of the pollutant in the sediment (asked only for nutrients) | 0 to 1 |

## Worked example

**Agroforestry** on {{wqb.d3.area_ha}} ha with $R$ = {{wqb.d3.r_factor}}, $K$ = {{wqb.d3.k_factor}} and $\mathrm{LS}$ = {{wqb.d3.ls_factor}}. Trees lower $C$ from {{wqb.d3.cover_a}} to {{wqb.d3.cover_b}} and the practice lowers $P$ from {{wqb.d3.p_a}} to {{wqb.d3.p_b}}.

```equation
A_{\text{without}} &= {{wqb.d3.r_factor}} \times {{wqb.d3.k_factor}} \times {{wqb.d3.ls_factor}} \times {{wqb.d3.cover_a}} \times {{wqb.d3.p_a}} = {{wqb.d3.soil_a}}\ \text{t/ha/yr}
A_{\text{with}} &= {{wqb.d3.r_factor}} \times {{wqb.d3.k_factor}} \times {{wqb.d3.ls_factor}} \times {{wqb.d3.cover_b}} \times {{wqb.d3.p_b}} = {{wqb.d3.soil_b}}\ \text{t/ha/yr}
\mathrm{WQB} &= {{wqb.d3.area_ha}} \times ({{wqb.d3.soil_a}} - {{wqb.d3.soil_b}}) \times 1000 = \mathbf{ {{wqb.d3.result}} }\ \text{kg/yr}
```

With the potency factor of phosphorus of Table D3.1, {{wqb.d3_p.potency}} kg of P per kg of sediment, the phosphorus not lost is **{{wqb.d3_p.result}} kg/yr**.

## Assumptions

- USLE gives the soil that leaves the field, not the sediment that reaches the river: the benefit is at the edge of the field.
- **Errata of the guide.** The equation of the bound pollutant uses the potency factor of the condition without the project in both terms. The tool uses a single factor, because the guide says the factor does not usually change. The example of Table D3.1 does not agree with its own factors (and does not give R, K and LS), so it is not reproduced here; only its potency factor is used.

## References

- Appendix D-3. Universal Soil Loss Equation, Water Quality Benefit Accounting guide (WRI and partners, 2025); Table D3.1.
- Wischmeier, W. H. and Smith, D. D. (1978). Predicting Rainfall Erosion Losses: A Guide to Conservation Planning. Agriculture Handbook 537, USDA.
