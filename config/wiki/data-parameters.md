# Method parameters

Some values of the methods are not maps but numbers from the literature or decisions of the tool. This page lists all of them: the defaults that appear in a form (you can always change them) and the constants inside the calculations.

## Defaults of the forms

| Parameter | Default | Where it comes from | Used in |
|---|---|---|---|
| Root zone depth | 0.15 m | Haberle & Svoboda (2015) give 68 cm for the minimum growing range. The tool uses 15 cm because the change of soil carbon happens mostly in the first 15 cm (Jayaraman et al. 2022), so the benefit is not overestimated | [AP2](wiki:ap2) |
| Plant available water coefficient | 3 (m/m)/(kg/kg) | Bagnall et al. (2022): +1 % of SOC (10 g/kg) gives +0.03 m³/m³ of available water, mean of all texture classes of non-calcareous soils | [AP2](wiki:ap2) |
| Required per-capita availability | 20 L/person/day | Reasonable access of WHO and UNICEF (2000): at least 20 L/person/day from a source within 1 km of the home. Default of Appendix A-3 | [GGI3](wiki:ggi3), [WASH – Volume provided](wiki:wash_provided) |
| Per capita water consumption (report) | 150 L/person/day | WHO (Howard et al. 2020): about 100 L/person/day covers drinking, cooking and hygiene with optimal access; the domestic use reported worldwide is usually 150–300 L/person/day, more than 300 in the United States, Canada, Australia and parts of Europe and less than 100 in many countries of Africa and Asia. The tool takes the lower end of the usual range, so the number of people is not overestimated. Use the value of the region of the project if you know it | Report: people who benefit = total volume / (consumption / 1000 × 365) |

## Constants of the calculations

| Constant | Value | Where it comes from | Used in |
|---|---|---|---|
| Runoff reduction by agricultural practices | 24.5 % | Mean of 21.9–27.2 % for no-tillage in the meta-analysis of Sun et al. (2015). Francaviglia et al. (2023) report 30–65 % for zero tillage; the tool keeps the meta-analysis | [AP1](wiki:ap1) |
| Design rain for the CN with practices | 95th percentile of the rainy days | Decision of the tool: the reduction is applied to a large storm, where practices matter most | [AP1](wiki:ap1) |
| Annual increase of soil organic carbon | +2.7 % per year | Mean of 13 annual increases of SOC under conservation agriculture compiled by Powlson et al. (2016), each over a base of 17.22 Mg C/ha | [AP2](wiki:ap2) |
| Ratio CO₂e / C | 3.67 | Molar masses 44/12: 1 t of carbon in the soil is 3.67 t of CO₂ removed (Appendix A-14, Okolo et al. 2023) | [AP2](wiki:ap2) |
| Minimum valid bulk density | 1,000 kg/m³ | Pixels of BD below this value are taken as no data | [AP2](wiki:ap2) |
| Initial abstraction | 0.2 · S | Standard ratio of the SCS Curve Number method | [AP1](wiki:ap1), [CR](wiki:cr_runoff), [CR seasonal](wiki:cr_seasonal) |
| Evapotranspiration curves | forest: w = 2.0, E0 = 1410 mm; grass: w = 0.5, E0 = 1100 mm | Zhang et al. (2001), the equation suggested by Appendix A-2 | [WCN5](wiki:wcn5) |
| Maximum soil depth | 500 mm | Design of the tool: the soil water of the methods is that of the first half metre | [CR seasonal](wiki:cr_seasonal) |
| Percolation travel time | (saturation − field capacity) / Ks | SWAT (Neitsch et al. 2011): each day the soil loses 1 − e^(−1/TT) of its water above field capacity | [CR seasonal](wiki:cr_seasonal) |
| Water stress of the evapotranspiration | Linear from field capacity (1) to wilting point (0) | FAO-56 (Allen et al. 1998): a drying soil evapotranspires less than the reference ET | [CR seasonal](wiki:cr_seasonal) |
| Initial soil water | State after the first year | Spin-up: the first year is run from field capacity and its final soil water starts the series | [CR seasonal](wiki:cr_seasonal) |
| Dry months | SPI < 0 | Decision of the tool: the "season of interest" of Appendix A-15 is the months drier than usual | [CR seasonal](wiki:cr_seasonal) |
| Distributions of the SPI | 12, best by RMSE | Each calendar month is fitted with 12 distributions by maximum likelihood and the closest to the empirical one is kept | [CR seasonal](wiki:cr_seasonal) |

