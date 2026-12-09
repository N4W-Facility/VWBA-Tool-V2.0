# CR – Maintained recharge and seasonal storage

Vegetation that is conserved or restored changes how rain is split between runoff, infiltration and the soil. With less runoff, more water enters the soil, recharges the aquifer and stays available for plants and springs in the dry season. This tab gives **two indicators**, computed with the same daily soil water balance:

- **Recharge** (m³/yr): water that percolates to the aquifer in addition, on dry days.
- **Seasonal storage** (m³/yr): water available in the soil above the wilting point during the dry days (on average), plus the recharge of those days, in addition.

- **Method:** Increased recharge and seasonal water availability method, [Appendix A-15 of the VWBA guide](appendix:cr_recharge), with the runoff of [Appendix A-1](appendix:cr_runoff).
- **Unit of analysis:** the whole basin (see [How the tool works](wiki:how-it-works)).

> Use only the indicator that matches the water challenge of the basin: recharge if the concern is the aquifer, seasonal storage if it is water in the dry season (Appendix A-15). They must not be added.

## Calculation flow

```flow
1. Daily runoff :: Curve Number method (A-1) with the CN without and with activities, as in [Avoided runoff](wiki:cr_runoff).
2. Daily soil water balance :: For each scenario, every day: infiltration, soil water and recharge (A-15).
3. Dry months :: Monthly SPI of the precipitation; a month is dry when SPI < 0.
4. Daily gains :: With project minus without project, only on dry days (net: a day with less than the baseline subtracts).
5. Indicators :: Recharge: sum of the gains over the dry days, divided by the years of the series. Seasonal storage: mean soil water gained on the dry days + that recharge. × basin area.
```

## Step 2: daily soil water balance

The soil starts at field capacity. Every day:

```equation
I &= P - \mathrm{ET} - \mathrm{CS} - Q && [\text{mm}] \quad \text{infiltration}
\mathrm{SW} &= \mathrm{SW}_{\text{previous}} + I && \text{never below 0; a negative } I \text{ takes water from the soil}
```

Then, depending on the soil water $\mathrm{SW}$:

```equation
\mathrm{SW} \ge \mathrm{SAT} &\;\Rightarrow\; R = I, \quad \mathrm{SW} = \mathrm{SAT} && \text{saturated: all infiltration recharges}
\mathrm{FC} < \mathrm{SW} < \mathrm{SAT} &\;\Rightarrow\; R = \min(R_r,\ I), \quad \mathrm{SW} = \mathrm{SW} - R && \text{percolation by Darcy's law}
\mathrm{SW} \le \mathrm{FC} &\;\Rightarrow\; R = 0 && \text{the soil keeps the water}
```

The percolation $R_r$ uses the unsaturated conductivity of van Genuchten–Mualem:

```equation
S_e &= \frac{\mathrm{SW} - \mathrm{PWP}}{\mathrm{SAT} - \mathrm{PWP}} && \text{relative saturation}
K &= K_s \, S_e^{0.5} \left[ 1 - \left( 1 - S_e^{1/m} \right)^{m} \right]^2, \qquad m = 1 - \frac{1}{n}, \quad n = 1.56
R_r &= \frac{I}{\mathrm{SAT} - \mathrm{FC}} \, K && [\text{mm/day}]
```

$n = 1.56$ is the van Genuchten parameter of a loam soil (Fan et al.). The hydraulic gradient is taken as proportional to the water infiltrated relative to the storage between field capacity and saturation.

## Step 3: dry months with the SPI

The Standardized Precipitation Index compares the rain of each month with the rain of the same month in the other years:

1. Monthly totals of the series.
2. For each calendar month, 12 distributions are fitted by maximum likelihood (normal, lognormal, gamma, Weibull, exponential, Nakagami, extreme value, generalized extreme value, t location-scale, generalized Pareto, logistic and log-logistic); the one closest to the empirical distribution (lowest RMSE) is kept.
3. SPI = the normal quantile of the probability of each month. SPI < 0 means drier than usual.

> Decision: Appendix A-15 asks the user to choose a "season of interest". The tool takes the **months with SPI < 0** of the series as that season, so it adapts to each basin and to each year.

## Step 4 and 5: indicators

```equation
\Delta R_d &= \frac{A}{1000} \left( R_{\text{with}} - R_{\text{without}} \right) && [\text{m}^3]
\Delta\mathrm{SW}_d &= \frac{A}{1000} \left[ (\mathrm{SW}_{\text{with}} - \mathrm{PWP})^+ - (\mathrm{SW}_{\text{without}} - \mathrm{PWP})^+ \right] && [\text{m}^3]
\text{Recharge} &= \frac{1}{n} \sum_{d \in \text{dry days}} \Delta R_d && [\text{m}^3/\text{yr}]
\text{Seasonal storage} &= \overline{\Delta\mathrm{SW}}_{\text{dry days}} + \text{Recharge} && [\text{m}^3/\text{yr}]
```

