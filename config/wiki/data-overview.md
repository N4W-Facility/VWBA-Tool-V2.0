# Global database: overview

When a project is created, the tool clips a global database to the basin. These pages list every layer and table: what it holds, where it comes from, how it was prepared and which decisions were taken to build it. The methods pages link to the page of each parameter.

- **Coverage:** the whole world, split into 57 regions to read it by parts.
- **Coordinates:** WGS 84 (degrees). Every layer is brought to the grid of the land cover map (about 300 m) when the basin is clipped. A coarser layer gives each pixel the value of the cell it falls in. A finer layer (soil group and soil depth, about 230 m) is aggregated over each pixel: the soil group that covers the largest area, and the soil depth averaged by the area each cell covers, so no cell is dropped. The wetland layer is read on its own grid.
- **Pixel areas:** a pixel in degrees covers less ground the farther it is from the equator (a 300 m pixel at 60° covers half the area of one at the equator). Every area uses the real area of each pixel on the WGS 84 ellipsoid. Quantities that add up (basin area, portfolio area, soil water volume, wetlands) are summed with those areas; intensities (Curve Number, Ks, bulk density, canopy interception) are averaged weighted by them.
- **Documentation of origin:** the file DataBase.xlsx of the tool (sheets DataBase, Params_LULC, Params_Soil and Params_Methods), summarized here.

## From the global layers to the project

```flow
Global layers :: Rasters by region (DEM, land cover, soils, climate…) and daily series of precipitation and evapotranspiration for the whole world (one netCDF file per year).
Clip :: The basin polygon cuts each layer, which is brought to the land cover grid: the cell under each pixel for coarser layers, the class with the largest area or the area-weighted mean for finer ones.
Derived maps :: Curve Number, soil organic carbon and canopy storage are computed pixel by pixel from land cover, soil group and the table CN.csv.
Basin series :: The daily precipitation and evapotranspiration of the basin are the mean of the grid cells over it (P.csv, ETP.csv).
Database buttons :: Each method reads these project files and returns a basin value: an average weighted by the real area of each pixel, a total or a series.
```

## Layers

| Layer | Content | Unit in the file | Source | Details |
|---|---|---|---|---|
| DEM | Elevation | m a.s.l. | HydroSHEDS v1 (SRTM, 3″; HYDRO1k above 60° N) | This page |
| FlowDir, FlowAcc | Flow direction (D8) and flow accumulation, used to delineate the basin | – / cells | HydroSHEDS v1 | This page |
| Rivers | River network | vector | HydroRIVERS (HydroSHEDS, 15″) | This page |
| LULC | Land cover, 9 classes (current, 2015) | class | ESA CCI Land Cover, 300 m, year 2015 | [Land cover](wiki:data-land-cover) |
| LULC_BaU | Land cover, business as usual (future) | class | Li et al. (2017), scenario A2, year 2100 | [Land cover](wiki:data-land-cover) |
| P | Daily precipitation series and mean annual layer | mm | CPC Global Unified Gauge-Based Analysis, NOAA PSL (0.5°) | [Climate](wiki:data-climate) |
| ETP | Daily reference evapotranspiration (ETos, short grass) series and mean annual layer | mm | Hobbins et al. (2023), FAO-56 Penman–Monteith driven by MERRA-2 (0.5° × 0.625°) | [Climate](wiki:data-climate) |
| SG | Hydrologic soil group A, B, C, D | class | HYSOGs250m, Ross et al. (2018) | [Curve Number](wiki:data-curve-number) |
| Soil_Depth | Soil depth (depth to bedrock) | mm | SoilGrids250m, Hengl et al. (2017) | [Soil](wiki:data-soil) |
| CC | Field capacity | % (m³/m³ × 100) | Texture of SoilGrids + Bodman & Mahmud (1932) | [Soil](wiki:data-soil) |
| PMP | Permanent wilting point | % (m³/m³ × 100) | Texture of SoilGrids + Bodman & Mahmud (1932) | [Soil](wiki:data-soil) |
| Smax | Saturated water content | % (m³/m³ × 100) | Texture class of SoilGrids + Rudiyanto et al. (2021) | [Soil](wiki:data-soil) |
| Ks | Saturated hydraulic conductivity | mm/d (m/d × 1000) | Texture of SoilGrids + Ottoni et al. (2019) | [Soil](wiki:data-soil) |
| BD | Bulk density | kg/m³ | Texture class of SoilGrids + USDA guide | [Soil](wiki:data-soil) |
| People | Population density (converted to people per m²) | people/km² | GPWv4 rev. 11, CIESIN (2018) | This page |
| Wetlands | Share of each cell covered by lakes and wetlands | % × 100 | GLWD v2 (Lehner et al. 2025), 15″ | This page |
| Bio | Areas of importance for biodiversity (rank 1–100, 10 km) | – | Jung et al. (2021) | This page |
| MSA | Mean species abundance | – | GLOBIO 4, year 2015 (Schipper et al. 2020) | This page |

