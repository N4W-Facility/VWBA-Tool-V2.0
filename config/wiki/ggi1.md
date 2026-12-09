# GGI1 – Volume captured

Stormwater practices (BMPs) such as rain gardens, bioretention, green roofs, permeable pavement, swales or detention ponds intercept runoff before it reaches the drainage system. GGI1 estimates **how many cubic metres per year the practice captures**.

- **Indicator:** Volume captured (m³/yr).
- **Method:** Volume Captured Method, [Appendix A-5 of the VWBA guide](appendix:ggi1). Choose the estimation method in the tab: **Stormwater BMP** (Runoff Reduction approach of Hirschman et al., the default), **Waterbody restoration or protection** or **Sediment removed**.

## Calculation flow

```flow
1. Supply volume :: Annual rainfall × area that drains to the practice × runoff coefficient.
2. Volume captured :: Supply volume × runoff reduction factor of the practice.
```

## Equations

### Stormwater BMP (runoff reduction)

```equation
\text{Supply} &= \frac{P}{1000} \times A \times 10,000 \times C && [\text{m}^3/\text{yr}]
\mathrm{VWB} &= \text{Supply} \times \mathrm{RRF} && [\text{m}^3/\text{yr}]
```

P is the mean annual rainfall (mm), A the area draining to the practice (ha), C the runoff coefficient and RRF the runoff reduction factor of the practice.

### Waterbody restoration or protection (area × depth)

For aquatic habitat restoration or protection (dredging, desilting, removal of invasive species, agreements that keep a wetland from being drained), Appendix A-5 compares the volume stored with project and in the baseline:

```equation
\mathrm{VWB} &= (A_{\text{with}} \times d_{\text{with}} - A_{\text{without}} \times d_{\text{without}}) \times 10,000 && [\text{m}^3]
```

$A$ is the surface area of the waterbody (ha) and $d$ its average depth (m). For protection, the baseline is what would happen without the project (for example, the wetland drained for cropland).

### Sediment removed (dredging, desilting)

```equation
\mathrm{VWB} &= \text{volume of sediment removed} && [\text{m}^3]
```

The sediment removed is the increase of the storage capacity of the waterbody.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Annual average rainfall (P) | mm/yr | Database, or you | Mean of the yearly totals of P.csv ([Climate](wiki:data-climate)) | ≥ 0 |
| Surface area (A) | ha | You | Area that drains to the practice | ≥ 0 |
| Runoff coefficient (C) | – | You | Share of the rain that runs off, by surface type (close to 0.9 for roofs and pavement, much less for lawns or forest) | 0 to 1 |
| Runoff reduction factor (RRF) | – | You | Share of the runoff that the practice removes; tables by practice in Hirschman et al. (2008) | 0 to 1 |

If the area mixes pervious and impervious surfaces, the appendix computes the supply of each surface with its own coefficient and adds them; in the tool, enter the area-weighted coefficient.

### Parameters of the other methods

| Parameter | Method | Unit | Where it comes from | Limits |
|---|---|---|---|---|
| Surface area of the waterbody without and with project ($A$) | Waterbody | ha | Average conditions (maps, images, survey) | ≥ 0 |
| Average water depth without and with project ($d$) | Waterbody | m | Bathymetry, design or survey | ≥ 0 |
| Volume of sediment removed | Sediment removed | m³ | Dredging records; it is the increase of the storage capacity | ≥ 0 |

For protection, document why the loss in the baseline is likely. Contaminated sediment must be managed safely.

## Worked example

A bioretention cell receives the runoff of {{ggi1.area}} ha of roofs and parking (C = {{ggi1.c}}) under {{ggi1.rain}} mm of annual rain, and removes {{ggi1.rrf}} of it:

```equation
\text{Supply} &= \frac{ {{ggi1.rain}} }{1000} \times {{ggi1.area}} \times 10,000 \times {{ggi1.c}} = {{ggi1.supply}}\ \text{m}^3
\mathrm{VWB} &= {{ggi1.supply}} \times {{ggi1.rrf}} = \mathbf{ {{ggi1.result}} }\ \text{m}^3/\text{yr}
```

## Notes

- **Baseline zero.** For a new practice the volume captured without project is 0, so the benefit is the volume captured with project (Appendix A-5).
- **The rain of the database is that of the basin.** It is the mean of the 0.5° cells over the basin; for a small urban site, a local station may be more representative.
- **Many small practices** (for example, rain tanks on many roofs) can be entered as one activity with the total area.

## References

- [Appendix A-5. Volume Captured Method](appendix:ggi1), VWBA guide.
- Hirschman, D., Aguilar, M., Hathaway, J., Lindow, K., & Schueler, T. (2018). Updating the Runoff Reduction Method. Technical Report, Metro Water Services, Nashville and Davidson County, Tennessee.
