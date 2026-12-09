# AP2 – Volume captured

Agricultural practices such as no-tillage, cover crops or mulching raise the soil organic carbon (SOC). Soil with more carbon holds more water that plants can use. AP2 estimates **how many cubic metres per year the soil of the agricultural portfolio captures in addition**, because its water holding capacity grows.

- **Indicator:** Volume captured (m³/yr).
- **Method:** Soil Water Holding Capacity Method, [Appendix A-14 of the VWBA guide](appendix:ap2).
- **Unit of analysis:** the whole basin (see [How the tool works](wiki:how-it-works)). The carbon gained is the basin total: only the portfolio pixels change, so it equals the gain of the portfolio. The portfolio area enters the root zone dry weight and the storage, where it cancels out (see below); the result would be the same with the basin area.

## Calculation flow

```flow
1. Carbon gained :: CO₂e in the soil with practices minus CO₂e without practices (t), converted to kg of carbon with the ratio 1 C = 3.67 CO₂e.
2. Root zone dry weight :: Portfolio area × root zone depth × mean bulk density of the basin (kg of soil).
3. Relative carbon gain :: Carbon gained / dry weight (kg of carbon per kg of soil).
4. Water holding capacity gained :: Relative gain × plant available water coefficient (m of water per m of soil).
5. Storage gained :: Capacity gained × root zone depth × portfolio area (m³).
6. Volume captured :: Storage gained × number of times the soil is recharged in a year.
```

## Equations

```equation
\Delta C &= \frac{(\mathrm{CO_2e}_{\text{with}} - \mathrm{CO_2e}_{\text{without}}) \times 1000}{3.67} && [\text{kg C}]
\mathrm{RZDW} &= A \cdot d \cdot \mathrm{BD} && [\text{kg}]
\Delta\mathrm{SOC} &= \frac{\Delta C}{\mathrm{RZDW}} && [\text{kg/kg}]
\Delta\mathrm{WHC} &= \Delta\mathrm{SOC} \cdot k && [\text{m/m}]
\Delta S &= \Delta\mathrm{WHC} \cdot d \cdot A && [\text{m}^3]
\mathrm{VWB} &= N \cdot \Delta S && [\text{m}^3/\text{yr}]
```

$A$ is the portfolio area (m²), $d$ the root zone depth (m), $\mathrm{BD}$ the bulk density (kg/m³), $k$ the plant available water coefficient and $N$ the number of recharges per year.

> Note: $A$ and $d$ appear in $\mathrm{RZDW}$ and again in $\Delta S$, so they cancel: $\mathrm{VWB} = N \cdot \Delta C \cdot k / \mathrm{BD}$. The result does not depend on the portfolio area or the root depth themselves, only through the carbon gained ($\Delta C$), which grows with the portfolio.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| CO₂e without activities | t CO₂e | Database, or you | Total SOC of the basin (map SOC, from [Soil](wiki:data-soil)) × 3.67 | ≥ 0 |
| CO₂e with activities | t CO₂e | Database, or you | The same, with the SOC of the portfolio pixels raised by 2.7 % ([Method parameters](wiki:data-parameters)). Follows the portfolio area | ≥ 0 |
| Plant available water coefficient | (m/m)/(kg/kg) | Default 3, or you | Bagnall et al. (2022), see [Method parameters](wiki:data-parameters) | ≥ 0 |
| Root zone depth | m | Default 0.15, or you | Haberle & Svoboda (2015) and Jayaraman et al. (2022), see [Method parameters](wiki:data-parameters) | > 0 |
| Number of times recharged | per year | You | Rain events of a representative year that refill the soil in the season when plants use the water (Appendix A-14). Default 1 | Integer ≥ 0 |
| Bulk density | kg/m³ | Project (not shown in the form) | Mean of the map BD over the basin; values below 1,000 kg/m³ are taken as no data ([Soil](wiki:data-soil)) | – |
| Portfolio area | ha | Portfolio | Area chosen for the agricultural portfolio | – |

### How the CO₂e of the database is obtained

1. The map SOC of the project gives tons of carbon per pixel: the stock per hectare of its land cover class (Liu et al. 2022) times the pixel area ([Soil](wiki:data-soil)).
2. **Without activities:** the sum of the basin, rounded to whole tons, × 3.67.
3. **With activities:** the pixels of the agricultural portfolio are multiplied by 1.027 (+2.7 %, one year of conservation agriculture after Powlson et al. 2016), then summed, rounded and × 3.67.

The difference comes only from the portfolio pixels, so it grows with the area you choose.

## Worked example

