# Métodos de cálculo

Fórmulas de cada actividad de la aplicación. **Son las de la herramienta MATLAB**, con las [correcciones aprobadas](estado.md#errores-de-matlab-corregidos-en-python); las observaciones marcadas con ⚠️ están explicadas en [estado.md](estado.md). El código se describe en [codigo.md](codigo.md).

Conversiones: `1 ha = 10 000 m²`, `1 día = 86 400 s`, `1 m³ = 1 000 L`, `1 m = 1 000 mm`.

«Base de datos» indica los campos que el botón *Database* calcula a partir del proyecto.

**Unidad de análisis: la cuenca.** El beneficio se calcula para toda la cuenca, no para el área de cada actividad como plantean los apéndices. El balance no se resuelve píxel a píxel en el portafolio, y el portafolio es una priorización que cambia con el área elegida. Por eso los volúmenes usan el área de la cuenca y parámetros promedio (por ejemplo, el CN compuesto ponderado por área, como en el método SCS). Es una decisión de diseño, no un error.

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

Base de datos: CN sin actividades (promedio de `CN.tif`), CN con actividades (escorrentía de los píxeles del portafolio reducida 24.5 % para el percentil 95 de los días con lluvia) y serie `P.csv`.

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

| Actividad | Resultado |
|---|---|
| GGI1 Volumen capturado | `lluvia / 1000 × área × 10000 × coef. escorrentía × factor de reducción` |
| GGI2 Volumen tratado | `volumen anual × promedio de fracciones mejoradas` |
| GGI3 Volumen provisto (suministro) | `beneficiarios × dotación × días / 1000` |
| GGI4 Volumen provisto (hábitat) | `(caudal con − caudal sin) × días × 86400 / 1000` |
| GGI5 Inundación ⚠️ | `área × 10000 × (profundidad sin − profundidad con) × inundaciones` |
| GGI6 Volumen mejorado | Igual que AP3 (A-13) |
| GGI7 Recarga ⚠️ | `min(oferta, potencial) − evaporación / 1000 − extracción` |

En GGI7, `oferta = lluvia / 1000 × área × 10000 × coeficiente` y `potencial = capacidad de diseño × número de llenados`.

Base de datos: lluvia media anual (`P.csv`) y área de la cuenca. En GGI6 todos los valores los ingresa el usuario (ver AP3).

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

1. Escorrentía diaria de ambos escenarios (A-1).
2. Balance diario de agua en el suelo (A-15) con precipitación, evapotranspiración, almacenamiento en dosel y los parámetros del suelo.
3. SPI mensual de la precipitación (el mejor de 12 distribuciones), con los totales de cada año (corregido respecto a MATLAB).
4. Se suman, en los meses con SPI < 0, las ganancias positivas de recarga y de agua disponible, y se promedian por los **años de la serie**.

Genera `02-Biophysic/TS_SWY.csv` y `SPI.png`. Base de datos: series `P.csv`, `ETP.csv` y `CS.csv`, y promedios de `Smax`, `CC`, `PMP`, `Soil_Depth` y `Ks`.

## WASH

Volumen provisto (igual que GGI3) y volumen tratado (igual que GGI2).

## Reporte

| Dato | Cálculo |
|---|---|
| Ríos y humedales beneficiados | `total de la cuenca × (área intervenida / área de la cuenca)` |
| Volumen total | AP2 + almacenamiento estacional de CR, o un valor propio |
| Beneficiarios | `entero inferior de volumen / (dotación / 1000 × 365)` |
| Carbono | Área de cada intervención × factor ponderado por país (`FactorCO2Eq.csv`) |
