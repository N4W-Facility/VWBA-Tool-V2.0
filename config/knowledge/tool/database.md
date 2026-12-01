# Global database: layers and data sources

_From DataBase.xlsx, sheet DataBase. Describes the layers the app clips for each basin._

| DataBase | Unit | Range | Scale factor | Description | Source |
|---|---|---|---|---|---|
| BD | kg/m³ | 0 - inf | 1 | Bulk density |  |
| Bio | - | 1 - 100 | 1 | Areas by importance for biodiversity |  |
| CC | m³/m³ | 0 - 1 | 100 | Field capacity |  |
| CN | Dimensionaless | 0 - 100 | 1 | Curve number |  |
| DEM | m.a.s.l | 0 - inf | 1 | Digital elevation Model |  |
| ETP | mm | 0 - inf | 1 | Potential evapotranspiration |  |
| FlowAcc | Dimensionaless | 1 - inf | 1 | Flow accumulation |  |
| FlowDir | Dimensionaless | [1, 2, 4, 8, 16, 32, 64, 128] | 1 | Flow direction |  |
| Ks | m/d | [0 - inf] | 1000 | Recharge rate - Saturation hydraulic conductivity |  |
| Lakes |  |  |  |  |  |
| LULC |  |  |  | Land use/Land cover |  |
| P | mm |  |  | Precipitation |  |
| People |  |  |  |  |  |
| PMP | % |  |  | Permanent wilting point |  |
| Rivers |  |  |  |  |  |
| SG |  |  |  | Soil group |  |
| Smax | m³/m³ |  | 100 | Saturated water content |  |
| SOC | ton/ha |  |  | Soil organic carbon |  |
| Soil_Depth | mm |  |  | Soil depth |  |
| Stream |  |  |  |  |  |

## Precipitation

CPC Global Unified Gauge-Based Analysis of Daily Precipitation Temporal Coverage: Daily 1979/01/01 to 2024/05/28. Some dates are missing at the source. Long Term Means of daily, monthly for years 1981 to 2010. Spatial Coverage:  .5 degree latitude x .5 degree longitude global grid (720x360). 89.5N - 89.5S, 0.25E - 359.75E. Update Schedule: Daily Dataset Format and Size: CF metadata standard, NetCDF4 format. Missing Data: Missing data is flagged with a value of -9.96921e+36f.

https://psl.noaa.gov/data/gridded/data.cpc.globalprecip.html

Sun, Q., Miao, C., Duan, Q., Ashouri, H., Sorooshian, S., & Hsu, K. L. (2018). A review of global precipitation data sets: Data sources, estimation, and intercomparisons. Reviews of Geophysics, 56(1), 79-107. https://agupubs.onlinelibrary.wiley.com/doi/10.1002/2017RG000574

## Land Use -Land Cover

Global land-use and land cover change (LUCC) data, including 4 scenarios based on the Inter-governmental Panel on Climate Change (IPCC) Special Report on Emission Scenarios (SRES), is produced by an innovative approach to simulate global LUCC according to the processes of human-environment interactions. In this case, I select scenario A2 for the year 2100.

http://geosimulation.cn/GlobalLUCCProduct.html

Li, X., Chen, G., Liu, X., Liang, X., Wang, S., Chen, Y., Pei, F., & Xu, X. (2017). A New Global Land-Use and Land-Cover Change Product at a 1-km Resolution for 2010 to 2100 Based on Human–Environment Interactions. Annals of the American Association of Geographers, 107(5), 1040–1059. https://doi.org/10.1080/24694452.2017.1303357

## Areas by importance for biodiversity

To meet the ambitious objectives of biodiversity and climate conventions, countries and the international community require clarity on how these objectives can be operationalized spatially, and multiple targets be pursued concurrently1. To support governments and political conventions, spatial guidance is needed to identify which areas should be managed for conservation to generate the greatest synergies between biodiversity and nature’s contribution to people (NCP). Here we present results from a joint optimization that maximizes improvements in species conservation status, carbon retention and water provisioning and rank terrestrial conservation priorities globally. We found that, selecting the top-ranked 30% (respectively 50%) of areas would conserve 62.4% (86.8%) of the estimated total carbon stock and 67.8% (90.7%) of all clean water provisioning, in addition to improving the conservation status for 69.7% (83.8%) of all species considered. If priority was given to biodiversity only, managing 30% of optimally located land area for conservation may be sufficient to improve the conservation status of 86.3% of plant and vertebrate species on Earth. Our results provide a global baseline on where land could be managed for conservation. We discuss how such a spatial prioritisation framework can support the implementation of the biodiversity and climate conventions.

