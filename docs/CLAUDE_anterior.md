# CLAUDE.md — Contexto del Proyecto Meta

## Descripción general

Homologación de una herramienta MATLAB (AppDesigner) a Python con interfaz gráfica moderna.

**Nombre de la app:** *Volumetric Water Benefit Accounting & TNC Freshwater Metrics Estimation*
**Cliente:** The Nature Conservancy (TNC) / Nature for Water Facility
**Autor MATLAB original:** Jonathan Nogales Pimentel (jonathan.nogales@tnc.org)
**Stack Python:** `customtkinter` + `numpy`

---

## Estructura de carpetas

```
09-Meta/
├── 01-Matlab/
│   ├── CODES/
│   │   ├── App_1_VWBA_Tools.mlapp      ← App principal (ZIP con XML interno)
│   │   ├── App_2_InfoProject.mlapp
│   │   ├── App_3_CreateBasins.mlapp
│   │   └── App_4_Report.mlapp
│   └── FUNCTIONS/
│       ├── Method_A1.m                 ← Curve Number
│       ├── Method_A2.m                 ← Withdrawal & Consumption
│       ├── Method_A5.m                 ← Volume Captured
│       ├── Method_A13.m                ← Nonpoint Source Pollutant Reduction
│       ├── Method_A14.m                ← SOC → Water Holding Capacity
│       ├── Method_A15.m                ← Recharge & Seasonal Availability
│       └── [otras funciones de apoyo]
├── 02-Python/                          ← Proyecto Python (en desarrollo)
│   ├── main.py                         ← Entry point: python main.py
│   ├── meta.spec                       ← Spec de PyInstaller para compilar
│   ├── requirements.txt
│   ├── app/
│   │   ├── core/
│   │   │   ├── models.py               ← Dataclasses: InputField, SubActivity, CalcResult
│   │   │   ├── calculator.py           ← Toda la lógica de cálculo (sin UI)
│   │   │   └── paths.py               ← Resolución de rutas (dev + PyInstaller)
│   │   └── ui/
│   │       ├── app_window.py           ← Ventana raíz: header + tab_nav + content + footer
│   │       ├── components/
│   │       │   ├── tab_nav.py          ← Navegación horizontal (4 tabs)
│   │       │   ├── input_panel.py      ← Panel de campos numéricos con badge de unidad
│   │       │   ├── method_panel.py     ← Panel de metodología scrollable con links pill
│   │       │   ├── result_bar.py       ← Footer: TNC acres + Calculate + resultado m³/yr
│   │       │   └── sidebar.py          ← OBSOLETO (reemplazado por tab_nav.py)
│   │       └── views/
│   │           ├── base_view.py        ← Clase base: carga JSON, ComboBox, orquesta paneles
│   │           ├── agricultural.py     ← Vista Agricultural Practices (solo declara config_key)
│   │           ├── demand.py           ← Vista Demand Management
│   │           ├── infrastructure.py   ← Vista Green & Grey Infrastructure
│   │           └── conservation.py    ← Vista Land Conservation & Restoration
│   └── config/
│       ├── theme.json                  ← Colores, fuentes, tamaños (fuente única de verdad)
│       └── texts/
│           ├── agricultural.json       ← Sub-actividades AP1, AP2, AP3 + inputs + textos
│           ├── demand.json             ← Sub-actividades WCN1–WCN5
│           ├── infrastructure.json     ← Sub-actividades GGI1–GGI7
│           └── conservation.json       ← Sub-actividad CR1
└── Screenshots/                        ← 19 capturas de la app MATLAB original
```

---

## Diseño de la interfaz (customtkinter)

**Estilo:** minimalista tipo Notion/Linear — fondo off-white, acento azul-verde TNC, sin bordes pesados.

**Layout de 4 filas (grid vertical):**
1. **Header** (`row=0`): campo `Project Name` + título de app + línea divisoria inferior
2. **TabNav** (`row=1`): 4 tabs horizontales con estado activo (fondo accent + texto blanco)
3. **Área principal** (`row=2`, `weight=1`): descripción + ComboBox sub-actividad + `input_panel | method_panel`
4. **Footer** (`row=3`): `TNC acres` + `▶ Calculate` (160×40) + resultado `m³/yr` en display grande

