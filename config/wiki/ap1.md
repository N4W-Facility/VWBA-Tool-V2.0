# AP1 – Reduced runoff

Agricultural practices such as no-tillage, cover crops or mulching let more rain infiltrate, so less of it runs off. AP1 estimates **how many cubic metres of surface runoff per year the basin stops producing** when the practices are applied to the agricultural portfolio.

- **Indicator:** Reduced runoff (m³/yr).
- **Method:** Curve Number method, [Appendix A-1 of the VWBA guide](appendix:ap1).
- **Unit of analysis:** the whole basin (see [How the tool works](wiki:how-it-works)).

## Calculation flow

```flow
1. Daily precipitation P :: The daily series of the basin (mm), from the project file P.csv or a CSV you choose.
2. Two Curve Numbers :: CN without practices (baseline) and CN with practices, both averaged over the basin.
3. Retention S :: For each CN: $S = 25400/\mathrm{CN} - 254$ (mm), the most water the soil can retain once runoff starts.
4. Daily runoff Q :: For each day and each CN: $Q = (P - 0.2S)^2 / (P + 0.8S)$, and $Q = 0$ when $P \le 0.2S$.
5. Mean annual runoff :: Q of every day is added up for each year and the yearly totals are averaged (mm/yr).
6. Volume :: Depth (mm) / 1000 × basin area (m²) = runoff volume (m³/yr), for each scenario.
7. Benefit :: Reduced runoff = volume without practices − volume with practices.
```

## Equations

```equation
S &= \frac{25400}{\mathrm{CN}} - 254 && [\text{mm}]
Q &= \begin{cases} \dfrac{(P - 0.2S)^2}{P + 0.8S} & \text{if } P > 0.2S \\[4pt] 0 & \text{if } P \le 0.2S \end{cases} && [\text{mm/day}]
V &= \frac{A}{1000} \cdot \frac{1}{n} \sum_{y=1}^{n} \sum_{t \in y} Q_t && [\text{m}^3/\text{yr}]
\mathrm{VWB} &= V(\mathrm{CN}_{\text{without}}) - V(\mathrm{CN}_{\text{with}}) && [\text{m}^3/\text{yr}]
```

$0.2S$ is the **initial abstraction**: the rain that the soil and vegetation hold before any runoff starts. $A$ is the basin area (m²), $n$ the number of years and $Q_t$ the runoff of day $t$ of year $y$.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Daily precipitation series | mm/day | Database, or a CSV you choose | P.csv: daily mean of the CPC Global Unified Gauge-Based precipitation grid (NOAA, 0.5°) over the cells of the basin (see [Climate](wiki:data-climate)) | Same format as P.csv; values ≥ 0 |
| Curve Number without activities | – | Database, or you | Mean of CN.tif over the basin. Each pixel takes the CN of its land cover and hydrologic soil group (table CN.csv, see [Curve Number](wiki:data-curve-number)) | Greater than 0, at most 100 |
| Curve Number with activities | – | Database, or you | Same map, with the CN of the portfolio pixels lowered so that their runoff drops by {{ap1.reduction_pct}} % (see below and [Method parameters](wiki:data-parameters)) | Greater than 0, at most 100 |
| Basin area | m² | Project | Area of the delineated basin | – |

### Where the Curve Number map comes from

- **Land cover:** the business-as-usual land cover of the database (Li et al. 2017, scenario A2, year 2100), so the baseline is the basin as it would be in the future without the project (see [Land cover](wiki:data-land-cover)).
- **Hydrologic soil group:** layer SG of the database (HYSOGs250m, Ross et al. 2018), groups A (high infiltration) to D (low infiltration).
- **CN by land cover and soil group:** table CN.csv of the database (Ray et al. 2010; Jaafar et al. 2019). For example, agriculture has CN 67, 78, 85 and 89 for groups A, B, C and D. The full table, and the decisions for water, grassland and sparse vegetation, are in [Curve Number](wiki:data-curve-number).

### How the Curve Number with practices is obtained

The appendix expects the user to know the CN with practices. When you press **Database**, the tool estimates it:

1. Sun et al. (2015), a meta-analysis, found that no-tillage reduces surface runoff by 21.9 % to 27.2 %; the tool uses the average, **{{ap1.reduction_pct}} %**. Francaviglia et al. (2023) report 30 % to 65 % for zero tillage; the tool keeps the meta-analysis value.
2. The design rain is the **95th percentile** of the rainy days of the series.
3. For each pixel of the portfolio, the tool computes the runoff of the design rain, reduces it by {{ap1.reduction_pct}} %, and finds the CN that would produce that reduced runoff.
   - If the pixel produces **no runoff** with the design rain (low CN or little rain, $P \le 0.2\,S$), there is no runoff to reduce and the pixel **keeps its CN**. Every CN at or below that threshold gives zero runoff, so no single reduced CN exists.
4. The CN with practices is the mean of the basin with those new values; pixels outside the portfolio keep their CN.

Because the portfolio changes with the area on the map, this value follows the area you choose.

## Worked example

A basin of **{{ap1.area_ha}} ha** with two years of data. Each year has three rainy days; the other days are dry. CN without practices = **{{ap1.cn_without}}**, CN with practices = **{{ap1.cn_with}}**.

**Step 1 – Retention.** Without practices runoff starts after $0.2S = {{ap1.ia_without}}$ mm of rain; with practices $S = {{ap1.s_with}}$ mm and runoff starts after {{ap1.ia_with}} mm.

```equation
S = \frac{25400}{ {{ap1.cn_without}} } - 254 = \mathbf{ {{ap1.s_without}} }\ \text{mm}
```

**Step 2 – Daily runoff.** For the 60 mm storm, without practices (with practices: **{{ap1.q60_with}} mm**):

```equation
Q = \frac{(60 - {{ap1.ia_without}})^2}{60 + 0.8 \times {{ap1.s_without}}} = \mathbf{ {{ap1.q60_without}} }\ \text{mm}
```

| Day | P (mm) | Q without (mm) | Q with (mm) |
|---|---|---|---|
| 2021, day 1 | {{ap1.y2021_1_p}} | {{ap1.y2021_1_q_without}} | {{ap1.y2021_1_q_with}} |
| 2021, day 2 | {{ap1.y2021_2_p}} | {{ap1.y2021_2_q_without}} | {{ap1.y2021_2_q_with}} |
| 2021, day 3 | {{ap1.y2021_3_p}} | {{ap1.y2021_3_q_without}} | {{ap1.y2021_3_q_with}} |
| **2021 total** | | **{{ap1.y2021_sum_without}}** | **{{ap1.y2021_sum_with}}** |
| 2022, day 1 | {{ap1.y2022_1_p}} | {{ap1.y2022_1_q_without}} | {{ap1.y2022_1_q_with}} |
| 2022, day 2 | {{ap1.y2022_2_p}} | {{ap1.y2022_2_q_without}} | {{ap1.y2022_2_q_with}} |
| 2022, day 3 | {{ap1.y2022_3_p}} | {{ap1.y2022_3_q_without}} | {{ap1.y2022_3_q_with}} |
| **2022 total** | | **{{ap1.y2022_sum_without}}** | **{{ap1.y2022_sum_with}}** |

The 12 mm and 8 mm days produce no runoff: they are below the initial abstraction.

**Step 3 – Mean annual runoff.** Without practices (with practices: **{{ap1.mean_depth_with}} mm/yr**):

```equation
\frac{ {{ap1.y2021_sum_without}} + {{ap1.y2022_sum_without}} }{2} = \mathbf{ {{ap1.mean_depth_without}} }\ \text{mm/yr}
```

**Step 4 – Volume.** Without practices (with practices: **{{ap1.volume_with}} m³/yr**):

```equation
\frac{ {{ap1.mean_depth_without}}\ \text{mm} }{1000} \times {{ap1.area_ha}}\ \text{ha} \times 10,000\ \text{m}^2/\text{ha} = \mathbf{ {{ap1.volume_without}} }\ \text{m}^3/\text{yr}
```

**Step 5 – Benefit.** The reduced runoff:

```equation
{{ap1.volume_without}} - {{ap1.volume_with}} = \mathbf{ {{ap1.result}} }\ \text{m}^3/\text{yr}
```

The figures are shown rounded; the tool keeps every decimal, so redoing the steps by hand can differ by a few cubic metres.

