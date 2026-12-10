# D-7 – Region-specific methods

Some regions have **adopted tools** that give the load of a land use and the reduction of each practice (for example CAST in the Chesapeake Bay, the Clean Water Roadmap of Vermont, or TMDL tools). When the project is in such a region, the guide accepts their values.

- **Indicator:** reduced pollutant load.
- **Method:** Region-specific methods, Appendix D-7 of the WQBA guide.

## Calculation flow

```flow
1. Regional tool :: Name the tool or program, and the version used.
2. Baseline load :: The load without the project that the tool gives for the area (kg/yr).
3. Benefit :: Baseline load times the reduction efficiency of the practice in that tool (kg/yr).
```

## Equations

```equation
\mathrm{WQB} &= L_{\text{without}} \times \frac{E}{100} && [\text{kg/yr}]
```

$L_{\text{without}}$ is the baseline load (kg/yr; bacteria in cfu/yr) and $E$ the reduction efficiency of the practice (%), both from the regional tool.

## Parameters

| Parameter | Unit | Who sets it | Where it comes from | Limits |
|---|---|---|---|---|
| Regional tool or program | – | You | Name and version of the tool | Required |
| Baseline load without the project | kg/yr (cfu/yr) | You | Output of the regional tool | ≥ 0 |
| Load reduction efficiency | % | You | Efficiency of the practice in the regional tool | 0 to 100 |

## Worked example

**Vegetated buffer** (example of the guide): the Clean Water Roadmap gives {{wqb.d7.load_a}} kg/yr of phosphorus for the area and a reduction of {{wqb.d7.reduction_pct}} % for the buffer.

```equation
\mathrm{WQB} = {{wqb.d7.load_a}} \times \frac{ {{wqb.d7.reduction_pct}} }{100} = \mathbf{ {{wqb.d7.result}} }\ \text{kg/yr}
```

The guide rounds it to 47 kg/yr.

## Assumptions

- The tool is the one adopted by the region's authorities, and it is used as they intend.

## References

- Appendix D-7. Region-specific methods, Water Quality Benefit Accounting guide (WRI and partners, 2025).
