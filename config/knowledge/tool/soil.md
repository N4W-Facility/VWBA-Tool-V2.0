# Soil parameters

_From DataBase.xlsx, sheet Params_Soil. Values the database uses for each soil texture._

## Saturated Water Content (θs)

| Soil Type | Mean (θs) | SD (θs) | Median (θs) | Min (θs) | Max (θs) | N (θs) | θs Final |
|---|---|---|---|---|---|---|---|
| Clay | 0.513 | 0.084 | 0.521 | 0.336 | 0.65 | 10 | 0.597 |
| Clay loam | 0.556 | 0.122 | 0.536 | 0.399 | 0.7 | 6 | 0.678 |
| Loam | 0.495 | 0.094 | 0.491 | 0.323 | 0.671 | 41 | 0.589 |
| Loamy sand | 0.396 | 0.067 | 0.376 | 0.303 | 0.538 | 17 | 0.463 |
| Sand | 0.388 | 0.044 | 0.376 | 0.302 | 0.481 | 19 | 0.432 |
| Sandy Clay (*) | 0.498 | 0.1285 | 0.502 | 0.348 | 0.6275 | Calculated | 0.6265 |
| Sandy clay loam | 0.483 | 0.173 | 0.483 | 0.36 | 0.605 | 2 | 0.656 |
| Sandy loam | 0.414 | 0.049 | 0.414 | 0.35 | 0.502 | 29 | 0.463 |
| Silt | 0.405 | 0.04 | 0.406 | 0.365 | 0.444 | 3 | 0.445 |
| Silt loam | 0.417 | 0.051 | 0.405 | 0.313 | 0.584 | 70 | 0.468 |
| Silty clay | 0.483 | 0.113 | 0.457 | 0.348 | 0.64 | 7 | 0.596 |
| Silty clay loam | 0.543 | 0.106 | 0.569 | 0.351 | 0.692 | 11 | 0.649 |

(*) Estimated as the average of the values of the closest textural groups.

Rudiyanto, Minasny, B., Chaney, N. W., Maggi, F., Giap, S. G. E., Shah, R. M., Fiantis, D., & Setiawan, B. I. (2021). Pedotransfer functions for estimating soil hydraulic properties from saturation to dryness. Geoderma, 403, 115194. https://www.sciencedirect.com/science/article/pii/S0016706121002743

## Saturation hydraulic conductivity (Ks)

| Texture Classes | Rudiyanto et al (2021) |  |  |  |  | Gupta et al (2020) | Ks (m/d) |
|---|---|---|---|---|---|---|---|
|  | Mean (cm/d) | SD (cm/d) | Median (cm/d) | Min (cm/d) | Max (cm/d) | Mean (cm/d) |  |
| Clay | 828 | 1715 | 13.7 | 0.1 | 4834 | 42.2 | 0.2795 |
| Clay Loam | 492.4 | 854.5 | 171.7 | 1.97 | 2211 | 127.4 | 1.496 |
| Loam | 447.2 | 1019 | 40.88 | 1 | 5000 | 45.6 | 0.4324 |
| Loamy Sand | 682.9 | 1349 | 82.55 | 8.159 | 5000 | 192.5 | 1.375 |
| Sand | 2165 | 2315 | 669.8 | 7.766 | 5000 | 486.4 | 5.781 |
| Sandy Clay | 0 | 0 | 0 | 0 | 0 | 72.4 | 0.724 |
| Sandy Clay Loam | 741.4 | 1047 | 741.4 | 1 | 1482 | 146.3 | 4.438 |
| Sandy Loam | 183 | 418 | 29.78 | 1 | 2903 | 74.57 | 0.5218 |
| Silt | 48.8 | 46.26 | 36.41 | 10 | 100 | 32.5 | 0.3446 |
| Silt Loam | 125.6 | 621.6 | 9.194 | 0.255 | 5000 | 58.7 | 0.3395 |
| Silty Clay | 139.6 | 226.7 | 37.73 | 1.895 | 621 | 43.3 | 0.4051 |
| Silty Clay Loam | 4.228 | 5.293 | 2.325 | 0.177 | 16.16 | 143.3 | 0.7281 |

