# Soil

The soil layers start from SoilGrids250m (Hengl et al. 2017), which predicts sand, silt and clay fractions, bulk density, organic carbon and depth to bedrock from about 150,000 soil profiles and machine learning.

## Field capacity and wilting point (CC, PMP)

Computed from the sand, silt and clay percentages with the equations of Bodman & Mahmud (1932):

```equation
\mathrm{FC} &= 0.023\,\%\text{Sand} + 0.25\,\%\text{Silt} + 0.61\,\%\text{Clay} && [\%]
\mathrm{PWP} &= 0.001\,\%\text{Sand} + 0.12\,\%\text{Silt} + 0.57\,\%\text{Clay} && [\%]
```

## Saturated water content (Smax)

Each USDA texture class takes a value from the measurements of Rudiyanto et al. (2021):

| Texture | Mean θs | SD | θs used |
|---|---|---|---|
| Clay | 0.513 | 0.084 | 0.597 |
| Clay loam | 0.556 | 0.122 | 0.678 |
| Loam | 0.495 | 0.094 | 0.589 |
| Loamy sand | 0.396 | 0.067 | 0.463 |
| Sand | 0.388 | 0.044 | 0.432 |
| Sandy clay | 0.498 | 0.129 | 0.627 |
| Sandy clay loam | 0.483 | 0.173 | 0.656 |
| Sandy loam | 0.414 | 0.049 | 0.463 |
| Silt | 0.405 | 0.040 | 0.445 |
| Silt loam | 0.417 | 0.051 | 0.468 |
| Silty clay | 0.483 | 0.113 | 0.596 |
| Silty clay loam | 0.543 | 0.106 | 0.649 |

Decisions:

- **θs used = mean + one standard deviation** of the measurements of each class.
- **Sandy clay** has no measurements: its mean and SD are the average of clay and sandy clay loam, the closest classes.

## Saturated hydraulic conductivity (Ks)

```equation
K_s &= 10^{\,2.039 - 0.00874\,\%\text{Silt} - 0.00723\,\%\text{Clay}} && [\text{cm/d}] \quad \text{(Ottoni et al. 2019)}
```

> Decision: Ks was first taken per texture class as the mean of the median of Rudiyanto et al. (2021) and the mean of SoilKsatDB (Gupta et al. 2021). For some classes those values were too high (for example 4.4 m/d for sandy clay loam), so the pedotransfer function of Ottoni et al. (2019) was chosen instead. It was fitted with temperate and tropical soils. The Ks layer of the database is computed pixel by pixel with this function, from the silt and clay of SoilGrids; the earlier version by texture class is kept apart (folder Ks_Old) and is not used.

## Bulk density (BD)

Each texture class takes the moist bulk density of the USDA general guide: from 1,350 kg/m³ (clay) to 1,650 kg/m³ (sand). Silt has no value in the guide; it takes 1,500 kg/m³, the average of the closest classes.

## Soil depth

Depth to bedrock of SoilGrids250m. When the basin is clipped, the depth is **limited to 500 mm**, as in the original tool, so the soil water of the methods is that of the first half metre.

## Soil organic carbon (SOC)

Each land cover class takes a stock of soil organic carbon (column SOC of CN.csv, ton C/ha). The values are those of Liu et al. (2022), rounded to integers:

| Class | SOC (ton C/ha) |
|---|---|
| Forest | 125 |
| Grassland | 88 |
| Agriculture | 97 |
| Urban | 34 |
| Bare areas | 16 |
| Shrublands | 101 |
| Sparse vegetation | 113 |
| Ice, water | 0 |

- **Sparse vegetation** is not in Liu et al. (2022): it is the mean of forest and shrublands.
- The SOC map gives tons per pixel: the stock per hectare times the area of each class measured on a UTM grid, so the area of a pixel is correct at any latitude.

> Note: Liu et al. (2022) measured a tropical island (Hainan, China). The tool applies these stocks worldwide. Because practices raise the stock by a percentage, the carbon benefit is proportional to these values: in other climates the real stock, and so the benefit, may differ.

## References

- Bodman, G. B., & Mahmud, A. J. (1932). The use of the moisture equivalent in the textural classification of soils. Soil Science, 33(5), 363–374. [Article](https://journals.lww.com/soilsci/citation/1932/05000/the_use_of_the_moisture_equivalent_in_the_textural.3.aspx)
- Gupta, S., Hengl, T., Lehmann, P., Bonetti, S., & Or, D. (2021). SoilKsatDB: global database of soil saturated hydraulic conductivity measurements for geoscience applications. Earth System Science Data, 13, 1593–1612. [Article](https://essd.copernicus.org/articles/13/1593/2021/)
- Hengl, T. et al. (2017). SoilGrids250m: Global gridded soil information based on machine learning. PLOS ONE, 12(2), e0169748. [Article](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0169748)
- Liu, Q., Yang, D., Cao, L., & Anderson, B. (2022). Assessment and prediction of carbon storage based on land use/land cover dynamics in the tropics: a case study of Hainan Island, China. Land, 11(2), 244. [Article](https://doi.org/10.3390/land11020244)
- Ottoni, M. V., Ottoni Filho, T. B., Lopes-Assad, M. L. R., & Rotunno Filho, O. C. (2019). Pedotransfer functions for saturated hydraulic conductivity using a database with temperate and tropical climate soils. Journal of Hydrology, 575, 1345–1358. [Article](https://www.sciencedirect.com/science/article/pii/S0022169419304950)
- Rudiyanto, Minasny, B., Chaney, N. W., Maggi, F., Giap, S. G. E., Shah, R. M., Fiantis, D., & Setiawan, B. I. (2021). Pedotransfer functions for estimating soil hydraulic properties from saturation to dryness. Geoderma, 403, 115194. [Article](https://www.sciencedirect.com/science/article/pii/S0016706121002743)
- USDA NRCS. General guide for estimating moist bulk density. [Guide](https://www.nrcs.usda.gov/wps/portal/nrcs/detail/soils/survey/office/ssr10/tr/?cid=nrcs144p2_074844)
