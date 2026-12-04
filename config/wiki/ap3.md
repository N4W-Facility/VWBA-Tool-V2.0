# AP3 – Volume improved

Agricultural practices such as better fertilizer and manure management, precision agriculture or less pesticide reduce the pollutants that runoff carries from the fields. AP3 estimates **how many cubic metres per year of water reach the receiving water body with better quality** because of the practices.

- **Indicator:** Volume improved (m³/yr).
- **Method:** Nonpoint Source Pollutant Reduction Method, [Appendix A-13 of the VWBA guide](appendix:ap3).
- **Data:** every value is yours. The tool does not take any of them from the database (see Decisions).

## Before using it

Appendix A-13 applies only when a water quality problem is known. Its five steps:

1. Identify the water quality concerns of the receiving water body and their indicators.
2. Find the local thresholds of each indicator (or those of WHO, US EPA, the European Union…).
3. Confirm that without the project the water body does not meet them.
4. Confirm that the practices act on a known source of those pollutants.
5. Estimate the volume improved with the equation below.

## Calculation flow

```flow
1. Post-project runoff :: The runoff that leaves the land of the activity after the project (m³/yr). If the concern is groundwater, the post-project recharge.
2. Fraction improved :: Improvement achieved by the activity / improvement needed, in the same units. At most 1.
3. Fraction of challenges addressed :: Water quality challenges the activity addresses / challenges caused by the land use (at most 4).
4. Volume improved :: Runoff × fraction improved × fraction of challenges.
```

## Equations

```equation
\mathrm{FI} &= \frac{\mathrm{IIA}}{\mathrm{TIN}} \le 1
\mathrm{FCA} &= \frac{\mathrm{NA}}{\mathrm{NL}}, \qquad 1 \le \mathrm{NL} \le 4
\mathrm{VWB} &= Q \cdot \mathrm{FI} \cdot \mathrm{FCA} && [\text{m}^3/\text{yr}]
```

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Post-project runoff (Q) | m³/yr | You | Runoff of the activity's land after the project, with the Curve Number method, a runoff coefficient or a water quality model (WQBA). For groundwater concerns, the post-project recharge | ≥ 0 |
| Incremental improvement by activity (IIA) | any unit | You | Reduction of load or concentration achieved, measured or from a WQBA method | ≥ 0 and ≤ TIN |
| Total improvement needed (TIN) | same unit as IIA | You | Reduction needed to meet the threshold of step 2 | > 0 |
| WQ challenges addressed (NA) | – | You | Challenges (sediments, eutrophication, toxicity…) that the activity meaningfully improves | Integer, 0 to NL |
| WQ challenges caused by land use (NL) | – | You | Distinct challenges linked to this land use | Integer, 1 to 4 |

IIA and TIN only need the same unit, because only their ratio is used: tons per year of nitrogen, mg/L of concentration, or a percentage of load.

## Worked example

Runoff of {{ap3.runoff}} m³/yr leaves fields that cause two challenges (nitrogen and sediments). The practices cut the nitrogen load by {{ap3.iia}} t/yr, while {{ap3.tin}} t/yr are needed to meet the standard; they do not change the sediments.

```equation
\mathrm{FI} &= \frac{ {{ap3.iia}} }{ {{ap3.tin}} } = \mathbf{ {{ap3.fraction_improved}} }
\mathrm{FCA} &= \frac{ {{ap3.na}} }{ {{ap3.nl}} } = \mathbf{ {{ap3.fraction_challenges}} }
\mathrm{VWB} &= {{ap3.runoff}} \times {{ap3.fraction_improved}} \times {{ap3.fraction_challenges}} = \mathbf{ {{ap3.result}} }\ \text{m}^3/\text{yr}
```

## Decisions

- **The runoff is yours.** The original tool filled it with the runoff of the basin computed with the Curve Number **without** practices. That is neither post-project nor the area of the activity, so the field now has no database value (approved on 2026-12-03). You can compute it with the Curve Number of [AP1](wiki:ap1), applied to the area of the activity.
- **Limits of the appendix.** IIA cannot exceed TIN: if the activity achieves more than needed, enter IIA = TIN (fraction 1). TIN must be greater than 0, so targets such as 0.05 mg/L are possible. NL goes from 1 to 4 and NA cannot exceed NL.
- **Seasonal problems.** If the concern occurs only in one season, use the runoff of that season only, so as not to overclaim (Appendix A-13).

## References

- [Appendix A-13. Nonpoint Source Pollutant Reduction Method](appendix:ap3), VWBA guide.
- Reig, P., Larson, W., Vionnet, S., & Bayart, J. B. (2019). Volumetric Water Benefit Accounting (VWBA): A Method for Implementing and Valuing Water Stewardship Activities. Working Paper. World Resources Institute.
- WRI, LimnoTech and TNC (2023). Water Quality Benefit Accounting (WQBA): Standardized Methods for Quantifying Water Quality Benefits of Water Stewardship Activities. Draft guidance, May 2023.
