# Estado del proyecto

Actualizado: 2026-11-30

## Hecho

- Estructura del proyecto Python y UI con tabs para las 4 vistas.
- JSON de configuración de las 4 vistas.
- 16 sub-actividades con handler en `calculator.py` (no todas equivalen a MATLAB, ver abajo).
- Rutas compatibles con desarrollo y PyInstaller; lectura en UTF-8.
- Entorno `meta` creado en este PC (Python 3.11.18, numpy 2.4.6, customtkinter 6.0.0, PyInstaller 6.22.3).
- Prueba en Windows: la app abre, las 16 sub-actividades se cargan y calculan sin excepciones (con valores por defecto; no valida las fórmulas). Capturas revisadas de Agricultural y Demand.
- `MetaVWBA.exe` se genera con `meta.spec`.
- Repositorio git local.

## Problemas de la aplicación

| Problema | Detalle |
|---|---|
| El `.exe` no abre en este PC | Windows respondió *Acceso denegado*. Causa probable: política de seguridad (sin confirmar). Consultar con TI. |
| Tamaño del `.exe` (216 MB) | El entorno incluye las librerías MKL. Opción a probar: añadir `libblas=*=*openblas` en `environment.yml` y recompilar. |
| Encabezado mal alineado | El campo *Project* y el título quedan pegados al borde superior. |
| Enlaces sin destino | Los botones de referencia de *Methodology* tienen la URL vacía en los JSON y no hacen nada. |

## Diferencias y errores de cálculo conocidos

Detectados en una revisión parcial; no se compararon todos los métodos.

| Método | Observación |
|---|---|
| AP1 y CR1 | MATLAB aplica Curve Number a la serie de precipitación y promedia las sumas anuales. Python lo aplica al total anual, que no es equivalente. |
| AP2 | Python fija la densidad aparente en 1300 (MATLAB la promedia del raster `BD.tif`) y multiplica el CO2e por el área, cosa que MATLAB no hace. |
| GGI7 | Resta la evaporación (mm/1000 = m) a un volumen en m³. El error viene de MATLAB; probablemente falta multiplicar por el área. |
| TNC acres | Se pide en la interfaz, pero no interviene en el cálculo. |

## Pendiente

- Corregir los errores de cálculo de la tabla anterior (empezar por AP1 y CR1).
- Crear una suite de tests de los cálculos con valores de referencia obtenidos en MATLAB.
- Crear una copia remota del repositorio (GitHub u otra).
- Portar `Method_A15` (recarga y disponibilidad estacional): necesita series de P, ET, almacenamiento en dosel, CN, Smax, FC, PWP y Ks, balance diario (Van Genuchten-Mualem) y UI para cargar CSV.
- Botones "Calculate from Global Database": parámetros desde rasters y SHP del proyecto.
- Portafolios espaciales `Porfolio_AgriPrac` y `Porfolio_CR` (requieren TopoToolbox).
- Homologar `App_2_InfoProject`, `App_3_CreateBasins` y `App_4_Report`.
- Exportar reporte HTML (equivalente a `CreateReport.m`).
- Logos TNC / Nature for Water en el header.
- Eliminar `app/ui/components/sidebar.py` (obsoleto, sin imports).

## Notas

- `docs/PLAN_UI_REDESIGN.md` describe el rediseño de la UI; el código ya refleja sus cambios principales (tabs, ComboBox).
- `docs/CLAUDE_anterior.md` es la copia del CLAUDE.md previo.