**Paleta principal:**
- `#F7F7F5` bg, `#FFFFFF` cards/header, `#0B5E6E` accent, `#EDF4F5` nav activo / unit badges
- Fuente: `Segoe UI` (Windows)

**Tokens de layout clave:**
- `header_height=68`, `tab_height=48`, `footer_height=64`
- `padding=20`, `padding_sm=12`, `panel_gap=12`
- `corner_radius=10`, `corner_radius_sm=6`, `input_height=36`

---

## Arquitectura de rutas — `app/core/paths.py`

Punto único para resolver rutas, compatible con desarrollo **y** binarios PyInstaller:

```python
# En desarrollo:  BASE = 02-Python/  (via __file__.parents[2])
# Compilado:      BASE = sys._MEIPASS (directorio de extracción temporal)

from app.core.paths import THEME, CONFIG_DIR, load_json
```

- `THEME` — dict cargado desde `config/theme.json` con `encoding="utf-8"` (necesario en Windows)
- `CONFIG_DIR` — `Path` a `config/texts/`
- `load_json(path)` — helper que garantiza `encoding="utf-8"` en toda la app

**Regla:** ningún archivo de UI debe usar `Path(__file__).parents[N]`. Siempre importar desde `paths.py`.

---

## Arquitectura de datos

### JSON de configuración por vista

Cada vista lee `config/texts/<nombre>.json` con estructura:
```json
{
  "view_title": "...",
  "view_description": "...",
  "subactivities": {
    "clave_unica": {
      "label": "Nombre en ComboBox",
      "inputs": [
        {"key": "nombre_var", "label": "Etiqueta UI", "unit": "unidad", "default": 0}
      ],
      "method": {
        "title": "Título del método",
        "body": "Texto explicativo ...",
        "links": [{"label": "...", "url": ""}]
      }
    }
  }
}
```

Para agregar una sub-actividad: 1) entrada en el JSON + 2) handler en `calculator.py`.

---

## Métodos de cálculo portados desde MATLAB

Todas las fórmulas están en `app/core/calculator.py`. Output: **m³/yr**.

### Tab: Agricultural Practices

| Clave | MATLAB | Fórmula resumida |
|---|---|---|
| `ap1_curve_number` | `Method_A1` | SCS-CN: `ΔQ_mm/1000 × area_m²` |
| `ap2_soc` | `Method_A14` | SOC→WHC: `NTR × CWHC × depth × area` |
| `ap3_nonpoint` | `Method_A13` | `Q × (IIA/TIN) × (NA/NL)` |

**AP1 detalle:** `S = 25400/CN - 254`, `Q = (P−0.2S)²/(P+0.8S)`, `Q=0 si P≤0.2S`
**AP2 detalle:** `F_CO2e=1/3.67 → ΔC_SOC → ΔC_rel → ΔWHC → ΔSSC → VC=NTR×ΔSSC`
**AP3 detalle:** `FI=IIA/TIN, FCA=NA/NL, VI=Q×FI×FCA`

### Tab: Demand Management

| Clave | MATLAB | Fórmula |
|---|---|---|
| `wcn1_withdrawal` | `Button_WCN1Pushed` | `flow_L/s × dur_d × 86400 / 1000` |
| `wcn2_use_reduction` | `Button_WCN2Pushed` | `(Q_sin−Q_con)_L/s × dur × 86400 / 1000` |
| `wcn3_nrw` | `Button_WCN3Pushed` | Igual que WCN2 (Non-Revenue Water) |
| `wcn4_consumed` | `Button_WCN4Pushed` | `WCN2 × (1−RFF)` |
| `wcn5_et` | `Button_WCN5Pushed` | `ΔET_mm/1000 × area_ha×10000 [× factor]` |

### Tab: Green & Grey Infrastructure