$(x)^+$ means $\max(x, 0)$, $A$ is the basin area (m²), $n$ the number of years of the series and $\overline{\Delta\mathrm{SW}}_{\text{dry days}}$ the mean of $\Delta\mathrm{SW}_d$ over the dry days.

- **Available water.** The appendix multiplies the soil water by a "% Available"; the tool counts the water above the permanent wilting point, which is the water plants can use.
- **Soil water is averaged, recharge is added.** Recharge is a flow: each day new water reaches the aquifer, so the days are added. Soil water is a stock: 1 mm more in the soil during the whole dry season is 1 mm, not 1 mm per day, so it is averaged over the dry days.
- **Only the dry periods count** (methodological decision of the tool): both indicators keep the days of the months with SPI < 0, the season when the water is most needed.

> Why the soil water is averaged: if it were added day by day, the same water would count again on every dry day, and the seasonal storage could exceed all the runoff the project avoids in a year, which is impossible because that avoided runoff is the only extra water that can enter the soil.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Curve Number without activities | – | Database, or you | Mean of CN.tif ([Curve Number](wiki:data-curve-number)) | Greater than 0, at most 100 |
| Curve Number with activities | – | Database, or you | CN rebuilt with the conservation portfolio ([Avoided runoff](wiki:cr_runoff)) | Greater than 0, at most 100 |
| Daily precipitation series (P) | mm/day | Database, or a CSV you choose | P.csv ([Climate](wiki:data-climate)) | Same format as P.csv |
| Daily evapotranspiration series (ET) | mm/day | Database, or a CSV you choose | ETP.csv, reference ET (ETos) of Hobbins et al. 2023 ([Climate](wiki:data-climate)) | Same format |
| Daily canopy storage series (CS) | mm/day | Database | P of the form × mean canopy storage of the basin (map CS, [Land cover](wiki:data-land-cover)). Written as CS.csv | Same format |
| Soil water content at saturation (SAT) | mm | Database, or you | Smax × soil depth (at most 500 mm), averaged over the basin ([Soil](wiki:data-soil)) | ≥ field capacity |
| Soil water content at field capacity (FC) | mm | Database, or you | CC × soil depth, averaged over the basin ([Soil](wiki:data-soil)) | ≥ wilting point, ≤ saturation |
| Permanent wilting point (PWP) | mm | Database, or you | PMP × soil depth, averaged over the basin ([Soil](wiki:data-soil)) | ≤ field capacity |
| Saturated hydraulic conductivity (Ks) | mm/day | Database, or you | Mean of the Ks map, Ottoni et al. (2019) ([Soil](wiki:data-soil)) | ≥ 0 |

The soil contents are water depths: for each pixel, the water content (m³/m³) × soil depth × the real area of the pixel, summed and divided by the basin area.

## Worked example of the daily balance

Five days with SAT = {{cr_seasonal.smax}} mm, FC = {{cr_seasonal.fc}} mm, PWP = {{cr_seasonal.pwp}} mm, Ks = {{cr_seasonal.ks}} mm/day, ET = 3 mm/day and canopy storage of 10 % of the rain. CN = {{cr_seasonal.cn_without}} without activities and {{cr_seasonal.cn_with}} with activities. The soil starts at {{cr_seasonal.fc}} mm.

| Day | P | CS | Q without | I without | SW without | R without | Q with | I with | SW with | R with |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | {{cr_seasonal.d1_p}} | {{cr_seasonal.d1_cs}} | {{cr_seasonal.d1_q_without}} | {{cr_seasonal.d1_i_without}} | {{cr_seasonal.d1_sw_without}} | {{cr_seasonal.d1_r_without}} | {{cr_seasonal.d1_q_with}} | {{cr_seasonal.d1_i_with}} | {{cr_seasonal.d1_sw_with}} | {{cr_seasonal.d1_r_with}} |
| 2 | {{cr_seasonal.d2_p}} | {{cr_seasonal.d2_cs}} | {{cr_seasonal.d2_q_without}} | {{cr_seasonal.d2_i_without}} | {{cr_seasonal.d2_sw_without}} | {{cr_seasonal.d2_r_without}} | {{cr_seasonal.d2_q_with}} | {{cr_seasonal.d2_i_with}} | {{cr_seasonal.d2_sw_with}} | {{cr_seasonal.d2_r_with}} |
| 3 | {{cr_seasonal.d3_p}} | {{cr_seasonal.d3_cs}} | {{cr_seasonal.d3_q_without}} | {{cr_seasonal.d3_i_without}} | {{cr_seasonal.d3_sw_without}} | {{cr_seasonal.d3_r_without}} | {{cr_seasonal.d3_q_with}} | {{cr_seasonal.d3_i_with}} | {{cr_seasonal.d3_sw_with}} | {{cr_seasonal.d3_r_with}} |
| 4 | {{cr_seasonal.d4_p}} | {{cr_seasonal.d4_cs}} | {{cr_seasonal.d4_q_without}} | {{cr_seasonal.d4_i_without}} | {{cr_seasonal.d4_sw_without}} | {{cr_seasonal.d4_r_without}} | {{cr_seasonal.d4_q_with}} | {{cr_seasonal.d4_i_with}} | {{cr_seasonal.d4_sw_with}} | {{cr_seasonal.d4_r_with}} |
| 5 | {{cr_seasonal.d5_p}} | {{cr_seasonal.d5_cs}} | {{cr_seasonal.d5_q_without}} | {{cr_seasonal.d5_i_without}} | {{cr_seasonal.d5_sw_without}} | {{cr_seasonal.d5_r_without}} | {{cr_seasonal.d5_q_with}} | {{cr_seasonal.d5_i_with}} | {{cr_seasonal.d5_sw_with}} | {{cr_seasonal.d5_r_with}} |

