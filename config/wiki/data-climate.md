# Climate

The methods take the climate of the basin from two daily series: precipitation (P.csv) and reference evapotranspiration (ETP.csv). The database also has the mean annual layers of both, shown on the Basin screen.

## Products

| | Precipitation (P) | Reference evapotranspiration (ETP) |
|---|---|---|
| Product | CPC Global Unified Gauge-Based Analysis of Daily Precipitation | Global daily reanalysis of reference evapotranspiration, variable ETos |
| Reference | NOAA PSL; reviewed by Sun et al. (2018) | Hobbins et al. (2023) |
| Method | Interpolation of rain gauges | FAO-56 Penman–Monteith (Monteith 1965; Allen et al. 1998) with MERRA-2 weather |
| Reference crop | – | Short crop: grass 0.12 m high (the standard ETo of FAO-56). The product also has ETrs, for alfalfa 0.5 m high, which is not used |
| Resolution | 0.5° × 0.5° (about 55 km) | 0.5° × 0.625° |
| Period of the product | Daily from 1979 | Daily from 1980 |

**Files in the database.** Both series come from the files published by each product, unchanged except for the layout: one netCDF file per year and variable (P/Daily/P_YYYY.nc and ETP/Daily/ETP_YYYY.nc), in mm/day, with latitude from north to south and longitude from −180 to 180 like the rest of the layers. Values keep the full precision of the source. Cells without data are empty; so are the small negative values of ETos (−1 to 0 mm/day, condensation in polar cells), which are not evapotranspiration. Each file is stored in blocks of one year × 32 × 32 cells, so the tool reads only the cells around the basin.

**Basin series.** Each day, the tool averages the grid cells that overlap the basin, and each cell weighs the real area of the basin inside it:

```equation
X_{\text{basin}} &= \frac{\sum_c A_c \, X_c}{\sum_c A_c} && [\text{mm/day}]
```

where $A_c$ is the area of the basin inside cell $c$ (km², on the WGS 84 ellipsoid) and $X_c$ the daily value of the cell. A basin smaller than one cell takes that cell's value; a basin split between cells takes more from the cell that holds more of it. A cell without data on a day is left out of that day and the others keep their weights. The result is P.csv and ETP.csv in the project.

> Decision: a single series represents the whole basin. With cells of about 55 km, a small basin usually takes one or two cells, so the series describes the regional climate rather than the climate of each hillslope.

## References

- Allen, R. G., Pereira, L. S., Raes, D., & Smith, M. (1998). Crop evapotranspiration: guidelines for computing crop water requirements. FAO Irrigation and Drainage Paper 56. [Chapter 6](http://www.fao.org/3/x0490e/x0490e0b.htm)
- CPC Global Unified Gauge-Based Analysis of Daily Precipitation, NOAA PSL. [Dataset](https://psl.noaa.gov/data/gridded/data.cpc.globalprecip.html)
- Hobbins, M. et al. (2023). A global long-term daily reanalysis of reference evapotranspiration for drought and food-security monitoring. Scientific Data, 10, 746. [Article](https://www.nature.com/articles/s41597-023-02648-4)
- Sun, Q. et al. (2018). A review of global precipitation data sets: data sources, estimation, and intercomparisons. Reviews of Geophysics, 56(1), 79–107. [Article](https://agupubs.onlinelibrary.wiley.com/doi/10.1002/2017RG000574)
