# WCN5 – Land cover restoration

Some vegetation uses more water than the one that replaces it: dense or overgrown forest, or thirsty invasive species such as the giant reed (Arundo donax). Thinning the forest or removing the invasive plants lowers the evapotranspiration (ET) and leaves more water in the basin. WCN5 estimates **how many cubic metres per year of evapotranspiration are avoided**.

- **Indicator:** Reduced withdrawal (m³/yr).
- **Method:** Consumption Method for land cover, [Appendix A-2 of the VWBA guide](appendix:wcn5), with the ET equation of Zhang et al. (2001).

## Calculation flow

```flow
1. Annual precipitation :: Mean of the yearly totals of P.csv (mm).
2. Forest fraction :: Forest area of the basin / basin area, today and after removing the affected area from the forest.
3. Evapotranspiration :: Zhang et al. (2001) gives the mean annual ET for each forest fraction (mm).
4. Volume :: (ET without − ET with) × affected area, times the invasive cover if it is used.
```

## Equations

The ET of Zhang et al. (2001) mixes a forest curve and a grass curve, weighted by the forest fraction $f$:

```equation
\frac{\mathrm{ET}}{P} &= \frac{1 + w\,E_0/P}{1 + w\,E_0/P + P/E_0} && \text{one curve}
\mathrm{ET} &= \left[ f \cdot \text{forest curve} + (1 - f) \cdot \text{grass curve} \right] \times P && [\text{mm/yr}]
```

Forest curve: $w = 2.0$ and $E_0 = 1410$ mm. Grass curve: $w = 0.5$ and $E_0 = 1100$ mm.

```equation
f_{\text{without}} &= \frac{\text{forest area}}{\text{basin area}}
f_{\text{with}} &= \frac{\text{forest area} - \min(\text{affected area},\ \text{forest area})}{\text{basin area}}
\mathrm{VWB} &= \frac{\mathrm{ET}_{\text{without}} - \mathrm{ET}_{\text{with}}}{1000} \times A \times 10,000\ [\times\ \text{cover}] && [\text{m}^3/\text{yr}]
```

$A$ is the affected area (ha) and cover is the invasive species cover (0 to 1; 0 = not used).

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Affected area | ha | You | Area thinned or cleared | ≥ 0 |
| Evapotranspiration without activities | mm/yr | Database, or you | Zhang et al. (2001) with the mean annual precipitation of P.csv ([Climate](wiki:data-climate)) and the forest fraction of today ([Land cover](wiki:data-land-cover)) | ≥ 0 |
| Evapotranspiration with activities | mm/yr | Database, or you | The same, with the affected area removed from the forest (at most all the forest). Write the affected area first | ≥ 0 |
| Invasive species cover | 0–1 | You | Share of the ground that the invasive species occupies, as a fraction (0.3 = 30 %). 0 means that it is not used. | 0 to 1 |

The forest area is the number of forest pixels of the current land cover (ESA CCI 2015) measured on a UTM grid, so each pixel has its true area.

## Worked example

A basin of {{wcn5.basin}} ha with {{wcn5.forest}} ha of forest and a mean annual precipitation of {{wcn5.rain}} mm. Thinning treats {{wcn5.affected}} ha.

- With these {{wcn5.rain}} mm, the forest curve alone gives {{wcn5.et_forest}} mm and the grass curve {{wcn5.et_grass}} mm.
- Without project, $f = {{wcn5.f_without}}$: $\mathrm{ET} = \mathbf{ {{wcn5.et_without}} }$ mm.
- With project, $f = {{wcn5.f_with}}$: $\mathrm{ET} = \mathbf{ {{wcn5.et_with}} }$ mm.

```equation
\mathrm{VWB} = \frac{ {{wcn5.et_without}} - {{wcn5.et_with}} }{1000} \times {{wcn5.affected}}\ \text{ha} \times 10,000 = \mathbf{ {{wcn5.result}} }\ \text{m}^3/\text{yr}
```

## Decisions and assumptions

- **With the database, the activity removes forest.** The ET with project assumes that the affected area stops being forest and behaves like grass. That fits thinning or the removal of invasive trees. For other changes (for example, a crop with lower ET), type the ET values yourself.
- **The difference comes from the whole basin.** The ET values are basin averages for two forest fractions; the difference is applied to the affected area, as the database button does.
- **Mean annual precipitation.** Zhang et al. (2001) is a long-term annual balance; the tool uses the mean of the yearly totals of the series (each calendar year counts, even if incomplete).
- **Invasive cover as a fraction.** The value multiplies the result as entered: 0.4 means 40 % of the ground. 0 leaves the result unchanged (the cover is not used).

## References

- [Appendix A-2. Withdrawal and Consumption Methods](appendix:wcn5), VWBA guide.
- Zhang, L., Dawes, W. R., & Walker, G. R. (2001). Response of mean annual evapotranspiration to vegetation changes at catchment scale. Water Resources Research, 37(3), 701–708. [Article](https://agupubs.onlinelibrary.wiley.com/doi/pdf/10.1029/2000WR900325)