## Other layers

These layers are clipped to the basin and used for the basin figures and the TNC metrics, without further processing:

- **DEM, FlowDir, FlowAcc:** HydroSHEDS v1, from SRTM at 3″ (about 90 m); above 60° N, the coarser HYDRO1k. The flow direction is the original D8 grid of HydroSHEDS; the basin is delineated on it.
- **Rivers:** HydroRIVERS, every river with a catchment of at least 10 km² or a mean flow of at least 0.1 m³/s.
- **People:** GPWv4 rev. 11 population density (people/km²), converted to people per m² and summed over the basin on a UTM grid.
- **Wetlands:** lakes and wetlands of GLWD v2 (Lehner et al. 2025) at 15″ (about 500 m). See below.
- **Bio:** areas of global importance for conserving terrestrial biodiversity of Jung et al. (2021), the layer of biodiversity alone (**BiodiversityOnly**), ranked from 1 (highest importance) to 100, on cells of about 10 km.
- **MSA:** mean species abundance of GLOBIO 4 for 2015 (Schipper et al. 2020): the fraction of the original species abundance that remains, from 0 (none) to 1 (intact).

## Lakes and wetlands

The report gives the area of lakes and wetlands in the basin and uses it in the TNC freshwater metrics.

```flow
GLWD v2 :: Area of each of its 33 waterbody and wetland classes in every 15″ cell (hectares).
Selection :: Classes 1 and 4 to 33 are added: freshwater lakes, rivers, streams and every wetland type, including peatlands, mangroves and rice paddies.
Density :: The sum is divided by the real area of the cell: the share of the cell covered (0 to 100 %).
Basin area :: Share × real area of each cell whose centre is inside the basin, added up.
```

- **Classes left out:** saline lakes (2) and reservoirs (3). Dryland (0) is not a wetland.
- **Why a density:** a share does not depend on the size of the cell, so the layer is read on its own 15″ grid, without resampling to the land cover. Each cell counts once.
- **Data:** the layer keeps the share × 100 as an integer (0 to 10,000), so shares of 0.01 % are kept.

> Decision: the class selection is the one of the earlier layer of the database, recovered by comparing it with GLWD v2. The earlier layer kept one cell of every four and capped values at 12.7 ha per cell, so it understated the wetlands about five times; it was rebuilt from GLWD v2 as a density.

## Carbon factors of the report

The report estimates the climate mitigation of the interventions with two files of the database:

- **Countries:** country polygons of **World Administrative Boundaries – Countries and Territories** (World Food Programme, distributed by OpenDataSoft), 256 countries and territories. The author added the fields `ISO` and `Code`: `Code` is the row of each country in the table below.
- **FactorCO2Eq.csv:** factors of Naturebase, the platform of The Nature Conservancy with the mitigation of nature-based activities worldwide. For 205 countries, the mitigation per hectare and year (t CO₂e/ha·yr) of conservation, reforestation, best management practices (BMPs) and removal of invasive species. The report uses the first three.

The factor of the basin is the mean of the countries weighted by the share of the basin in each one. A factor of 0 (no data for that country) is replaced by the global mean of the non-zero factors. The mitigation is that factor × the area of each intervention.

> Countries: the file came without a documented source. It was identified by the fields of the file (iso3, status, color_code, name, continent, region, iso_3166_1, french_short), which are those of the OpenDataSoft dataset.

## References