https://zenodo.org/records/5006332

Jung, M., Arnell, A., De Lamo, X., García-Rangel, S., Lewis, M., Mark, J., ... & Visconti, P. (2021). Areas of global importance for conserving terrestrial biodiversity, carbon and water. Nature Ecology & Evolution, 5(11), 1499-1509.. https://www.nature.com/articles/s41559-021-01528-7

## DEM

The core data products of HydroSHEDS v1 are derived primarily from the SRTM (Shuttle Radar Topography Mission) digital elevation model at a resolution of 3 arc-seconds (~90 meters at the equator), with some custom-modifications. As no SRTM data exist for regions above 60° northern latitude, the core products of HydroSHEDS v1 in this region are based on the coarser and lower-quality HYDRO1k elevation model (1-km resolution) and are unavailable at the highest (3 arc-second) resolution.  The core data products of HydroSHEDS v1 are:  A void-filled digital elevation model underpinning HydroSHEDS v1 (DEM) A hydrologically conditioned version of the digital elevation model (CON) A drainage direction map derived from the conditioned elevation data (DIR) A flow accumulation map derived from the flow direction map, either as number of upstream grid cells (ACC) or as upstream area (ACA)

https://www.hydrosheds.org/products/hydrosheds

HydroSHEDS. https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf

## Potential Evapotranspiration

The data are a long-term (1980-present), daily reanalysis of reference evapotranspiration, covering the globe at a spatial resolution of 0.625° Longitude x 0.5° Latitude. Reference evapotranspiration is a measure of evaporative demand, or the "thirst of the atmosphere", basically how much moisture from the surface could evaporate into overpassing air, assuming (i) that enough water is available to evaporate and (ii) the surface is covered with a specific reference crop that completely shades the ground (some other conditions also apply). For this dataset, reference evapotranspiration is derived from the daily implementation of the Penman-Monteith reference evapotranspiration equation (Monteith, 1965) as codified in the FAO-56 report (FAO, 1998), which is the international standard for reference evapotranspiration estimation. The equation is driven by data from the Modern-Era Retrospective analysis for Research and Applications, Version 2 (MERRA-2; Gelaro et al., 2017). The MERRA-2 input data are at a spatial resolution of 0.5 deg lat x 0.625 deg long; the reference evapotranspiration output data are at the same spatial resolution. There are two outputs, one for each reference crop: ETos is the reference evapotranspiration from a short crop (0.12-m grass); ETrs is the reference evapotranspiration from a long-crop (0.5-m alfalfa).

https://www.sciencebase.gov/catalog/item/6515cb7ad34e469cabfcdccd

Hobbins, M., Jansma, T., Sarmiento, D. P., McNally, A., Magadzire, T., Jayanthi, H., ... & Dewes, C. F. (2023). A global long-term daily reanalysis of reference evapotranspiration for drought and food-security monitoring. Scientific Data, 10(1), 746.. https://www.nature.com/articles/s41597-023-02648-4

## Textural Distribution - Soil Depth

SoilGrids provides global predictions for standard numeric soil properties (organic carbon, bulk density, Cation Exchange Capacity (CEC), pH, soil texture fractions and coarse fragments) at seven standard depths (0, 5, 15, 30, 60, 100 and 200 cm), in addition to predictions of depth to bedrock and distribution of soil classes based on the World Reference Base (WRB) and USDA classification systems (ca. 280 raster layers in total). Predictions were based on ca. 150,000 soil profiles used for training and a stack of 158 remote sensing-based soil covariates (primarily derived from MODIS land products, SRTM DEM derivatives, climatic images and global landform and lithology maps), which were used to fit an ensemble of machine learning methods—random forest and gradient boosting and/or multinomial logistic regression—as implemented in the R packages ranger, xgboost, nnet and caret.

https://files.isric.org/soilgrids/latest/data/