The case study of Appendix A-14: regenerative agriculture on {{ap2.area_ha}} ha ({{ap2.area_m2}} m²), root zone depth {{ap2.depth}} m, bulk density {{ap2.density}} kg/m³, coefficient {{ap2.coefficient}} and {{ap2.recharges}} recharges per year. The CO₂e goes from {{ap2.co2e_baseline}} t to {{ap2.co2e_with}} t.

**Step 1 – Carbon gained.**

```equation
\Delta C = \frac{ {{ap2.delta_co2e}}\ \text{t} \times 1000}{3.67} = \mathbf{ {{ap2.carbon}} }\ \text{kg}
```

**Step 2 – Dry weight.**

```equation
\mathrm{RZDW} = {{ap2.area_m2}}\ \text{m}^2 \times {{ap2.depth}}\ \text{m} \times {{ap2.density}}\ \text{kg/m}^3 = \mathbf{ {{ap2.dry_weight}} }\ \text{kg}
```

**Step 3 – Relative gain.**

```equation
\Delta\mathrm{SOC} = \frac{ {{ap2.carbon}} }{ {{ap2.dry_weight}} } = \mathbf{ {{ap2.relative}} }\ \text{kg/kg}
```

**Step 4 – Capacity gained.**

```equation
\Delta\mathrm{WHC} = {{ap2.relative}} \times {{ap2.coefficient}} = \mathbf{ {{ap2.whc}} }\ \text{m/m}
```

**Step 5 – Storage gained.**

```equation
\Delta S = {{ap2.whc}} \times {{ap2.depth}}\ \text{m} \times {{ap2.area_m2}}\ \text{m}^2 = \mathbf{ {{ap2.storage}} }\ \text{m}^3
```

**Step 6 – Volume captured.** Then the same with the short form:

```equation
\mathrm{VWB} &= {{ap2.recharges}} \times {{ap2.storage}} = \mathbf{ {{ap2.result}} }\ \text{m}^3/\text{yr}
&= \frac{ {{ap2.recharges}} \times {{ap2.carbon}} \times {{ap2.coefficient}} }{ {{ap2.density}} } = {{ap2.shortcut}}\ \text{m}^3/\text{yr}
```

> Error in the appendix: its step (4) divides by a dry weight of {{ap2.appendix_dry_weight}} kg, ten times the product of its own inputs ({{ap2.dry_weight}} kg). That is why the appendix reports 261,200 m³, ten times less than the correct result. The tool uses the right dry weight.

## Assumptions

- **One year of practices.** The +2.7 % is the mean annual increase of SOC; the benefit is that of one year of practices, not of the accumulated carbon.
- **Same increase everywhere.** Every pixel of the portfolio gains 2.7 % of its own stock, whatever the soil or climate.
- **Basin mean bulk density.** One value of BD for all the portfolio.
- **The coefficient does not depend on texture.** Bagnall et al. (2022) give 3 as the mean over all texture classes of non-calcareous soils.
- **Recharges are your judgement.** The appendix asks for the qualifying rain events of a representative year. The tool starts at 1, the most conservative value that still gives a benefit: one refill a year. The result grows in proportion to this number, so raise it only with evidence of more refills.

## References

- [Appendix A-14. Soil Water Holding Capacity Method](appendix:ap2), VWBA guide.
- Bagnall, D. K. et al. (2022). Carbon-sensitive pedotransfer functions for plant available water. Soil Science Society of America Journal, 86(3), 612–629. [Article](https://acsess.onlinelibrary.wiley.com/doi/10.1002/saj2.20395)
- Haberle, J., & Svoboda, P. (2015). Calculation of available water supply in crop root zone and the water balance of crops. Contributions to Geophysics and Geodesy, 45(4), 285–298. [Article](https://journal.geo.sav.sk/cgg/article/view/138/132)
- Jayaraman, S. et al. (2022). Conservation agricultural practices impact on soil organic carbon, soil aggregation and greenhouse gas emission in a vertisol. Agriculture, 12(7), 1004. [Article](https://www.mdpi.com/2077-0472/12/7/1004)
- Liu, Q., Yang, D., Cao, L., & Anderson, B. (2022). Assessment and prediction of carbon storage based on land use/land cover dynamics in the tropics: a case study of Hainan Island, China. Land, 11(2), 244. [Article](https://doi.org/10.3390/land11020244)
- Okolo, C. C. et al. (2023). Soil organic carbon, total nitrogen stocks and CO2 emissions in top- and subsoils with contrasting management regimes in semi-arid environments. Scientific Reports, 13, 1117.
- Powlson, D. S., Stirling, C. M., Thierfelder, C., White, R. P., & Jat, M. L. (2016). Does conservation agriculture deliver climate change mitigation through soil carbon sequestration in tropical agro-ecosystems? Agriculture, Ecosystems & Environment, 220, 164–174. [Article](https://www.sciencedirect.com/science/article/pii/S0167880916300056)
