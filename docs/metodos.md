# Métodos de cálculo

Fórmulas de cada actividad de la aplicación. **Son las de la herramienta MATLAB**, con las [correcciones aprobadas](estado.md#errores-de-matlab-corregidos-en-python); las observaciones marcadas con ⚠️ están explicadas en [estado.md](estado.md). El código se describe en [codigo.md](codigo.md).

Conversiones: `1 ha = 10 000 m²`, `1 día = 86 400 s`, `1 m³ = 1 000 L`, `1 m = 1 000 mm`.

«Base de datos» indica los campos que el botón *Database* calcula a partir del proyecto.

**Unidad de análisis: la cuenca.** El beneficio se calcula para toda la cuenca, no para el área de cada actividad como plantean los apéndices. El balance no se resuelve píxel a píxel en el portafolio, y el portafolio es una priorización que cambia con el área elegida. Por eso los volúmenes usan el área de la cuenca y parámetros promedio (por ejemplo, el CN compuesto ponderado por área, como en el método SCS). Es una decisión de diseño, no un error.

**Áreas y promedios (corrección del 2026-12-09).** Las capas están en grados: un píxel cubre menos terreno cuanto más lejos está del ecuador.

- **Área de cada píxel:** es la real, sobre el elipsoide WGS84: `A = b²/2 · Δλ · |q(φ_norte) − q(φ_sur)|`, con `q` la función autálica (`numeric.cell_areas_m2`). Reemplaza el `(cellsize × 110 567)²` de MATLAB.
- **Regla de agregación:**
  - lo que se acumula (área de la cuenca, área del portafolio, volumen de agua del suelo, humedales) se **suma** con el área real de cada píxel;
  - lo que es una intensidad (CN, Ks, densidad aparente, intercepción) se **promedia ponderado** por esa área.
- **Cambio de malla:** las capas más gruesas que la cobertura toman la celda que cae bajo cada píxel. Las más finas (`SG` y `Soil_Depth`, 7.5″ frente a 10″) se agregan sobre el píxel: `SG` con la clase de mayor área y `Soil_Depth` con el promedio ponderado por el área cubierta (`Source.aggregate`). MATLAB tomaba el vecino más cercano y descartaba el resto.
- **Series diarias de P y ETP:** promedio de las celdas de clima que tocan la cuenca, ponderado por el área real de la cuenca dentro de cada celda (`basin/series.py`). MATLAB promediaba por igual las celdas cuyo centro cae en el rectángulo de la cuenca.
- **Portafolio:** toma los píxeles priorizados mientras su área acumulada cabe en el área pedida.
- **Humedales:** densidad de GLWD v2 (% de la celda) × área real de la celda, en la malla de 15″ de la propia capa, sin remuestrear ([datos.md](datos.md#2026-12-09-capa-nueva-wetlands-densidad-de-humedales-de-glwd-v2)).

**Límites de los campos.** Python (`actions.parse_inputs`) y la página aplican los mismos límites: no se puede calcular con un valor fuera de rango, con decimales donde se pide un entero, ni con una regla entre campos incumplida (`rules` en `config/texts/*.json`).

## Curve Number (Anexo A-1)

```
S = 25400 / CN − 254
Q = (P − 0.2·S)² / (P + 0.8·S)        (Q = 0 si P ≤ 0.2·S)
```

`P` es la serie **diaria**. El volumen anual es el promedio de las sumas de cada año de `Q / 1000 × área de la cuenca`.

## Prácticas agrícolas

Requieren el **portafolio agrícola** (área en ha, botón *Create portfolio*): elige píxeles que son agrícolas en ambos escenarios, priorizando más precipitación, menos evapotranspiración y mayor CN.

### AP1: Escorrentía reducida (A-1)

`Resultado = volumen anual con CN sin actividades − volumen anual con CN con actividades`

Base de datos: CN sin actividades (promedio de `CN.tif`), CN con actividades (escorrentía de los píxeles del portafolio reducida 24.5 % para el percentil 95 de los días con lluvia) y serie `P.csv`. Un píxel sin escorrentía con esa lluvia conserva su CN (corregido el 2026-12-09, ver [estado.md](estado.md#errores-de-matlab-corregidos-en-python)).

### AP2: Volumen capturado por carbono del suelo (A-14)

```
ΔC        = (CO2e_con − CO2e_sin) × 1000 / 3.67
Peso seco = área × profundidad × densidad aparente
Resultado = recargas × (ΔC / peso seco) × coeficiente × profundidad × área
```

El área es la del portafolio agrícola y la densidad es el promedio de `BD.tif` (valores ≥ 1000). Base de datos: CO2e sin y con actividades (`SOC.tif`; +2.7 % en el portafolio), coeficiente 3 y profundidad 0.15 m.

### AP3: Volumen mejorado (A-13)

`Resultado = Q × (IIA / TIN) × (NA / NL)`

Todos los valores los ingresa el usuario; ninguno sale de la base de datos. `Q` es la escorrentía (o la recarga, si el problema es el agua subterránea) **post-proyecto** de la actividad, en m³/año.

Límites del apéndice A-13:
- `IIA ≤ TIN`: la fracción mejorada es como máximo 1. Si la actividad logra más de lo necesario, se ingresa `IIA = TIN`.
- `TIN > 0`.
- `NL` es un entero de 1 a 4, y `NA` es un entero de 0 a `NL`.

## Gestión de la demanda

| Actividad | Resultado |
|---|---|
| WCN1 Transacciones legales | `caudal / 1000 × días × 86400` |
| WCN2 Eficiencia de uso | `(sin − con) / 1000 × días × 86400` |
| WCN3 Agua no facturada | Igual que WCN2 |
| WCN4 Eficiencia de riego | `WCN2 × (1 − fracción de retorno)` |
| WCN5 Restauración de cobertura | `(ET_sin − ET_con) / 1000 × área × 10000 [× cobertura invasora]` |

En WCN5 la cobertura invasora es una fracción de 0 a 1 (0 = no se usa). Base de datos: ET con la curva de Zhang, con la fracción de bosque de la cuenca antes y después de quitar el área afectada (limitada al área de bosque).

## Infraestructura verde y gris

Cada pestaña (salvo GGI5 y GGI6) tiene un selector de **método de estimación**. El primer método es el de MATLAB; los demás son opciones de los apéndices que MATLAB no tenía (aprobadas el 2026-12-09, ver [estado.md](estado.md#ampliaciones-según-los-apéndices)).

| Actividad | Método | Resultado |
|---|---|---|
| GGI1 Volumen capturado (A-5) | BMP de aguas lluvias (MATLAB) | `lluvia / 1000 × área × 10000 × coef. escorrentía × factor de reducción` |
| | Cuerpo de agua | `(área con × prof. con − área sin × prof. sin) × 10000` |
| | Sedimento retirado | volumen de sedimento retirado [m³] |
| GGI2 Volumen tratado (A-6) | los tres de WASH – Volumen tratado | `volumen anual × promedio de fracciones mejoradas` |
| GGI3 Volumen provisto (A-3) | los cuatro de WASH – Volumen provisto | por beneficiarios (MATLAB): `beneficiarios × dotación × días / 1000` |
| GGI4 Volumen provisto, hábitat (A-12) | Cambio de caudal mínimo (MATLAB) | `(caudal con − caudal sin) × días × 86400 / 1000` |
| | Caudal y duración por condición | `(caudal con × días con − caudal sin × días sin) × 86400 / 1000` |
| GGI5 Inundación (A-11) | — | `V con − V sin`, con `V = área × 10000 × profundidad × inundaciones por año` para cada condición (corregido) |
| GGI6 Volumen mejorado (A-13) | — | Igual que AP3 |
| GGI7 Recarga (A-4) | Infraestructura de infiltración (MATLAB, corregido) | `mín(oferta, potencial) − evaporación / 1000 × superficie de agua × 10000 − extracción − recarga sin proyecto` |
| | Humedal | `(área encharcada con × días con − área sin × días sin) × 10000 × infiltración [mm/día] / 1000` |
| | Almacenamiento subterráneo | `área del acuífero × 10000 × (espesor saturado con − sin) × rendimiento específico` |

En GGI3 se conservan los límites de MATLAB (al menos 1 beneficiario y 1 día) y los días tienen un máximo de 366. Las fórmulas de GGI2 y GGI3 son las de la sección [WASH](#wash), que usa las mismas funciones.

En GGI7, `oferta = lluvia / 1000 × área de captación × 10000 × coeficiente` y `potencial = capacidad de diseño × número de llenados`. El área de captación es opcional: sin ella, el volumen capturado es el potencial, como permite el apéndice; con ella, el coeficiente es obligatorio. La recarga sin proyecto es opcional (0 si se deja vacía).

Base de datos: lluvia media anual (`P.csv`) en GGI1 y GGI7. El área de captación de GGI7 ya no se llena con el área de la cuenca: la escribe el usuario. En GGI6 todos los valores los ingresa el usuario (ver AP3).

## Conservación y restauración

Requieren el **portafolio de conservación**, que asigna coberturas por etapas hasta cubrir el área. En cada etapa los píxeles se ordenan por precipitación alta, ETP baja y CN alto (⅓ cada uno).

| Etapa | Píxeles candidatos (hoy) | Clase asignada |
|---|---|---|
| 1. Conservación | Bosque hoy que no es bosque en `LULC_BaU` (corregido, ver `estado.md`) | Bosque |
| 2. Restauración | Vegetación dispersa | Matorral; bosque si `LULC_BaU` es bosque |
| 3. Restauración | Matorral | Bosque |
| 4. Restauración | Suelo desnudo | Vegetación dispersa; bosque o matorral si `LULC_BaU` los tiene |
| 5. Restauración | Pastizal | Matorral; bosque si `LULC_BaU` es bosque |

### CR: Escorrentía evitada (A-1)

`Resultado = (promedio anual de Q sin − promedio anual de Q con) / 1000 × área de la cuenca`

Base de datos: CN con actividades a partir de las coberturas del portafolio sobre `LULC_BaU` y `SG`, usando `CN.csv`.

### CR: Recarga y almacenamiento estacional (A-15) ⚠️

1. Escorrentía diaria de ambos escenarios (A-1), sobre la precipitación neta `P − CS`.
2. Balance diario de agua en el suelo (A-15), una capa, con las ecuaciones de SWAT (`methods/a15_recharge.py`). Cada día:
   - entra `P − CS − Q`;
   - ET real = `(ETP − CS)⁺ × k`, con `k = (SW − PMP)/(CC − PMP)` entre 0 y 1 (FAO-56), sin bajar de PMP;
   - recarga = exceso sobre saturación + `(SW − CC)⁺ × (1 − e^(−1/TT))`, `TT = (Smax − CC)/Ks` días (SWAT);
   - el suelo arranca con el estado al que llega tras correr el primer año desde CC.

   El balance cierra cada día: `P = CS + ET real + Q + R + ΔSW`. Corregido el 2026-12-09: MATLAB restaba la ETP completa aunque el suelo estuviera seco (y lo ponía en 0), restaba además la intercepción, recargaba toda la entrada del día con el suelo saturado y solo percolaba los días con lluvia (van Genuchten con n = 1.56 fijo). El balance no cerraba.
3. SPI mensual de la precipitación (el mejor de 12 distribuciones), con los totales de cada año (corregido respecto a MATLAB).
4. Solo cuentan los días de los meses con SPI < 0 (decisión metodológica: la temporada de interés del Apéndice A-15 son los periodos secos). Las ganancias son netas (con − sin), sin poner en cero los días negativos.
   - **Recarga** = suma de la recarga ganada en esos días / **años de la serie** (es un flujo).
   - **Almacenamiento estacional** = **promedio** en esos días del agua disponible ganada (SW − PMP, el agua del suelo es una existencia) + la recarga anterior.

   Corregido el 2026-12-09: MATLAB sumaba el agua del suelo día a día (contaba la misma agua cada día) y recortaba los días negativos (ver [estado.md](estado.md#errores-de-matlab-corregidos-en-python)).

Genera `02-Biophysic/TS_SWY.csv`, `02-Biophysic/Balance.csv` (todas las variables diarias del balance de ambos escenarios, en mm) y `SPI.png`. Base de datos: series `P.csv`, `ETP.csv` y `CS.csv`, y promedios de `Smax`, `CC`, `PMP`, `Soil_Depth` y `Ks`.

## WASH

Cada pestaña tiene un selector de **método de estimación**. El método por defecto es el de MATLAB y da su mismo resultado; los demás son las opciones de los apéndices A-3 y A-6 que MATLAB no tenía (aprobadas el 2026-12-09, ver [estado.md](estado.md#ampliaciones-según-los-apéndices)).

**Volumen provisto (Apéndice A-3).** Volumen promedio anual entregado [m³/año]:

| Método | Fórmula |
|---|---|
| Beneficiarios (MATLAB, igual que GGI3) | `beneficiarios × L/persona/día × días / 1000`; si se da la capacidad de suministro [m³/año], el menor de los dos |
| Medido | volumen medido [m³/año] |
| Capacidad del sistema (tuberías y bombas) | `caudal [L/s] × horas/día × 3600 × días / 1000` |
| Cosecha de lluvia | `capacidad de almacenamiento [m³] × llenados por año`; si se da la oferta de lluvia disponible [m³/año], el menor de los dos |

Dotación por defecto: 20 L/persona/día (acceso completo, OMS/UNICEF). Para acceso limitado (escuelas, centros comunitarios) el apéndice sugiere 2–3 L/persona/día. Los días son días de acceso u operación **por año** (máximo 366). Llenados por año: entero ≥ 1; el apéndice toma 1 como valor conservador.

**Volumen tratado (Apéndice A-6, igual que GGI2).** `volumen anual tratado × (1/N) × Σ fracción mejorada`, con una fracción de 0 a 1 por desafío de calidad. El volumen anual sale de:

| Método | Fórmula del volumen anual |
|---|---|
| Medido o conocido (MATLAB) | el volumen que escribe el usuario [m³] |
| Capacidad de diseño | `caudal [L/s] × horas/día × 3600 × días / 1000` |
| Beneficiarios | `beneficiarios × L/persona/día × días / 1000`; si se da la capacidad de diseño [m³/año], el menor de los dos |

Volumen por persona por defecto: 22 L/persona/día, el ejemplo del apéndice para higiene mínima con inodoro convencional (Sphere, 2018).

## Reporte

| Dato | Cálculo |
|---|---|
| Ríos y humedales beneficiados | `total de la cuenca × (área intervenida / área de la cuenca)` |
| Volumen total | AP2 + almacenamiento estacional de CR, o un valor propio |
| Beneficiarios | `entero inferior de volumen / (dotación / 1000 × 365)` |
| Carbono | Área de cada intervención × factor ponderado por país (`FactorCO2Eq.csv`) |

## Beneficios de calidad del agua (WQBA)

Métodos D-1 a D-7 de *Water Quality Benefit Accounting* (WRI, 2025), apéndices C y D (`../References/Water_Quality_Benefit_Accounting.pdf`, págs. 45–65). No vienen de la herramienta MATLAB: es desarrollo nuevo. **El usuario escribe todos los valores**; no se usan la base de datos ni la cuenca. Código: `app/core/wqb.py`; catálogo, formularios y campos: `config/wqba.json`.

**Elección.** Cada beneficio es una actividad × un contaminante × un indicador, calculado con un método:

- Las actividades (24, en 6 categorías) y qué contaminantes, indicadores y métodos les corresponden son los de la **tabla C-2**. Los contaminantes de cada método son los de la **tabla C-1**.
- Indicadores: carga reducida, carga evitada (solo *Land conservation or protection*, según C-2), reducción de concentración (%) y reducción de temperatura media o máxima (%). La temperatura solo va con su propio indicador.
- Un método aparece si está en la fila de la actividad, admite el contaminante y tiene una forma para el indicador.

**Unidades (SI).** Áreas en ha, caudales en m³/año, concentraciones en mg/L (bacterias en cfu/100 mL, temperatura en °C). Cargas en kg/año (bacterias en cfu/año). La guía trabaja en unidades de EE. UU.; los factores de abajo son las conversiones exactas.

| Método | Forma | Fórmula |
|---|---|---|
| D-1 Eficiencia de reducción | UAL y eficiencia | `WQB = UAL × Área × Reducción / 100` |
| D-1 | UAL de cada condición | `WQB = Área × (UAL_sin − UAL_con)`; carga evitada: `UAL_degradado − UAL_actual` |
| D-2 Simple Method | Coberturas de cada condición | `L = k × C × A × P × Pj × Rv`; `Rv = (0.95·%I + Rv_MT·%MT + Rv_MO·%MO + Rv_F·%F) / 100`; `WQB = L_sin − L_con` |
| D-3 USLE | Factores de cada condición | `A = R·K·LS·C·P` [t/ha/año]; `WQB = Área × (A_sin − A_con) × 1000` [kg/año]; contaminante ligado al sedimento: `× PF` [kg/kg] |
| D-4 Sistema de tratamiento | Balance de masa | `WQB = k' × (Q_in·C_in − Q_out·C_out)` |
| D-4, D-5, D-6 | Porcentaje | `WQB = 100 × (C₁ − C₂) / C₁` (también temperatura) |
| D-5 Monitoreo | Entrada/salida, antes/después | como D-4 |
| D-5 | Sitio de control | `WQB = k' × [(Q_c/A_c)·C_c − (Q_p/A_p)·C_p] × A_p` ⚠️ |
| D-6 Modelación | Corridas del modelo | carga (Q·C) o UAL de cada corrida, o porcentaje |
| D-7 Regional | Carga base y eficiencia | `WQB = L_sin × Reducción / 100` |

- `k` (D-2): 0.01 para mg/L → kg (1 ha·mm = 10 000 L); 10⁵ para cfu/100 mL.
- `k'` (cargas con Q en m³): 0.001 para mg/L → kg; 10⁴ para cfu/100 mL.
- `Rv` por grupo hidrológico de suelo (tabla D2.1, VDEQ 2024): bosque 0.02/0.03/0.04/0.05, espacio abierto mixto 0.08/0.11/0.13/0.15, césped 0.15/0.20/0.22/0.25 (A/B/C/D); impermeable 0.95. Las cuatro coberturas deben sumar 100 % (±0.5).
- USLE: R, K y LS son los mismos en las dos condiciones; K con proyecto es opcional, por si la actividad la cambia (la guía lo admite si hay monitoreo del suelo). El PF se pide solo para contaminantes distintos del sedimento. C y P de cada condición van de 0 a 1 (campos `cover_a`/`cover_b` y `p_a`/`p_b`).
- **Límites:** cada campo tiene los suyos en `config/wqba.json` (`min`, `max`, `min_exclusive`): porcentajes de 0 a 100, fracciones y factores de 0 a 1, áreas mayores que 0 y el resto ≥ 0. El editor los revisa mientras se escribe y `wqb.parse` los vuelve a revisar al calcular.
- La guía usa «sin proyecto / con proyecto» para la carga reducida y «degradado / actual» para la evitada.

**Avisos (apéndice F).** Un beneficio ≤ 0 o una reducción mayor de 90 % se guardan con un aviso.

**Totales.** Las cargas se suman solo dentro del mismo contaminante (y constituyente, si se escribió) e indicador. Los porcentajes nunca se suman.

**Verificación** (`tests/test_wqb.py`), con los ejemplos resueltos del apéndice D:

| Ejemplo | Guía | App |
|---|---|---|
| D1.1 restauración forestal | 20.1 t/año | 20 088 kg/año |
| D-2 cobre | 1.35 lb/año (Rv redondeado a 0.34) | 1.389 lb/año (Rv exacto 0.3435) |
| D3.1 fósforo | 45 t × 0.0011 = 0.05 t | sedimento × PF |
| D-4 desinfección UV | 98 % | 98 % |
| D-5 temperatura | 16 % | 16 % |
| D-6 pastizal conservado | 1 800 t cortas/año | 1 800 t cortas/año |
| D-7 Clean Water Roadmap | 47 kg-P/año | 46.72 kg/año |
