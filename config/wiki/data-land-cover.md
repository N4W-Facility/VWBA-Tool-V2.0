# Land cover

Land cover drives three maps of the project, the Curve Number, the soil organic carbon and the canopy storage, and decides where the portfolios are placed. The tool uses two maps: the land cover of today and a business-as-usual future.

## Classes

The land cover maps use 9 classes: 0 ice, 1 water, 2 forest, 3 grassland, 4 agriculture, 5 urban, 6 bare areas, 7 shrublands and 8 sparse vegetation.

## Two land cover maps

| Map | Product | Resolution | Year | Role |
|---|---|---|---|---|
| LULC | ESA CCI Land Cover, reclassified to the 9 classes | 300 m | 2015 | Current land cover |
| LULC_BaU | Li et al. (2017), scenario A2 of the IPCC SRES | 1 km, resampled to the 300 m grid | 2100 | Business as usual: the future without the project |

Li et al. (2017) simulate land-use change from 2010 to 2100 driven by human–environment interactions. Scenario A2 describes a world of high population growth and regionally oriented economic development.

## Which map each part of the tool uses

| Part of the tool | Map | Why |
|---|---|---|
| Land cover figures of the basin | LULC | Describe the basin today |
| Agricultural portfolio | LULC and LULC_BaU | Only pixels that are agriculture **today and in 2100**, so the practices are applied where farming continues |
| Conservation and restoration portfolio | LULC and LULC_BaU | Five steps, see below |
| Curve Number map (without activities) | LULC_BaU | The benefit is measured against the future without the project |
| Curve Number with conservation | LULC_BaU + portfolio | The portfolio classes replace the 2100 classes in the portfolio pixels |
| Soil organic carbon map | LULC | Stock of today |
| Canopy storage map | LULC | Interception of today |
| Forest area for the evapotranspiration of Zhang et al. (2001) | LULC | Forest of today |

> Decision: runoff uses the **future without the project** as baseline. For conservation this is what gives a benefit: if the baseline were today's land cover, protecting forest that still exists would change nothing. For agricultural practices the choice matters little, because their pixels are agriculture in both maps.

> Limitation of the data: soil carbon, canopy storage and forest area come from today's land cover and the database has no version with the activity, so they are the same in both scenarios. In the seasonal recharge method, for example, the Curve Number compares 2100 without and with conservation, while the canopy storage series does not change.

## Conservation and restoration portfolio

The tool fills the area you choose step by step until it is used up. Within each step, pixels are ranked by the mean of three scaled criteria, each weighing one third: more precipitation, less evapotranspiration and a higher Curve Number come first.

| Step | Activity | Candidate pixels (today) | Class with the activity |
|---|---|---|---|
| 1 | Conservation | Forest today that is not forest in 2100 (forest that would be lost) | Forest |
| 2 | Restoration | Sparse vegetation | Shrublands; forest where the 2100 map has forest |
| 3 | Restoration | Shrublands | Forest |
| 4 | Restoration | Bare areas | Sparse vegetation; forest or shrublands where the 2100 map has them |
| 5 | Restoration | Grassland | Shrublands; forest where the 2100 map has forest |

Each restoration step raises the cover one level.

> Correction: the original tool took in step 1 every pixel that is forest in only one of the two maps. That also included pixels that are not forest today but become forest by 2100: they kept the class of the baseline, gave no benefit and used area of the portfolio. The tool now takes only forest of today that is lost by 2100. When the 2100 map already has a better cover, the pixel takes that cover: the change would happen anyway, so it adds no benefit (additionality), but the pixel still uses area of the portfolio.

## Canopy storage (CS)

The share of rainfall that the canopy holds depends on the leaf area index (LAI). The table CN.csv gives one value per land cover class (column CS, % of rainfall). It is built in three steps:

```equation
\mathrm{LAI} &= 3\,K_c
\mathrm{CS} &= \operatorname{round}\left( 20.5 \left( 1 - e^{-0.6\,\mathrm{LAI}} \right)^{1.2} \right) && [\%\ \text{of rainfall}]
```

$K_c$ is the crop coefficient of the class (InVEST data sources, FAO-56). $\mathrm{LAI} = 3\,K_c$ inverts the relation of Allen et al. (1998), $K_c = \mathrm{LAI}/3$ when $\mathrm{LAI} \le 3$.

| Class | Kc | LAI | CS (%) |
|---|---|---|---|
| Forest | 1.25 | 3.75 | 18 |
| Grassland | 0.70 | 2.10 | 14 |
| Agriculture | 0.88 | 2.64 | 16 |
| Shrublands | 0.83 | 2.49 | 15 |
| Sparse vegetation | 0.48 | 1.44 | 11 |
| Bare areas | 0.15 | 0.45 | 4 |
| Ice, water, urban | 0 | 0 | 0 |

Decisions behind the table:

- **Forest Kc** is the mean of three forest types: (1.42 + 1 + 1.33) / 3 = 1.25. **Agriculture Kc** is the mean of nine crops: 0.88.
- **The logistic curve** follows the shape used by AquaCrop and SWAT (storage grows with LAI and levels off). Its constants were adjusted so that it tops out near **18 % for LAI above 3**, the value that Zhong et al. (2022) report for forests, and gives about 11 % for open vegetation, close to their 11.27 % for savannas. Zhong et al. (2022) also summarize comparable figures from other global studies, and Zhang et al. (2022) review interception by species.

## References

- Allen, R. G., Pereira, L. S., Raes, D., & Smith, M. (1998). Crop evapotranspiration: guidelines for computing crop water requirements. FAO Irrigation and Drainage Paper 56. [Chapter 6](http://www.fao.org/3/x0490e/x0490e0b.htm)
- ESA (2017). Land Cover CCI Product User Guide, version 2.0. European Space Agency Climate Change Initiative. [Guide](https://maps.elie.ucl.ac.be/CCI/viewer/download/ESACCI-LC-Ph2-PUGv2_2.0.pdf)
- InVEST User Guide, data sources: crop coefficient Kc. [Guide](http://releases.naturalcapitalproject.org/invest-userguide/latest/en/data_sources.html#kc)
- Li, X. et al. (2017). A new global land-use and land-cover change product at a 1-km resolution for 2010 to 2100 based on human–environment interactions. Annals of the American Association of Geographers, 107(5), 1040–1059. [Article](https://doi.org/10.1080/24694452.2017.1303357)
- Zhang, L., Dawes, W. R., & Walker, G. R. (2001). Response of mean annual evapotranspiration to vegetation changes at catchment scale. Water Resources Research, 37(3), 701–708. [Article](https://agupubs.onlinelibrary.wiley.com/doi/pdf/10.1029/2000WR900325)
- Zhang, Q., Lv, X., Yu, X., Ni, Y., Ma, L., & Liu, Z. (2022). Species and spatial differences in vegetation rainfall interception capacity: a synthesis and meta-analysis in China. Catena, 213, 106223. [Article](https://doi.org/10.1016/j.catena.2022.106223)
- Zhong, F. et al. (2022). Revisiting large-scale interception patterns constrained by a synthesis of global experimental data. Hydrology and Earth System Sciences, 26, 5647–5667. [Article](https://hess.copernicus.org/articles/26/5647/2022/)
