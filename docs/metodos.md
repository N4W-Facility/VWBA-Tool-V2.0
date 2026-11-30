# Métodos de cálculo

Describe lo que **hace hoy** el código Python (`app/core/calculator.py`). Las diferencias con MATLAB y los errores conocidos están en [estado.md](estado.md) y se marcan aquí con ⚠️.

Todos los resultados son en **m³/año**. `Ad` significa adimensional.

Conversiones usadas: `1 ha = 10 000 m²`, `1 día = 86 400 s`, `1 m³ = 1 000 L`, `1 m = 1 000 mm`.

---

## Prácticas agrícolas

### AP1: Número de curva (Apéndice A-1) ⚠️

Reducción de escorrentía al cambiar el número de curva (método SCS-CN).

| Parámetro | Clave | Unidad |
|---|---|---|
| CN sin prácticas | `cn_historical` | Ad |
| CN con prácticas | `cn_future` | Ad |
| Precipitación media anual | `mean_annual_precip_mm` | mm/año |
| Área de la cuenca | `basin_area_ha` | ha |

```
S = 25400 / CN − 254
Q = (P − 0.2·S)² / (P + 0.8·S)        (Q = 0 si P ≤ 0.2·S)
Resultado = (Q_sin − Q_con) / 1000 × área_m²
```

Devuelve 0 si algún CN o la precipitación es menor o igual a cero.

⚠️ `P` es el total anual. MATLAB usa la serie de tiempo.

### AP2: Capacidad de retención por carbono del suelo (A-14) ⚠️

| Parámetro | Clave | Unidad |
|---|---|---|
| Área | `area_ha` | ha |
| CO₂e con prácticas | `co2e_with_project_mg_ha` | Mg/ha |
| CO₂e sin prácticas | `co2e_baseline_mg_ha` | Mg/ha |
| Coeficiente de agua disponible | `paw_coefficient` | (m/m)/(kg/kg) |
| Profundidad de raíces | `root_depth_m` | m |
| Recargas por año | `ntr_recharges_yr` | veces/año (la app muestra d⁻¹) |

```
ΔCO2e = (CO2e_con − CO2e_sin) × 1000 × área_ha          [kg]
ΔC    = ΔCO2e / 3.67                                    [kg de carbono]
Peso_seco = área_m² × profundidad × 1300                [kg]
ΔWHC  = (ΔC / Peso_seco) × coeficiente
Resultado = recargas × ΔWHC × profundidad × área_m²
```

⚠️ La densidad aparente (1300 kg/m³) está fija y el CO₂e se multiplica por el área.

### AP3: Reducción de contaminación difusa (A-13)

| Parámetro | Clave | Unidad |
|---|---|---|
| Escorrentía o recarga con proyecto | `post_project_runoff_m3` | m³ |
| Mejora lograda por la actividad (IIA) | `iia_pct` | % |
| Mejora total necesaria (TIN) | `tin_pct` | % |
| Problemas de calidad atendidos (NA) | `na_challenges` | Ad |
| Problemas causados por el uso del suelo (NL) | `nl_challenges` | Ad |

```
Resultado = Q × (IIA / TIN) × (NA / NL)       (0 si TIN = 0 o NL = 0)
```

---

## Gestión de la demanda

### WCN1: Reducción de extracción

Parámetros: caudal reducido `flow_rate_ls` (L/s), duración `duration_days` (días).

```
Resultado = caudal / 1000 × días × 86400
```

### WCN2: Reducción de uso

Parámetros: `q_without_ls`, `q_with_ls` (L/s), `duration_days` (días).

```
Resultado = (Q_sin − Q_con) / 1000 × días × 86400
```

### WCN3: Agua no facturada

Mismos parámetros y fórmula que WCN2, aplicados al caudal de agua no facturada.

### WCN4: Reducción de volumen consumido

Parámetros de WCN2 más la fracción de retorno `return_flow_fraction` (Ad, de 0 a 1).

```
Resultado = WCN2 × (1 − fracción de retorno)
```

### WCN5: Riego según evapotranspiración

Parámetros: `et_without_mm`, `et_with_mm` (mm), `area_ha` (ha), `scale_factor` (Ad).

```
Resultado = (ET_sin − ET_con) / 1000 × área_m²  [× factor]
```

Un factor igual a 0 se ignora.

---

## Infraestructura verde y gris

### GGI1: Volumen capturado

Parámetros: `annual_precip_mm` (mm), `area_ha` (ha), `runoff_coefficient` (Ad), `capture_factor` (Ad).

```
Resultado = precipitación / 1000 × área_m² × coef. escorrentía × factor de captura
```

### GGI2: Contaminación difusa por tabla de fracciones

Parámetros: `post_project_volume_m3` (m³), `mean_fraction_improved` (Ad).

```
Resultado = volumen × fracción media mejorada
```

La fracción media se escribe a mano; la app no carga la tabla.

### GGI3: Población atendida

Parámetros: `population` (personas), `consumption_lpd` (L/persona/día), `duration_days` (días).

```
Resultado = población × consumo / 1000 × días
```

### GGI4: Reducción de caudal

Parámetros: `q_before_ls`, `q_after_ls` (L/s), `duration_days` (días).

```
Resultado = (Q_antes − Q_después) / 1000 × días × 86400
```

### GGI5: Reducción de evapotranspiración

Parámetros: `area_ha` (ha), `et_before_m`, `et_after_m` (**metros**).

```
Resultado = área_m² × (ET_antes − ET_después)
```

### GGI6: Contaminación difusa (A-13)

Misma fórmula que AP3. El volumen usa la clave `post_project_volume_m3`.

### GGI7: Infiltración y recarga ⚠️

| Parámetro | Clave | Unidad |
|---|---|---|
| Precipitación anual | `annual_precip_mm` | mm |
| Área de infiltración | `area_ha` | ha |
| Coeficiente de captura | `runoff_coefficient` | Ad |
| Pérdidas por evaporación | `evap_losses_mm` | mm |
| Otras pérdidas | `other_losses_m3` | m³ |
| Almacenamiento máximo | `max_storage_m3` | m³ |
| Porosidad efectiva | `porosity` | Ad |

```
Oferta       = precipitación / 1000 × área_m² × coeficiente
Potencial    = almacenamiento máximo × porosidad
Resultado    = min(Oferta, Potencial) − evaporación / 1000 − otras pérdidas
```

⚠️ La evaporación queda en metros y se resta a un volumen (igual que en MATLAB).

---

## Conservación y restauración

### CR1: Número de curva ⚠️

Mismos parámetros y fórmula que AP1, aplicados a conservación o restauración.
