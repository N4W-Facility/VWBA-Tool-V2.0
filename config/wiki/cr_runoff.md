# CR – Avoided runoff

Conserving forest that would be lost, and restoring degraded land to shrubland or forest, keeps a vegetation cover that lets more rain infiltrate. CR estimates **how many cubic metres of surface runoff per year the basin avoids** compared with the future without the project.

- **Indicator:** Avoided runoff (m³/yr).
- **Method:** Curve Number method, [Appendix A-1 of the VWBA guide](appendix:cr_runoff). Same calculation as [AP1](wiki:ap1); only the Curve Number with activities changes.
- **Unit of analysis:** the whole basin (see [How the tool works](wiki:how-it-works)).

## Calculation flow

```flow
1. Conservation portfolio :: The pixels chosen in five steps (conservation, then restoration), until the area you choose is covered. See [Land cover](wiki:data-land-cover).
2. Curve Number without activities :: Mean of the CN map, built from the land cover of 2100 without the project (LULC_BaU).
3. Curve Number with activities :: The same map, with the class of the portfolio pixels replaced by the class of the activity.
4. Daily runoff :: Curve Number method for each day and each scenario (as in AP1).
5. Avoided runoff :: (Mean annual runoff without − with) / 1000 × basin area.
```

## Equations

```equation
S &= \frac{25400}{\mathrm{CN}} - 254 && [\text{mm}]
Q &= \begin{cases} \dfrac{(P - 0.2S)^2}{P + 0.8S} & \text{if } P > 0.2S \\[4pt] 0 & \text{if } P \le 0.2S \end{cases} && [\text{mm/day}]
\mathrm{VWB} &= \frac{A}{1000} \cdot \frac{1}{n} \sum_{y=1}^{n} \Big( \sum_{t \in y} Q_t^{\text{without}} - \sum_{t \in y} Q_t^{\text{with}} \Big) && [\text{m}^3/\text{yr}]
```

$A$ is the basin area (m²), $n$ the number of years and $Q_t$ the runoff of day $t$ of year $y$, with the Curve Number without and with activities.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Curve Number without activities | – | Database, or you | Mean of CN.tif over the basin ([Curve Number](wiki:data-curve-number)) | Greater than 0, at most 100 |
| Curve Number with activities | – | Database, or you | Mean of the CN map rebuilt with the portfolio classes over LULC_BaU and the soil group, with CN.csv ([Curve Number](wiki:data-curve-number)). Follows the portfolio area | Greater than 0, at most 100 |
| Daily precipitation series | mm/day | Database, or a CSV you choose | P.csv ([Climate](wiki:data-climate)) | Same format as P.csv |
| Basin area | m² | Project | Area of the delineated basin | – |

### How the Curve Number with activities is obtained

1. Start from the land cover of 2100 without the project (LULC_BaU).
2. In every pixel of the portfolio, put the class of the activity: forest for conservation, shrubland, forest or sparse vegetation for restoration.
3. Give each pixel the CN of its new class and its soil group (CN.csv).
4. Average over the basin.

Because the baseline is the future without the project, conserving forest that would be lost gives a benefit; with today's land cover it would give nothing. See the decision in [Land cover](wiki:data-land-cover).

## Worked example

The rain series of the [AP1 example](wiki:ap1), on a basin of {{cr_runoff.area_ha}} ha. Conservation lowers the basin CN from {{cr_runoff.cn_without}} to {{cr_runoff.cn_with}}:

- Mean annual runoff volume without activities: {{cr_runoff.volume_without}} m³
- With activities: {{cr_runoff.volume_with}} m³

```equation
\mathrm{VWB} = {{cr_runoff.volume_without}} - {{cr_runoff.volume_with}} = \mathbf{ {{cr_runoff.result}} }\ \text{m}^3/\text{yr}
```

## Assumptions

- The assumptions of [AP1](wiki:ap1) apply: composite CN, one precipitation series for the basin, fixed CNs.
- **The class of the activity is reached at once.** A restored pixel takes the CN of its new class from the first day.
- **The portfolio follows a priority**, not the actual project map: wetter pixels with lower evapotranspiration and higher CN first.

## References

- [Appendix A-1. Curve Number Method](appendix:cr_runoff), VWBA guide.
- Li, X. et al. (2017). A new global land-use and land-cover change product at a 1-km resolution for 2010 to 2100 based on human–environment interactions. Annals of the American Association of Geographers, 107(5), 1040–1059. [Article](https://doi.org/10.1080/24694452.2017.1303357)
- Ray, D. K., Duckles, J. M., & Pijanowski, B. C. (2010). The impact of future land use scenarios on runoff volumes in the Muskegon River Watershed. Environmental Management, 46, 351–366. [Article](https://link.springer.com/article/10.1007/s00267-010-9533-z)
- Jaafar, H. H., Ahmad, F. A., & El Beyrouthy, N. (2019). GCN250, new global gridded curve numbers for hydrologic modeling and design. Scientific Data, 6, 145. [Article](https://www.nature.com/articles/s41597-019-0155-x)
