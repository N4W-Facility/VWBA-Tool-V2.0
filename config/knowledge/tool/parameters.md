# How the default parameters of the methods were set

_From DataBase.xlsx, sheet Params_Methods. Sources of the default values the app proposes._

## Appendix A-1. Curve Number Method

### Change CN for Agricultural Practices

Authors such as Francaviglia et al. (2023) report that the co-benefit of runoff reduction from agricultural practices such as zero tillage can be between 30% and 65%. Other authors such as  sun et al. (2015) report the effectiveness of no-tillage (NT) in reducing surface runoff is between 21.9% and 27.2%. For the purposes of the tool, an average value of 24.5% is considered. The NC with activities is estimated as the value that generates a 24.5% reduction in runoff with a precipitation of equal to the 95% percentile of the global precipitation time series.

Sun, Y., Zeng, Y., Shi, Q., Pan, X., & Huang, S. (2015). No-tillage controls on runoff: A meta-analysis. Soil and Tillage Research, 153, 1-6. https://www.sciencedirect.com/science/article/pii/S0167198715000884

Francaviglia, R., Almagro, M., Luis, J., & Vicente, V. (2023). conservation agriculture and soil organic carbon: principles, processes, practices and policy options. Soil Syst., 7 (17): 1–35. https://www.mdpi.com/2571-8789/7/1/17

## Appendix A-2. Withdrawal and Consumption Methods

### Evapotranspiration (Zhang et al. 2001)

Following the volumetric benefits guide, evapotranspiration is estimated with the equation of Zhang et al (2001). Precipitation and forest area ratio are taken from the daily precipitation and canopy database respectively.

Zhang, L., Dawes, W. R., & Walker, G. R. (2001). Response of mean annual evapotranspiration to vegetation changes at catchment scale. Water resources research, 37(3), 701-708. https://agupubs.onlinelibrary.wiley.com/doi/pdf/10.1029/2000WR900325

## Appendix A-14: Soil Water Holding Capacity Method

### Root zone depth

According to the root zone depth data reported by Haberle & Svoboda (2015), the mean value of the minimum range of the growing condition. The above gives a value of 68 cm. However, according to carbon change studies, the greatest changes occur in the first 15 cm of the soil. In order not to generate an overestimation of the benefits, a default value of 15 cm is considered in the tool.

Haberle, J., & Svoboda, P. (2015). Calculation of available water supply in crop root zone and the water balance of crops. Contributions to Geophysics and Geodesy, 45(4), 285-298. https://journal.geo.sav.sk/cgg/article/view/138/132

### Change of Soil Organic Carbon (SOC) for Agricultural Practices

The amount of SOC stock was significantly affected by different tillage practices and cropping systems (Supplementary Figure S5). The values of SOC stock for CT, RT and NT varied from 3.54 to 3.76 Mg C/ha (3.65 ± 0.04 Mg C/ha), 3.58 to 4.14 Mg C/ha (3.84 ± 0.123 Mg C/ha) and 3.90 to 4.48 Mg C/ha (4.22 ± 0.133 Mg C/ha) at 0–5 cm depth, respectively; and the corresponding values at 5–15 cm depth were 9.69 to 10.87 Mg C/ha, 9.30 to 12.28 Mg C/ha; 10.47 to 11.68 Mg C/ha, respectively. Irrespective of soil depths, a higher SOC stock was recorded under NT compared to RT and CT practices. The NT recorded significantly higher SOC stock (11.35 ± 0.29 Mg C/ha) than RT (10.43 ± 0.67 mg C/ha) and CT (10.10 ± 0.26 Mg C/ha) at 5–15 cm depth, whereas at the lower depths (i.e., 15–30 cm) tillage systems did not have any significant effect on the SOC stock.

### No tillage (NT)

| Depth | SOC (Mg C/ha) for 7 year |  |  |
|---|---|---|---|
|  | Before | After | Increase (yr) |
| 0 - 5 cm | 3.9 | 4.48 | 0.02125 |
| 5 - 15 cm | 10.47 | 11.48 | 0.01378 |

Jayaraman, S., Sahu, M., Sinha, N. K., Mohanty, M., Chaudhary, R. S., Yadav, B., ... & Dalal, R. C. (2022). Conservation agricultural practices impact on soil organic carbon, soil aggregation and greenhouse gas emission in a vertisol. Agriculture, 12(7), 1004. https://www.mdpi.com/2077-0472/12/7/1004

Conservation agriculture (CA), comprising minimum soil disturbance, retention of crop residues and crop diversification, is widely promoted for reducing soil degradation and improving agricultural sustainability. It is also claimed to mitigate climate change through soil carbon sequestration: we conducted a meta-analysis of soil organic carbon (SOC) stock changes under CA practices in two tropical regions, the Indo-Gangetic Plains (IGP) and Sub-Saharan Africa (SSA), to quantify this. In IGP annual increases in SOC stock compared to conventional practice were between 0.16 and 0.49 Mg C ha-1 yr-1. In SSA increases were between 0.28 and 0.96 Mg C ha-1 yr-1, but with much greater variation and a significant number of cases with no measurable increase.

### SOC (Mg C/ha*year)

| Change | Base | After | Increase |
|---|---|---|---|
| 0.37 | 17.22 | 17.59 | 0.02149 |
| 0.49 | 17.22 | 17.71 | 0.02846 |
| 0.16 | 17.22 | 17.38 | 0.009292 |
| 0.47 | 17.22 | 17.69 | 0.02729 |
| 0.111 | 17.22 | 17.33 | 0.006446 |
| 0.54 | 17.22 | 17.76 | 0.03136 |
| 0.96 | 17.22 | 18.18 | 0.05575 |
| 0.45 | 17.22 | 17.67 | 0.02613 |
| 1.01 | 17.22 | 18.23 | 0.05865 |
| 0.28 | 17.22 | 17.5 | 0.01626 |
| 0.74 | 17.22 | 17.96 | 0.04297 |
| 0.3 | 17.22 | 17.52 | 0.01742 |
| 0.38 | 17.22 | 17.6 | 0.02207 |

Powlson, D. S., Stirling, C. M., Thierfelder, C., White, R. P., & Jat, M. L. (2016). Does conservation agriculture deliver climate change mitigation through soil carbon sequestration in tropical agro-ecosystems?. Agriculture, ecosystems & environment, 220, 164-174. https://www.sciencedirect.com/science/article/pii/S0167880916300056

Averaging the percentage increases in SOC, the average annual increase in SOC is 2.7%. For the tool, a default value of 2.7% is then considered.

### Plant available water holding capacity coefficient

| According with Bagnall et al .(2022), for an increase in SOC of 10 g kg–1 (1%) in noncalcareous soils, an average increase in θAWHC of 3.0 mm 100 mm–1 soil (0.03 m3 m–3) on average across all soil texture classes was found. For the tool, a default value 3 ((m/m)/(kg/kg)). |  |  |  |  | Bagnall, D. K., Morgan, C. L., Cope, M., Bean, G. M., Cappellazzi, S., Greub, K., ... & Honeycutt, C. W. (2022). Carbon‐sensitive pedotransfer functions for plant available water. Soil Science Society of America Journal, 86(3), 612-629.. https://acsess.onlinelibrary.wiley.com/doi/10.1002/saj2.20395 |
|---|---|---|---|---|---|

### Root zone dry weight (kg)

This parameter is spatially estimated from the tool's database.
