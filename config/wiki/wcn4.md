# WCN4 – Agricultural irrigation efficiency

Changing flood irrigation for drip, or lining canals, reduces the water withdrawn for irrigation. Part of the water withdrawn would have returned to the source anyway (return flow), so only the rest is a real saving. WCN4 estimates **how many cubic metres per year of consumption are avoided**.

- **Indicator:** Reduced consumption (m³/yr).
- **Method:** Consumption Method, [Appendix A-2 of the VWBA guide](appendix:wcn4).
- **Data:** every value is yours; none comes from the database.

## Calculation flow

```flow
1. Withdrawal saved :: (Withdrawal without − withdrawal with) × duration, as in WCN2.
2. Return flow :: The fraction of the withdrawal that returns to the source by percolation or runoff.
3. Consumption saved :: Withdrawal saved × (1 − return flow fraction).
```

## Equations

```equation
\mathrm{VWB} &= \frac{Q_{\text{without}} - Q_{\text{with}}}{1000} \times \text{days} \times 86,400 \times (1 - \mathrm{RF}) && [\text{m}^3/\text{yr}]
```

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Withdrawal without project | L/s | You | Meters or the irrigation district | ≥ 0 |
| Withdrawal with project | L/s | You | The same after the measures, or the design | ≥ 0 |
| Project duration | days | You | Days of the irrigation season | ≥ 1 |
| Return flow fraction (RF) | 0–1 | You | Depends on the crop and the irrigation type; it must be supported with local information | 0 to 1 |

## Worked example

Drip irrigation lowers the withdrawal from {{wcn4.without}} L/s to {{wcn4.with}} L/s during a season of {{wcn4.days}} days; {{wcn4.return}} of the water withdrawn used to return to the river.

```equation
\text{Withdrawal saved} &= \frac{ {{wcn4.without}} - {{wcn4.with}} }{1000} \times {{wcn4.days}} \times 86,400 = {{wcn4.withdrawal}}\ \text{m}^3
\mathrm{VWB} &= {{wcn4.withdrawal}} \times (1 - {{wcn4.return}}) = \mathbf{ {{wcn4.result}} }\ \text{m}^3/\text{yr}
```

## Withdrawal or consumption?

Appendix A-2 gives two cases:

- **Withdrawal** ([WCN2](wiki:wcn2)): the water is tightly allocated and the goal is to apply less water. Enter a return flow of 0 here, or use WCN2.
- **Consumption** (this page): the source is scarce and the goal is to cut water evaporated without use.

If the case is unclear, consumption gives the more conservative benefit.

> Caution (Appendix A-2): more efficient irrigation can end up increasing consumption if farmers expand the area or change to thirstier crops (the "efficiency paradox"). The method does not account for this.

## References

- [Appendix A-2. Withdrawal and Consumption Methods](appendix:wcn4), VWBA guide.
- Scott, C. A., Vicuña, S., Blanco-Gutiérrez, I., Meza, F., & Varela-Ortega, C. (2014). Irrigation efficiency and water-policy implications for river basin resilience. Hydrology and Earth System Sciences, 18, 1339–1348.
- Sears, L. et al. (2018). Jevons' paradox and efficient irrigation technology. Sustainability, 10(5), 1590.
