# Land cover parameters

_From DataBase.xlsx, sheet Params_LULC. Values the database uses for each land cover class (lucode)._

## Curve Number (CN)

| lucode | LULC | A | B | C | D | Source |
|---|---|---|---|---|---|---|
| 0 | Ice | 100 | 100 | 100 | 100 | Jaafar et al. (2019) |
| 1 | Water | 100 | 100 | 100 | 100 | Jaafar et al. (2019) |
| 2 | Forest | 30 | 55 | 70 | 77 | Ray et al. (2010) |
| 3 | Grassland | 57 | 68 | 75 | 78 | Jaafar et al. (2019) |
| 4 | Agriculture | 67 | 78 | 85 | 89 | Ray et al. (2010) |
| 5 | Urban | 87 | 87 | 87 | 87 | Ray et al. (2010) |
| 6 | Bare Areas | 77 | 86 | 91 | 94 | Ray et al. (2010) |
| 7 | Shrublands | 55 | 56 | 70 | 77 | Ray et al. (2010) |
| 8 | Sparse Vegetation | 56 | 62 | 73 | 78 | Estimated |

## Water Storage Capacity - Smax

The water storage capacity in the canopy by plants is closely related to the leaf area index (LAI). The LAI provides an indirect measure of canopy cover and, therefore, the surface area available for water storage by the canopy. For example, SWAT estimates the maximum water storage capacity in the canopy as a function of LAI values.

Some studies, such as those conducted by Phillips, report the quantities of water stored by the canopy in different types of forests (see attached table). Similarly, authors like Zhong et al. (2022) have carried out global-scale analyses to determine the water storage capacity in the canopy of various plants. These studies found that mixed forests and evergreen broadleaf forests store between 16.58% and 17.56% of precipitation. In contrast, deciduous broadleaf forests store around 11.91%, similar to savanna ecosystems which store 11.27%. The lowest values were found in shrublands, with 4.86%, followed by grasslands and croplands, which store 5.75%.  Zhong et al. (2022) compared their estimates with those of Miralles et al. (2010) for needleleaf forests (16.1%) and deciduous broadleaf forests (12.7%), finding consistent but slightly higher values than for evergreen broadleaf forests (10.4%). Additionally, Zhong et al. (2022) mention that authors like Wang-Erlandsson et al. (2014) also obtained comparable figures, with 18% in evergreen broadleaf forests, 17% in deciduous broadleaf forests, 18%-20% in needleleaf forests, 9% in savannas, and 9%-13% in shrublands (see image).

As mentioned earlier, the water storage capacity in the canopy by plants is closely related to the Leaf Area Index (LAI). Generally, the relationship between LAI and canopy storage is logistic in nature. For example, AquaCrop utilizes the following function:

This is a typical behavior. In the schematic diagram, you can see the water cycle in the forest and the measurements of rainfall interception losses: 1) Meteorological station for measuring gross rainfall (GR); 2) Collection channel for measuring throughfall (Tf); 3) Collection bucket for measuring stemflow (Sf) and 4) Evaporation pan for measuring surface evaporation. Diagram b shows the change in the canopy interception rate with gross rainfall (revised from Zhang et al., 2015), while diagram c illustrates the change in the amount of interception with gross rainfall (Zhang et al., 2022).

Ray, D. K., Duckles, J. M., & Pijanowski, B. C. (2010). The impact of future land use scenarios on runoff volumes in the Muskegon River Watershed. Environmental management, 46, 351-366. https://link.springer.com/article/10.1007/s00267-010-9533-z

Jaafar, H. H., Ahmad, F. A., & El Beyrouthy, N. (2019). GCN250, new global gridded curve numbers for hydrologic modeling and design. Scientific data, 6(1), 145. https://www.nature.com/articles/s41597-019-0155-x

The Kc has a direct relationship with the LAI, therefore, in order not to estimate the LAI for each region, the LAI can be determined according to the Kc, using the following expression

Based on the kc values for different coverages according to the corine land cover classification, it is possible to determine the values for the coverages categories in the following table.

If we consider the values reported by Zhong et al. (2022), forests are the land cover with the highest storage, as well as the highest LAI. Since we assume that the behavior is logistic, we can construct a function between LAI vs. % storage. This function should express a maximum storage value of 18% for a LAI greater than 3.

| lucode | LULC |  | Kc | LAI | CS | 20.5 | 0.6 |
|---|---|---|---|---|---|---|---|
| 0 | Ice |  | 0 | 0 | 0 |  |  |
| 1 | Water |  | 0 | 0 | 0 |  |  |
| 2 | Forest |  | 1.25 | 3.75 | 0.18 |  |  |
| 3 | Grassland |  | 0.7 | 2.1 | 0.14 |  |  |
| 4 | Agriculture |  | 0.88 | 2.64 | 0.16 |  |  |
| 5 | Urban |  | 0 | 0 | 0 |  |  |
| 6 | Bare Areas |  | 0.15 | 0.45 | 0.04 |  |  |
| 7 | Shrublands |  | 0.83 | 2.49 | 0.15 |  |  |
| 8 | Sparse Vegetation |  | 0.48 | 1.44 | 0.11 |  |  |

The adjustment made adjusts values consistent with those reported by Zhong et al. (2022), with about 18% for forests and 11% for pasture (savannas).

## References

Neitsch, S.L., J.G. Arnold, J.R. Kiniry, and J.R. Williams. 2011. “Soil and Water Assessment Tool Theoretical Documentation Version 2009.” Texas Water Resources Institute. https://oaktrust.library.tamu.edu/handle/1969.1/128050

Phillips. Estimation of canopy storage capacity as a funtion of leaf area index for use in modeling rainfall interception. https://www.blackrockforest.org/wp-content/uploads/2021/03/res_pub_phillips_estimation_of_canopy_storage_capacity.pdf

Zhang, Q., Lv, X., Yu, X., Ni, Y., Ma, L., & Liu, Z. (2022). Species and spatial differences in vegetation rainfall interception capacity: A synthesis and meta-analysis in China. Catena, 213, 106223. https://doi.org/10.1016/j.catena.2022.106223

Nielsen, D. C., Miceli‐Garcia, J. J., & Lyon, D. J. (2012). Canopy cover and leaf area index relationships for wheat, triticale, and corn. Agronomy journal, 104(6), 1569-1573. https://acsess.onlinelibrary.wiley.com/doi/abs/10.2134/agronj2012.0107n

Nistor, M. M. (2020). Groundwater vulnerability in the Piedmont region under climate change. Atmosphere, 11(8), 779. https://www.mdpi.com/2073-4433/11/8/779

Zhong, F., Jiang, S., van Dijk, A. I., Ren, L., Schellekens, J., & Miralles, D. G. (2022). Revisiting large-scale interception patterns constrained by a synthesis of global experimental data. Hydrology and Earth System Sciences, 26(21), 5647-5667. https://hess.copernicus.org/articles/26/5647/2022/

http://releases.naturalcapitalproject.org/invest-userguide/latest/en/data_sources.html#kc