Hengl, T., Mendes de Jesus, J., Heuvelink, G. B. M., Ruiperez Gonzalez, M., Kilibarda, M., Blagotić, A., Shangguan, W., Wright, M. N., Geng, X., Bauer-Marschallinger, B., Guevara, M. A., Vargas, R., MacMillan, R. A., Batjes, N. H., Leenaars, J. G. B., Ribeiro, E., Wheeler, I., Mantel, S., & Kempen, B. (2017). SoilGrids250m: Global gridded soil information based on machine learning. PLOS ONE, 12(2), e0169748. https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0169748

## Rivers

HydroRIVERS represents a vectorized line network of all global rivers that have a catchment area of at least 10 km² or an average river flow of at least 0.1 m³/sec, or both. HydroRIVERS has been extracted from the gridded HydroSHEDS core layers at 15 arc-second resolution. The global coverage of HydroRIVERS encompasses 8.5 million individual river reaches with an average length of 4.2 km, representing a total of 35.9 million km of rivers globally. HydroRIVERS only includes a limited amount of (mostly geometric) attribute information, such as the river reach length, the distance from upstream headwaters and ocean outlet, the river order, and an estimate of long-term average discharge. Every river reach is also co-registered to the sub-basin of the HydroBASINS database in which it resides (via a shared ID).

https://www.hydrosheds.org/products/hydrorivers

HydroRIVERS. Global river network delineation derived from HydroSHEDS data at 15 arc-second resolution. https://data.hydrosheds.org/file/technical-documentation/HydroRIVERS_TechDoc_v10.pdf.

## Soil Groups

This dataset - HYSOGs250m - represents a globally consistent, gridded dataset of hydrologic soil groups (HSGs) with a geographical resolution of 1/480 decimal degrees, corresponding to a projected resolution of approximately 250-m. These data were developed to support USDA-based curve-number runoff modeling at regional and continental scales. Classification of HSGs was derived from soil texture classes and depth to bedrock provided by the Food and Agriculture Organization soilGrids250m system.

https://daac.ornl.gov/cgi-bin/dsviewer.pl?ds_id=1566

Ross, C. W., Prihodko, L., Anchang, J., Kumar, S., Ji, W., & Hanan, N. P. (2018). HYSOGs250m, global gridded hydrologic soil groups for curve-number-based runoff modeling. Scientific Data, 5(1), 180091. https://doi.org/10.1038/sdata.2018.91

## Population

The Gridded Population of the World, Version 4 (GPWv4): Population Density, Revision 11 consists of estimates of human population density (number of persons per square kilometer) based on counts consistent with national censuses and population registers, for the years 2000, 2005, 2010, 2015, and 2020. A proportional allocation gridding algorithm, utilizing approximately 13.5 million national and sub-national administrative units, was used to assign population counts to 30 arc-second grid cells. The population density rasters were created by dividing the population count raster for a given target year by the land area raster. The data files were produced as global rasters at 30 arc-second (~1 km at the equator) resolution. To enable faster global processing, and in support of research communities, the 30 arc-second count data were aggregated to 2.5 arc-minute, 15 arc-minute, 30 arc-minute and 1 degree resolutions to produce density rasters at these resolutions.

https://sedac.ciesin.columbia.edu/data/set/gpw-v4-population-density-rev11

Center for International Earth Science Information Network - CIESIN - Columbia University. 2018. Gridded Population of the World, Version 4 (GPWv4): Population Density, Revision 11. Palisades, New York: NASA Socioeconomic Data and Applications Center (SEDAC). https://doi.org/10.7927/H49C6VHW

## The Global Lakes and Wetlands Database (GLWD)

The Global Lakes and Wetlands Database (GLWD) version 2 provides a comprehensive and seamless global map of inland surface waters distinguished into 33 waterbody and wetland types. GLWD v2 was developed by harmonizing the best available ground- and satellite-based data sources and has been designed to represent the maximum non-overlapping extents of aquatic ecosystems over the broad contemporary period of 1990-2020.  GLWD v2 represents a total of 18.2 million km2 of wetlands at a grid cell resolution of 15 arc-seconds (approximately 500 m at the equator). The data consists of a map of the dominant waterbody or wetland type in each grid cell, as well as 33 individual class layers which represent the sub-cell fraction of each specific class within each grid cell.

https://www.hydrosheds.org/products/glwd

Global Lakes and Wetlands Database (GLWD). A global harmonized database of the extent of lakes, rivers, and wetlands at 15 arc-second resolution. https://data.hydrosheds.org/file/technical-documentation/GLWD_TechDoc_v2_delta.pdf.
