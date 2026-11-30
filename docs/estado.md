# Estado del proyecto

Actualizado: 2026-11-30

## Hecho

- Cálculos de MATLAB programados en módulos (`app/core/`, ver [codigo.md](codigo.md)).
- Interfaz conectada a los módulos: abrir proyecto, botones *Database*, portafolios, las 19 actividades (20 indicadores) y reporte. `calculator.py` se retiró.
- Proyectos en `project.json`, convertidos desde `Project.mat` ([proyecto.md](proyecto.md)).
- Verificado con un proyecto real (copia de `Project_Dummy`): portafolios idénticos píxel por píxel y AP1, AP2, CR (3 indicadores) con diferencias de 0.001 % o menos frente a MATLAB (con las mismas correcciones en ambos).
- Recorrido completo de la interfaz en Windows, con capturas.
- Entorno `meta` (Python 3.11, numpy, scipy, matplotlib, customtkinter, PyInstaller) y repositorio git local.

## Problemas de la aplicación

| Problema | Detalle |
|---|---|
| El `.exe` no abre en este PC | Windows respondió *Acceso denegado*. Causa probable: política de seguridad (sin confirmar). Consultar con TI. |
| `.exe` sin verificar | No se ha compilado desde que se añadieron `scipy` y `matplotlib`. Antes pesaba 216 MB. |
| Encabezado y pestañas | Las pestañas no tienen separación uniforme. |

## Errores de MATLAB corregidos en Python

Aprobados el 2026-11-30. **Los archivos de MATLAB no se modificaron**; las referencias de las pruebas usan copias temporales corregidas (`tests/matlab/use_corrections.m`).

| Dónde | Error | Corrección en Python |
|---|---|---|
| `Index_SPI.m` | La suma mensual usa `y == y(i)` (año del *registro* `i`): con datos diarios repetía el primer año. | Cada bloque usa su año. |
| `ClipInfo.m` (`georefpostings`) | Las capas recortadas declaran un píxel `n/(n−1)` veces más ancho que el real. | Al leer el proyecto se recupera el píxel real (coincide con el de la base). |
| `Plot_TS_SWY.m` | Recarga y almacenamiento se dividían siempre por 10. | Se dividen por los años de la serie. |
| `Porfolio_CR.m` | La tercera etapa reutilizaba el número de píxeles de la anterior. | Se recalcula, como en `Porfolio_CR_V2.m`. |
| `Porfolio_CR.m` | El límite al área de la cuenca mezclaba unidades. | Se limita a los píxeles que caben en la cuenca. |
| Botones GGI2 y WASH | Se aceptaba un valor vacío y el resultado quedaba `NaN`. | Se rechaza. |

### Efecto en `Project_Dummy`

| Indicador (m³) | MATLAB original | App corregida | Cambio |
|---|---|---|---|
| AP1 | 120 183 | 126 363 | +5.1 % |
| AP2 | 5 314 | 5 587 | +5.1 % |
| CR escorrentía evitada | 269 898 | 269 898 | sin cambio |
| CR recarga | 5 803 | 803 | −86 % |
| CR almacenamiento estacional | 8 498 857 | 3 964 042 | −53 % |

- AP1 y AP2 cambian por el píxel real (el portafolio agrícola pasa a 61 píxeles). Recarga y almacenamiento, por el SPI y el píxel.
- Capacidad de campo, punto de marchitez y `Smax` bajan 5.5 %.
- La cuenca solo tiene 25 píxeles disponibles para conservación: son **235 ha**, no las 249 que mostraba MATLAB.

## Posibles errores en MATLAB (pendientes de decisión)

La app los reproduce. Cada uno cambia un método y necesita confirmación.

| # | Dónde | Observación | Efecto |
|---|---|---|---|
| 1 | Botón GGI5 | Calcula "sin proyecto − con proyecto": un aumento de inundación da negativo. | Signo. |
| 2 | Botón GGI7 | Resta la evaporación (mm/1000) a un volumen, sin multiplicar por área. | Pérdida casi nula. |
| 3 | `Index_SPI.m` (elección de distribución) | Con 10 datos por mes, la distribución de menor RMSE puede dar valores extremos. En `Project_Dummy`, enero de 2021 (44 mm, apenas sobre el segundo mayor, 43 mm) da SPI 6.2 con Pareto generalizada. | La gráfica y la clase de sequía pueden ser poco creíbles. |
| 4 | `ClipInfo.m` (pendiente) | `Slope.tif` promedia 88° en `Project_Dummy`; parece calculada con el píxel en grados y la elevación en metros. | Ningún cálculo la usa; corregir al programar el recorte. |

Dos detalles de formato del reporte sí se corrigieron porque no cambian resultados: las filas HTML se cierran con `</tr>`, y `Report.csv` ya no corre las columnas cuando no se incluye el carbono (quedan ceros).

## Cambios de la interfaz frente a MATLAB (no cambian resultados)

- Los valores escritos y los resultados se guardan en el proyecto.
- Las tablas de fracciones (GGI2 y WASH) se escriben en un campo separado por `;`.
- Los campos sin valor o fuera de los límites de MATLAB muestran un mensaje.
- Se quitó el campo *TNC acres*, que no intervenía en ningún cálculo.

## Pendiente

- Decidir los posibles errores de MATLAB de la tabla anterior.
- Crear cuencas y recortar la base de datos en Python (`App_3_CreateBasins`, `ClipInfo.m`): remuestreo, recorte, UTM, rasterización y lectura de `P.mat`/`ETP.mat`.
- Pantalla para crear y editar la información del proyecto (`App_2_InfoProject`).
- Compilar y probar el `.exe`.
- Crear una copia remota del repositorio (GitHub u otra).
- Logos TNC / Nature for Water en el encabezado.
- Eliminar `app/ui/components/sidebar.py` (obsoleto, sin imports).

## Notas

- `docs/PLAN_UI_REDESIGN.md` describe el rediseño de la UI; el código ya refleja sus cambios principales (tabs, ComboBox).
- `docs/CLAUDE_anterior.md` es la copia del CLAUDE.md previo.