Note: Initially the values presented in the table above were considered, however, for some soil groups the values were found to be too high. For this reason, it was preferred to opt for a Pedotransfer function for the saturation hydraulic conductivity (cm/d) reported by Ottoni et al. (2019).

Rudiyanto, Minasny, B., Chaney, N. W., Maggi, F., Giap, S. G. E., Shah, R. M., Fiantis, D., & Setiawan, B. I. (2021). Pedotransfer functions for estimating soil hydraulic properties from saturation to dryness. Geoderma, 403, 115194. https://www.sciencedirect.com/science/article/pii/S0016706121002743

Gupta, S., Hengl, T., Lehmann, P., Bonetti, S., & Or, D. (2020). SoilKsatDB: global soil saturated hydraulic conductivity measurements for geoscience applications. Earth System Science Data Discussions, 2020, 1-26.A20:L37. https://essd.copernicus.org/articles/13/1593/2021/

Ottoni, M. V., Ottoni Filho, T. B., Lopes-Assad, M. L. R., & Rotunno Filho, O. C. (2019). Pedotransfer functions for saturated hydraulic conductivity using a database with temperate and tropical climate soils. Journal of Hydrology, 575, 1345-1358. https://www.sciencedirect.com/science/article/pii/S0022169419304950

## Soil Organic Carbon (SOC)

| lucode | LULC | SOC (ton/ha) |
|---|---|---|
| 0 | Ice | 0 |
| 1 | Water | 0 |
| 2 | Forest | 125.4 |
| 3 | Grassland | 87.76 |
| 4 | Agriculture | 96.61 |
| 5 | Urban | 34.4 |
| 6 | Bare Areas | 15.88 |
| 7 | Shrublands | 101.3 |
| 8 | Sparse Vegetation | 113.4 |

Liu, Q., Yang, D., Cao, L., & Anderson, B. (2022). Assessment and prediction of carbon storage based on land use/land cover dynamics in the tropics: a case study of hainan island, China. Land, 11(2), 244. https://doi.org/10.3390/land11020244

## Bulk Density Soil (kg/m3)

| Soil Type | Bulk Density (g/cm3) | Bulk Density (kg/m3) |
|---|---|---|
| Clay | 1.35 | 1350 |
| Clay loam | 1.45 | 1450 |
| Loam | 1.5 | 1500 |
| Loamy sand | 1.6 | 1600 |
| Sand | 1.65 | 1650 |
| Sandy Clay | 1.4 | 1400 |
| Sandy clay loam | 1.5 | 1500 |
| Sandy loam | 1.55 | 1550 |
| Silt (*) | 1.5 | 1500 |
| Silt loam | 1.5 | 1500 |
| Silty clay | 1.45 | 1450 |
| Silty clay loam | 1.5 | 1500 |

USDA General Guide for Estimating Moist Bulk Density. Available online: https://www.nrcs.usda.gov/wps/ portal/nrcs/detail/soils/survey/office/ssr10/tr/?cid=nrcs144p2_074844 (accessed on 14 September 2018)

Zeri, M., S. Alvalá, R. C., Carneiro, R., Cunha-Zeri, G., Costa, J. M., Rossato Spatafora, L., ... & Marengo, J. (2018). Tools for communicating agricultural drought over the Brazilian Semiarid using the soil moisture index. Water, 10(10), 1421. https://www.mdpi.com/2073-4441/10/10/1421

(*) Estimated as the average of the values of the closest textural groups.

## Field Water Capacity (m3/m3)

Bodman, G. B., & Mahmud, A. J. (1932). The use of the moisture equivalent in the textural classification of soils. Soil Science, 33(5), 363-374. https://journals.lww.com/soilsci/citation/1932/05000/the_use_of_the_moisture_equivalent_in_the_textural.3.aspx

## Permanent Wilting Point (m3/m3)

Bodman, G. B., & Mahmud, A. J. (1932). The use of the moisture equivalent in the textural classification of soils. Soil Science, 33(5), 363-374. https://journals.lww.com/soilsci/citation/1932/05000/the_use_of_the_moisture_equivalent_in_the_textural.3.aspx