- Bodman, G. B., & Mahmud, A. J. (1932). The use of the moisture equivalent in the textural classification of soils. Soil Science, 33(5), 363–374. [Article](https://journals.lww.com/soilsci/citation/1932/05000/the_use_of_the_moisture_equivalent_in_the_textural.3.aspx)
- CIESIN – Columbia University (2018). Gridded Population of the World, Version 4 (GPWv4): Population Density, Revision 11. NASA SEDAC. [Dataset](https://doi.org/10.7927/H49C6VHW)
- CPC Global Unified Gauge-Based Analysis of Daily Precipitation, NOAA PSL. [Dataset](https://psl.noaa.gov/data/gridded/data.cpc.globalprecip.html)
- ESA (2017). Land Cover CCI Product User Guide, version 2.0. European Space Agency Climate Change Initiative. [Guide](https://maps.elie.ucl.ac.be/CCI/viewer/download/ESACCI-LC-Ph2-PUGv2_2.0.pdf)
- Lehner, B. et al. (2025). Global Lakes and Wetlands Database (GLWD) version 2.0. [Dataset](https://doi.org/10.6084/m9.figshare.28519994), [Technical documentation](https://data.hydrosheds.org/file/technical-documentation/GLWD_TechDoc_v2_delta.pdf)
- Hengl, T. et al. (2017). SoilGrids250m: Global gridded soil information based on machine learning. PLOS ONE, 12(2), e0169748. [Article](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0169748)
- Hobbins, M. et al. (2023). A global long-term daily reanalysis of reference evapotranspiration for drought and food-security monitoring. Scientific Data, 10, 746. [Article](https://www.nature.com/articles/s41597-023-02648-4)
- HydroRIVERS. Global river network delineation derived from HydroSHEDS data at 15 arc-second resolution. [Technical documentation](https://data.hydrosheds.org/file/technical-documentation/HydroRIVERS_TechDoc_v10.pdf)
- HydroSHEDS v1. [Technical documentation](https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf)
- Jung, M. et al. (2021). Areas of global importance for conserving terrestrial biodiversity, carbon and water. Nature Ecology & Evolution, 5, 1499–1509. [Article](https://www.nature.com/articles/s41559-021-01528-7)
- Li, X. et al. (2017). A new global land-use and land-cover change product at a 1-km resolution for 2010 to 2100 based on human–environment interactions. Annals of the American Association of Geographers, 107(5), 1040–1059. [Article](https://doi.org/10.1080/24694452.2017.1303357)
- The Nature Conservancy. Naturebase: nature-based climate solutions. [Platform](https://www.naturebase.org)
- Ottoni, M. V., Ottoni Filho, T. B., Lopes-Assad, M. L. R., & Rotunno Filho, O. C. (2019). Pedotransfer functions for saturated hydraulic conductivity using a database with temperate and tropical climate soils. Journal of Hydrology, 575, 1345–1358. [Article](https://www.sciencedirect.com/science/article/pii/S0022169419304950)
- Ross, C. W. et al. (2018). HYSOGs250m, global gridded hydrologic soil groups for curve-number-based runoff modeling. Scientific Data, 5, 180091. [Article](https://doi.org/10.1038/sdata.2018.91)
- Rudiyanto, Minasny, B., Chaney, N. W., Maggi, F., Giap, S. G. E., Shah, R. M., Fiantis, D., & Setiawan, B. I. (2021). Pedotransfer functions for estimating soil hydraulic properties from saturation to dryness. Geoderma, 403, 115194. [Article](https://www.sciencedirect.com/science/article/pii/S0016706121002743)
- Schipper, A. M. et al. (2020). Projecting terrestrial biodiversity intactness with GLOBIO 4. Global Change Biology, 26(2), 760–771. [Article](https://doi.org/10.1111/gcb.14848) – data: [GLOBIO downloads](https://www.globio.info/globio-data-downloads)
- USDA NRCS. General guide for estimating moist bulk density. [Guide](https://www.nrcs.usda.gov/wps/portal/nrcs/detail/soils/survey/office/ssr10/tr/?cid=nrcs144p2_074844)
- World Food Programme. World Administrative Boundaries – Countries and Territories. OpenDataSoft. [Dataset](https://public.opendatasoft.com/explore/dataset/world-administrative-boundaries/)