## Values from tables of the database

These values come from tables and are explained with their data:

- Curve Number by land cover and soil group: [Curve Number](wiki:data-curve-number).
- Canopy storage by land cover: [Land cover](wiki:data-land-cover).
- Soil organic carbon by land cover, saturated water content, bulk density and conductivity: [Soil](wiki:data-soil).

## References

- Allen, R. G., Pereira, L. S., Raes, D., & Smith, M. (1998). Crop evapotranspiration: guidelines for computing crop water requirements. FAO Irrigation and Drainage Paper 56, chapter 8. [Chapter 8](https://www.fao.org/4/x0490e/x0490e0e.htm)
- Bagnall, D. K. et al. (2022). Carbon-sensitive pedotransfer functions for plant available water. Soil Science Society of America Journal, 86(3), 612–629. [Article](https://acsess.onlinelibrary.wiley.com/doi/10.1002/saj2.20395)
- Francaviglia, R., Almagro, M., & Vicente-Vicente, J. L. (2023). Conservation agriculture and soil organic carbon: principles, processes, practices and policy options. Soil Systems, 7(1), 17. [Article](https://www.mdpi.com/2571-8789/7/1/17)
- Haberle, J., & Svoboda, P. (2015). Calculation of available water supply in crop root zone and the water balance of crops. Contributions to Geophysics and Geodesy, 45(4), 285–298. [Article](https://journal.geo.sav.sk/cgg/article/view/138/132)
- Howard, G., Bartram, J., Williams, A., Overbo, A., Fuente, D., & Geere, J.-A. (2020). Domestic water quantity, service level and health, second edition. World Health Organization, Geneva. [Report](https://www.who.int/publications/i/item/9789240015241)
- Jayaraman, S. et al. (2022). Conservation agricultural practices impact on soil organic carbon, soil aggregation and greenhouse gas emission in a vertisol. Agriculture, 12(7), 1004. [Article](https://www.mdpi.com/2077-0472/12/7/1004)
- Neitsch, S. L., Arnold, J. G., Kiniry, J. R., & Williams, J. R. (2011). Soil and Water Assessment Tool Theoretical Documentation, Version 2009. Texas Water Resources Institute. [Report](https://oaktrust.library.tamu.edu/handle/1969.1/128050)
- Okolo, C. C. et al. (2023). Soil organic carbon, total nitrogen stocks and CO2 emissions in top- and subsoils with contrasting management regimes in semi-arid environments. Scientific Reports, 13, 1117.
- Powlson, D. S., Stirling, C. M., Thierfelder, C., White, R. P., & Jat, M. L. (2016). Does conservation agriculture deliver climate change mitigation through soil carbon sequestration in tropical agro-ecosystems? Agriculture, Ecosystems & Environment, 220, 164–174. [Article](https://www.sciencedirect.com/science/article/pii/S0167880916300056)
- Sun, Y., Zeng, Y., Shi, Q., Pan, X., & Huang, S. (2015). No-tillage controls on runoff: a meta-analysis. Soil and Tillage Research, 153, 1–6. [Article](https://www.sciencedirect.com/science/article/pii/S0167198715000884)
- WHO and UNICEF (2000). Global Water Supply and Sanitation Assessment 2000 Report. Geneva and New York.
- Zhang, L., Dawes, W. R., & Walker, G. R. (2001). Response of mean annual evapotranspiration to vegetation changes at catchment scale. Water Resources Research, 37(3), 701–708. [Article](https://agupubs.onlinelibrary.wiley.com/doi/pdf/10.1029/2000WR900325)
