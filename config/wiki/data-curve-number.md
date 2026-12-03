# Curve Number

The Curve Number (CN) map of the project gives, for each pixel, how much of a storm becomes surface runoff (SCS method). It is used by [AP1](wiki:ap1) and by the conservation and restoration methods.

## How the map is built

```flow
Land cover :: LULC_BaU, the business-as-usual land cover (Li et al. 2017, scenario A2, year 2100). See [Land cover](wiki:data-land-cover).
Soil group :: SG, hydrologic soil group A to D (HYSOGs250m, Ross et al. 2018).
Table :: CN.csv gives the CN of each land cover class and soil group.
CN map :: Each pixel takes the CN of its class and group. The methods use the mean over the basin.
```

## Curve Number table (CN.csv)

Each pixel takes the CN of its land cover class and its hydrologic soil group:

| Class | A | B | C | D | Source |
|---|---|---|---|---|---|
| Ice | 100 | 100 | 100 | 100 | Jaafar et al. (2019), water |
| Water | 100 | 100 | 100 | 100 | Jaafar et al. (2019), water |
| Forest | 30 | 55 | 70 | 77 | Ray et al. (2010) |
| Grassland | 57 | 68 | 75 | 78 | Jaafar et al. (2019), managed grass (rainfed) |
| Agriculture | 67 | 78 | 85 | 89 | Ray et al. (2010) |
| Urban | 87 | 87 | 87 | 87 | Ray et al. (2010) |
| Bare areas | 77 | 86 | 91 | 94 | Ray et al. (2010), barren |
| Shrublands | 55 | 56 | 70 | 77 | Ray et al. (2010), shrub |
| Sparse vegetation | 56 | 62 | 73 | 78 | Estimated |

Decisions behind the table:

- **Ray et al. (2010)** is the base table. It gives the CN of urban, agriculture, shrub, forest and barren land for the four soil groups.
- **Water and ice take CN = 100**, as in Jaafar et al. (2019): all the rain runs off. Ray et al. (2010) give 0 for water, which would mean no runoff at all.
- **Grassland** is not in Ray et al. (2010). It takes the row "managed grass (rainfed)" of Jaafar et al. (2019), which is the average of good hydrologic conditions for cropland. The row "natural grass" (39, 61, 74, 80) was not used.
- **Sparse vegetation** has no published value. It is the mean of grassland and shrublands, rounded: (57 + 55) / 2 = 56 for group A, and so on.

The soil group comes from HYSOGs250m (Ross et al. 2018). It was made for Curve Number modelling: the group of each 250 m cell is derived from the soil texture and the depth to bedrock of SoilGrids250m.

## References

- Jaafar, H. H., Ahmad, F. A., & El Beyrouthy, N. (2019). GCN250, new global gridded curve numbers for hydrologic modeling and design. Scientific Data, 6, 145. [Article](https://www.nature.com/articles/s41597-019-0155-x)
- Li, X. et al. (2017). A new global land-use and land-cover change product at a 1-km resolution for 2010 to 2100 based on human–environment interactions. Annals of the American Association of Geographers, 107(5), 1040–1059. [Article](https://doi.org/10.1080/24694452.2017.1303357)
- Ray, D. K., Duckles, J. M., & Pijanowski, B. C. (2010). The impact of future land use scenarios on runoff volumes in the Muskegon River Watershed. Environmental Management, 46, 351–366. [Article](https://link.springer.com/article/10.1007/s00267-010-9533-z)
- Ross, C. W. et al. (2018). HYSOGs250m, global gridded hydrologic soil groups for curve-number-based runoff modeling. Scientific Data, 5, 180091. [Article](https://doi.org/10.1038/sdata.2018.91)
