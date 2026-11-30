# Estado del proyecto

Actualizado: 2026-11-30

## Hecho

- Cálculos de MATLAB programados en módulos (`app/core/`, ver [codigo.md](codigo.md)).
- Interfaz conectada a los módulos: abrir proyecto, botones *Database*, portafolios, las 19 actividades (20 indicadores) y reporte. `calculator.py` se retiró.
- Proyectos en `project.json`, convertidos desde `Project.mat` ([proyecto.md](proyecto.md)).
- Verificado con un proyecto real (copia de `Project_Dummy`): portafolios idénticos píxel por píxel y AP1, AP2, CR (3 indicadores) con diferencias de 0.001 % o menos frente a MATLAB (con el SPI corregido en ambos).
- Recorrido completo de la interfaz en Windows, con capturas.
- Entorno `meta` (Python 3.11, numpy, scipy, matplotlib, customtkinter, PyInstaller) y repositorio git local.

## Problemas de la aplicación

| Problema | Detalle |
|---|---|
| El `.exe` no abre en este PC | Windows respondió *Acceso denegado*. Causa probable: política de seguridad (sin confirmar). Consultar con TI. |
| `.exe` sin verificar | No se ha compilado desde que se añadieron `scipy` y `matplotlib`. Antes pesaba 216 MB. |
| Encabezado y pestañas | Las pestañas no tienen separación uniforme. |

## Errores de MATLAB corregidos en Python

### SPI: suma mensual (aprobado el 2026-11-30)

`Index_SPI.m` suma los meses con `y == y(i)`, que toma el año del *registro* `i` y no el año `i`. Con datos diarios, el SPI se calculaba con el primer año repetido más un ruido aleatorio. La app usa el año de cada bloque. **El archivo de MATLAB no se modificó**; la línea corregida sería `y == y(1) + i - 1`.

Efecto en `Project_Dummy`:

| Indicador (m³) | MATLAB original | Corregido | Cambio |
|---|---|---|---|
| CR recarga | 5 803 | 1 772 | −69.5 % |
| CR almacenamiento estacional | 8 498 857 | 6 195 154 | −27.1 % |

El SPI cambia de signo en 61 de 120 meses. AP1, AP2 y la escorrentía evitada no cambian.

## Posibles errores en MATLAB (reproducidos tal cual, pendientes de decisión)

Salvo la corrección anterior, la app calcula **igual que MATLAB**. Cada punto debe confirmarse antes de corregirlo.

| # | Dónde | Observación | Efecto |
|---|---|---|---|
| 1 | `Plot_TS_SWY.m` | Recarga y agua en el suelo se dividen por 10 sin mirar los años de la serie. Las series de la base cubren 10 años (2013–2022). | Solo con series de otra duración. |
| 2 | `Porfolio_CR.m` | La tercera etapa reutiliza el número de píxeles de la anterior (`Porfolio_CR_V2.m` sí lo recalcula). | Puede asignar más área de la pedida. |
| 3 | `Porfolio_CR.m` | Si el área supera la de la cuenca, `TotalArea = floor(BasinArea*1E4)` mezcla unidades. | Área mostrada incorrecta. |
| 4 | Botón GGI5 | Calcula "sin proyecto − con proyecto": un aumento de inundación da negativo. | Signo. |
| 5 | Botón GGI7 | Resta la evaporación (mm/1000) a un volumen, sin multiplicar por área. | Pérdida casi nula. |
| 6 | Botones GGI2 y WASH | Se acepta un único valor vacío en la tabla y el resultado queda `NaN`. | Menor. |
| 7 | `ClipInfo.m` (`georefpostings`) | Los rasters del proyecto quedan con el píxel estirado (en `Project_Dummy`, 0.002857° en vez de 0.002778°). | Infla cerca de 5.8 % en esa cuenca capacidad de campo, punto de marchitez, `Smax` y el área por píxel de los portafolios. Depende del tamaño de la cuenca. |
| 8 | `ClipInfo.m` (pendiente) | `Slope.tif` promedia 88° en `Project_Dummy`; parece calculada con el píxel en grados y la elevación en metros. | Ningún cálculo la usa. |
| 9 | `Index_SPI.m` (elección de distribución) | Con 10 datos por mes, la distribución de menor RMSE puede dar valores extremos. En `Project_Dummy`, enero de 2021 (44 mm, apenas sobre el segundo mayor, 43 mm) da SPI 6.2 con Pareto generalizada. | Solo cuenta el signo del SPI para los indicadores, pero la gráfica y la clase de sequía pueden ser poco creíbles. |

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