All values in mm. I is shown as 0 on days with a negative balance: on the dry days 2 and 5 the 3 mm of ET leave the soil instead, so SW drops. Over the five days the recharge is {{cr_seasonal.r_total_without}} mm without activities and {{cr_seasonal.r_total_with}} mm with activities: less runoff leaves more water to infiltrate and percolate. In the tool, these daily differences are then kept only on dry days and turned into m³ with the basin area.

## Net differences

The benefit is the difference **with project − without project** of each dry day, also when it is negative. A negative day is a dry day in which the baseline recharges or keeps more water than the project, usually because the same water arrives on a different day:

| | Day 1 | Day 2 | Total |
|---|---|---|---|
| Recharge without project | 0 mm | 1 mm | 1 mm |
| Recharge with project | 1 mm | 0 mm | 1 mm |
| Difference | +1 | −1 | **0** |
| If negative days were set to zero | +1 | 0 | +1 (wrong) |

The project only moved the same millimetre one day earlier, so the benefit is 0. Setting negative days to zero would count the gain and ignore the loss. If over all the dry days the project gives less water than the baseline, the result is negative: that is also real information.

## Assumptions

- **ET is the reference evapotranspiration.** The balance subtracts ETos every day, without a crop coefficient or a reduction when the soil is dry.
- **One soil for the basin.** Saturation, field capacity, wilting point and Ks are basin averages; the soil depth is limited to 500 mm.
- **Canopy storage does not change with the activity.** It comes from today's land cover and is the same in both scenarios (a limitation of the data, see [Land cover](wiki:data-land-cover)).
- **Loam soil for the conductivity curve** (n = 1.56) in every basin.
- **Every calendar year counts**, even if incomplete; the appendix asks for at least three years of daily data.

## Outputs

The calculation writes in the project TS_SWY.csv (daily SPI, recharge and soil water of both scenarios, in m³) and SPI.png (monthly SPI).

## Notes and known issues

- **Annual values.** The monthly SPI totals use the year of each month, and both indicators are divided by the number of years of the series.
- **SPI with few years** (known limitation): with about ten values per month, the distribution with the lowest RMSE can give extreme SPI values (for example SPI 6.2 with a generalized Pareto). The dry months are still those with SPI < 0, but the graph and the drought classes may look unrealistic.
- **Recharge equal to zero for long periods** (open): in the test project the recharge is zero for several years in both scenarios. It is under review.

## References

- [Appendix A-15. Increased recharge and seasonal water availability method](appendix:cr_recharge), VWBA guide.
- [Appendix A-1. Curve Number Method](appendix:cr_runoff), VWBA guide.
- Fan, Y., Gong, J., Wang, Y., Shao, X., & Zhao, T. (2019). Application of Philip infiltration model to film hole irrigation. Water Supply, 19(3), 978–985. [Article](https://doi.org/10.2166/ws.2018.185)
- McKee, T. B., Doesken, N. J., & Kleist, J. (1993). The relationship of drought frequency and duration to time scales. Proceedings of the 8th Conference on Applied Climatology, 179–184.
- Neitsch, S. L., Arnold, J. G., Kiniry, J. R., & Williams, J. R. (2011). Soil and Water Assessment Tool Theoretical Documentation, Version 2009. Texas Water Resources Institute. [Report](https://oaktrust.library.tamu.edu/handle/1969.1/128050)
- van Genuchten, M. T. (1980). A closed-form equation for predicting the hydraulic conductivity of unsaturated soils. Soil Science Society of America Journal, 44(5), 892–898.
