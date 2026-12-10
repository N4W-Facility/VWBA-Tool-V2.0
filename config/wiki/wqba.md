# Water quality benefits

Water quality benefits (WQB) measure how much an activity **reduces the pollution** that reaches a water body: kilograms of sediment, nutrients or metals per year, colony-forming units of bacteria per year, or the percent reduction of a concentration or a temperature. The tool applies the methods D-1 to D-7 of Appendix D of the Water Quality Benefit Accounting guide (WQBA, World Resources Institute and partners, 2025).

A project accounts for volumetric benefits (VWBA), water quality benefits (WQBA) or both. Choose them when you create the project or later in **Info…** A project with only water quality benefits needs **no basin and no database**: you enter every value, and the tool checks it and calculates.

## From the activity to the benefit

```flow
1. Activity :: One of the 24 activities of Table C-2 of the guide, grouped in six categories (agricultural, urban, sanitation, natural landscapes…).
2. Pollutant :: Sediment, nutrients, bacteria, metals or temperature. Only the pollutants that Table C-2 gives for the activity can be chosen. You may name the constituent (for example, total phosphorus).
3. Indicator :: Reduced load, avoided load, concentration reduction or temperature reduction, as Table C-2 allows.
4. Method :: The methods of Table C-2 for the activity that also accept the pollutant (Table C-1). The others are shown but disabled.
5. Values :: The form of the method, already written for your choices: units, and the two conditions that are compared.
```

Each benefit is saved with its values and a **source or justification** (literature, monitoring, design or a model), which is exported with the result.

## Indicators

| Indicator | Result | Compares | Which activities |
|---|---|---|---|
| Reduced pollutant load | kg/yr (bacteria: cfu/yr) | Without and with the project | Every activity that changes a load |
| Avoided pollutant load | kg/yr (bacteria: cfu/yr) | The land degraded (without the activity) and as it is today (protected) | Only Land conservation or protection |
| Concentration reduction | % | The concentration of each condition | Treatment, monitoring and modeling |
| Average or peak temperature reduction | % | The temperature of each condition | Only with the pollutant Temperature |

## Methods

| Method | What it needs | Typical use |
|---|---|---|
| [D-1 Pollutant Reduction Efficiency](wiki:wqb_d1) | A unit area load and a reduction efficiency, or the unit area load of each condition | Any activity, with values from the literature |
| [D-2 Simple Method](wiki:wqb_d2) | Land cover of each condition, rainfall and an event mean concentration | Small, mostly urban areas |
| [D-3 Universal Soil Loss Equation](wiki:wqb_d3) | The USLE factors of each condition | Sediment and sediment-bound nutrients at field scale |
| [D-4 Treatment System](wiki:wqb_d4) | Flow and concentration at the inlet and the outlet | Systems built to treat water |
| [D-5 Water Quality Monitoring](wiki:wqb_d5) | Measured flows and concentrations | Inlet and outlet, before and after, or a control site |
| [D-6 Modeling](wiki:wqb_d6) | Results of a model run without and with the project | Field or watershed models (SWAT, HSPF, APEX…) |
| [D-7 Region-specific methods](wiki:wqb_d7) | A baseline load and the reduction of a regional tool | Regions with an adopted tool |

## Units

The guide works in United States units; the tool works in SI units, with exact conversion factors:

- areas in ha, flows in m³/yr, rainfall in mm/yr;
- concentrations in mg/L, bacteria in cfu/100 mL, temperature in °C;
- loads in kg/yr (bacteria in cfu/yr); concentration and temperature reductions in %.

## Totals

Loads are added **only within the same pollutant, constituent and indicator**: 15 kg/yr of total phosphorus and 7 kg/yr of total nitrogen are two totals, not 22 kg/yr. Percent reductions are never added. The list of benefits shows these totals.

## Warnings

As Appendix F of the guide recommends, a benefit is saved with a warning when:

- it is zero or negative: the condition with the project is not better;
- a reduction is above 90 %: such a reduction is unusual and should be justified.

## Decisions of the tool

- **The user enters every value.** The guide leaves the source of each value to the project (literature, monitoring, design, models); the tool asks for it in the field **Source or justification**.
- **Errata of the guide.** Where an equation or an example of Appendix D is inconsistent, the tool follows the meaning of the method; each page says what was done.
- **SI units.** Conversion factors are exact, so a worked example of the guide may differ in the last digit.

## References

- Water Quality Benefit Accounting guide (World Resources Institute and partners, 2025): Table C-1 (methods and pollutants), Table C-2 (activities, pollutants, indicators and methods), Appendix D (methods D-1 to D-7) and Appendix F (checks of the results).