| Clave | MATLAB | Fórmula |
|---|---|---|
| `ggi1_volume_captured` | `Button_GGI1Pushed` | `P_m × A_m² × RC × CF` |
| `ggi2_nonpoint_table` | `Button_Processing_Ax1_11` | `Q × mean(FI)` |
| `ggi3_population` | `Button_GGI3Pushed` | `pop × L/p/d / 1000 × días` |
| `ggi4_flow_reduction` | `Button_GGI4Pushed` | `ΔQ_L/s × 86400 / 1000 × días` |
| `ggi5_et_reduction` | `Button_GGI5Pushed` | `area_m² × ΔET_m` |
| `ggi6_nonpoint` | `Button_Processing_GGI6Pushed` | Method A-13 |
| `ggi7_infiltration` | `Button_GGI7Pushed` | `min(AS,SP) − evap − otras_pérdidas` |

### Tab: Land Conservation & Restoration

| Clave | MATLAB | Fórmula |
|---|---|---|
| `cr1_curve_number` | `Button_CRPushed` | Igual que AP1 (diferente contexto de uso) |

---

## Métodos MATLAB pendientes de portar

- **Method_A15** (`Button_Processing_4Pushed`): Recharge & Seasonal Water Availability.
  - Requiere series de tiempo: P, ET, CS (canopy storage), CN, Smax, FC, PWP, Ks.
  - Balance hídrico diario iterativo (Van Genuchten-Mualem).
  - Necesita UI especial para cargar archivos CSV de series de tiempo.

- **Button_GDB_***: "Calculate from Global Database" — parámetros (CN, bulk density, Ks, etc.)
  a partir de datos espaciales del proyecto (rasters, SHP).

- **Porfolio_AgriPrac / Porfolio_CR**: módulos de portafolio espacial (requieren TopoToolbox).

---

## Cómo extraer código del .mlapp

Los archivos `.mlapp` son ZIPs:
```bash
unzip App_1_VWBA_Tools.mlapp -d /tmp/mlapp_extracted
# El código está en: /tmp/mlapp_extracted/matlab/document.xml
# Limpiar XML: python3 -c "import re; print(re.sub(r'<[^>]+>', '', open('document.xml').read()))"
```

---

## Estado actual

- [x] Estructura de proyecto Python creada
- [x] JSONs completos para las 4 vistas con todas las sub-actividades
- [x] `calculator.py` con todas las fórmulas portadas (13 métodos)
- [x] `paths.py` — resolución de rutas compatible con desarrollo y PyInstaller
- [x] Encoding UTF-8 garantizado en toda lectura de JSON (fix Windows cp1252)
- [x] UI rediseñada: tabs horizontales, ComboBox moderno, paneles con jerarquía visual
- [x] `meta.spec` listo para compilar con PyInstaller
- [ ] Probar la UI visualmente (`python main.py`)
- [ ] Portar Method_A15 (requiere UI para series de tiempo)
- [ ] Homologar App_2 (InfoProject), App_3 (CreateBasins), App_4 (Report)
- [ ] Integrar botones "Calculate from Global Database" (datos espaciales)
- [ ] Logos TNC / Nature for Water en el header
- [ ] Exportar resultados a reporte HTML (equivalente a `CreateReport.m`)

---

## Instalación y ejecución

```bash
cd 02-Python
pip install -r requirements.txt   # customtkinter, Pillow, numpy
python main.py
```

## Compilar con PyInstaller

```bash
cd 02-Python
pyinstaller meta.spec
# Ejecutable en: dist/MetaVWBA.exe
```

---

## Notas de diseño importantes

- **Todo texto es editable sin tocar código**: solo modificar `config/texts/*.json`.
- **Agregar una sub-actividad**: 1) entrada en el JSON + 2) handler en `calculator.py`.
- **Agregar una vista nueva**: 1) JSON nuevo + 2) clase de 2 líneas en `views/` + 3) registro en `app_window.py`.
- **Output nativo en m³/yr** (igual que MATLAB). Conversión a ac-ft puede agregarse en `result_bar.py`.
- `base_view.py` es el corazón del sistema: cualquier cambio de layout afecta todas las vistas.
- `sidebar.py` está obsoleto y sin imports — puede eliminarse sin consecuencias.
- El `.mlapp` original tiene 45 callbacks y usa TopoToolbox para procesamiento geoespacial.
  La homologación geoespacial queda para una fase posterior.
