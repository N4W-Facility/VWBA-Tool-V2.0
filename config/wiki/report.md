# Report

The report gathers the results of the project in one document, in HTML or PDF, saved in the folder 04-Report of the project. Its sections follow the frameworks of the project: the volumetric sections need the basin; a project with only water quality benefits gets a report with its name, description and benefits. Each section is optional.

```flow
1. Basin :: Name, description, organization, accounting year and a location map on a street map.
2. Volumetric benefits :: The indicators you include, with their objective and the link to their appendix.
3. Freshwater metrics :: Rivers, wetlands, volume and people that benefit (The Nature Conservancy).
4. Biodiversity :: Share of the basin in each class of global importance.
5. Carbon :: Climate mitigation of the portfolio areas.
6. Water quality benefits :: The benefits you include, with their result, and the total load of each pollutant and indicator.
```

## Indicators

Only indicators with a result can be included: the box of an indicator that has not been calculated is disabled. An outdated result (its data changed after the calculation) can be included, but the screen warns about it; recalculate it before sharing the report.

## Water quality benefits

The report lists each water quality benefit you include: activity, pollutant (and constituent), indicator, method and result. Below, the **total loads**: the loads of the same pollutant, constituent and indicator are added; percent reductions are not (see [Water quality benefits](wiki:wqba)). The values you entered are not part of the report; they stay in the project.

## Location map

The map shows the basin, its rivers and its outlet on the World Street Map of Esri (roads, towns, rivers and names, like a web map), with a scale bar, a north arrow and the coordinates of two corners. The imagery is downloaded the first time the report is exported and kept in 04-Report (BasinMap.jpg); it is downloaded again only if the basin changes. Without internet, the map uses the shaded relief of the elevation model of the database.

## Freshwater metrics

The metrics of the Freshwater Metrics Guidance for the 2030 Goals of The Nature Conservancy. The rivers and wetlands that benefit are proportional to the share of the basin covered by the interventions (agricultural practices plus conservation and restoration):

```equation
f &= \frac{A_{\text{agricultural}} + A_{\text{conservation}}}{A_{\text{basin}}}
\text{Rivers} &= f \times \text{river length of the basin} && [\text{km}]
\text{Wetlands} &= f \times \text{wetland area of the basin} && [\text{ha}]
\text{People} &= \left\lfloor \frac{\mathrm{VWB}}{c / 1000 \times 365} \right\rfloor && [\text{people}]
```

$\mathrm{VWB}$ is the volume captured of agricultural practices ([AP2](wiki:ap2)) plus the seasonal storage of conservation ([CR](wiki:cr_seasonal)), or a volume you type. $c$ is the per capita water consumption, 150 L/person/day by default ([Method parameters](wiki:data-parameters)): WHO considers about 100 L/person/day enough for drinking, cooking and hygiene, and the domestic use reported worldwide is usually 150–300. The default takes the lower end of that range, so the number of people is not overestimated; use the value of the region of the project if you know it.

## Areas of biodiversity importance

The map of Jung et al. (2021) ranks every place of the world from 1 to 100 by its importance for conserving terrestrial biodiversity (the layer of biodiversity alone; the authors also publish versions that add carbon and water). The report groups the ranks in five classes of equal width and gives the area and the share of the basin in each:

| Class | Ranks | Meaning |
|---|---|---|
| Very high | 1–20 | The 20 % of the world most important to conserve |
| High | 21–40 | |
| Medium | 41–60 | |
| Low | 61–80 | |
| Very low | 81–100 | The least important 20 % |

> The map has cells of about 10 km (100 km²). In a small basin the table rests on a few cells, so read it as the context of the region more than as a map of the basin.

## Total carbon equivalent storage

The climate mitigation of the interventions of the portfolio, with the factors of Naturebase, the platform of The Nature Conservancy (t CO₂e per hectare and year, by country and activity):

```equation
\text{Mitigation}_j &= A_j \times F_j && [\text{t CO}_2\text{e/yr}]
```

- **Areas:** the conservation area of the portfolio is split into conservation and reforestation with the percentage chosen in the conservation portfolio; agricultural practices use the factor of best management practices.
- **Factor of a basin in several countries:** the mean of the factors of each country, weighted by the share of the basin area in it (real area of each pixel, which shrinks towards the poles).
- **Country without a factor** for an activity: the mean of the countries that have one.
- **Assumption:** the factor is applied to the whole conservation area of the portfolio. The factors of Naturebase are mitigation per hectare and year of each pathway, and their values (for example about 1.1 t CO₂e/ha·yr for conservation in Colombia) are small enough to already include how likely the land is to be lost without the project; the tool does not adjust them further. If the area is not under real threat of conversion, the conservation figure overestimates the mitigation.

## References

- Jung, M. et al. (2021). Areas of global importance for conserving terrestrial biodiversity, carbon and water. Nature Ecology & Evolution, 5, 1499–1509. [Article](https://www.nature.com/articles/s41559-021-01528-7)
- Howard, G. et al. (2020). Domestic water quantity, service level and health, second edition. World Health Organization, Geneva. [Report](https://www.who.int/publications/i/item/9789240015241)
- Naturebase, The Nature Conservancy. [Platform](https://www.naturebase.org)
- The Nature Conservancy. Freshwater Metrics Guidance for 2030 Goals.
- Esri World Street Map. [Service](https://www.arcgis.com/home/item.html?id=3b93337983e9436f8db950e38a8629af)