### Example of the Curve Number with practices

Three pixels with CN 85, 85 and 78; only the first is in the portfolio (mean CN = {{ap1.cn_mean_before}}). The 95th percentile of the rainy days of the series above is {{ap1.p95}} mm. With CN 85 that rain produces {{ap1.q95_before}} mm of runoff; {{ap1.reduction_pct}} % less is {{ap1.q95_after}} mm, which corresponds to CN **{{ap1.cn_pixel_after}}**. The CN with practices is the new mean: **{{ap1.cn_mean_after}}**.

## Assumptions

- **The basin is the unit of analysis**, and the Curve Numbers are basin averages (composite CN). Runoff computed with an average CN is not exactly the average of the runoff of each pixel; it is the usual simplification of the SCS method.
- **The precipitation is the same over the whole basin**: the mean of the 0.5° grid cells around it.
- **The CN does not change with soil moisture, slope or evapotranspiration.** The appendix mentions those adjustments (as in SWAT); the tool uses fixed CNs, as the spreadsheet approach of the appendix does.
- **The baseline is the business-as-usual land cover**, without the practices.
- **Practices change only the pixels of the portfolio**, and their effect is a {{ap1.reduction_pct}} % runoff reduction for the design rain, applied every day as a lower CN.
- **Every calendar year of the series counts as one year**, even if it is incomplete. Use series of complete years; the appendix recommends **at least three years** of daily data.

## Pixels without runoff in dry basins

In dry basins the design rain can be small. For example, with a 95th percentile of 13.6 mm, every pixel with CN ≤ 79 produces no runoff. Those pixels keep their CN; if they were left out of the mean, the mean would only keep the pixels with the highest CN and the CN with practices could end up **higher** than without practices:

| Pixel | CN without practices | CN with practices |
|---|---|---|
| A | 70 | 70 (no runoff: keeps its CN) |
| B | 70 | 70 (no runoff: keeps its CN) |
| C | 90 | 88 |
| D | 90 | 88 |
| **Mean** | **80** | **79** |

If A and B were left out, the mean with practices would be 88 and AP1 negative, although the practices reduce the runoff of every pixel.

## References

- [Appendix A-1. Curve Number Method](appendix:ap1), VWBA guide.
- Sun, Y., Zeng, Y., Shi, Q., Pan, X., & Huang, S. (2015). No-tillage controls on runoff: a meta-analysis. Soil and Tillage Research, 153, 1–6. [Article](https://www.sciencedirect.com/science/article/pii/S0167198715000884)
- Francaviglia, R., Almagro, M., & Vicente-Vicente, J. L. (2023). Conservation agriculture and soil organic carbon: principles, processes, practices and policy options. Soil Systems, 7(1), 17. [Article](https://www.mdpi.com/2571-8789/7/1/17)
- Li, X. et al. (2017). A new global land-use and land-cover change product at a 1-km resolution for 2010 to 2100 based on human–environment interactions. Annals of the American Association of Geographers, 107(5). [Article](https://doi.org/10.1080/24694452.2017.1303357)
- Ray, D. K., Duckles, J. M., & Pijanowski, B. C. (2010). The impact of future land use scenarios on runoff volumes in the Muskegon River Watershed. Environmental Management, 46, 351–366. [Article](https://link.springer.com/article/10.1007/s00267-010-9533-z)
- Jaafar, H. H., Ahmad, F. A., & El Beyrouthy, N. (2019). GCN250, new global gridded curve numbers for hydrologic modeling and design. Scientific Data, 6(1), 145. [Article](https://www.nature.com/articles/s41597-019-0155-x)
- Ross, C. W. et al. (2018). HYSOGs250m, global gridded hydrologic soil groups for curve-number-based runoff modeling. Scientific Data, 5, 180091. [Article](https://doi.org/10.1038/sdata.2018.91)
- CPC Global Unified Gauge-Based Analysis of Daily Precipitation, NOAA PSL. [Dataset](https://psl.noaa.gov/data/gridded/data.cpc.globalprecip.html)
- Neitsch, S. L. et al. (2011). Soil and Water Assessment Tool, theoretical documentation (equations of the Curve Number method).
