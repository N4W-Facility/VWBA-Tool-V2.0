# Estado del proyecto

Actualizado: 2026-11-30

## Hecho

- Cálculos de MATLAB programados en módulos (`app/core/`, ver [codigo.md](codigo.md)).
- Interfaz conectada a los módulos: abrir proyecto, botones *Database*, portafolios, las 19 actividades (20 indicadores) y reporte. `calculator.py` se retiró.
- Proyectos en `project.json`, convertidos desde `Project.mat` ([proyecto.md](proyecto.md)).
- Verificado con un proyecto real (copia de `Project_Dummy`): portafolios idénticos píxel por píxel y AP1, AP2, CR (3 indicadores) con diferencias de 0.001 % o menos frente a MATLAB (con las mismas correcciones en ambos).
- Recorrido completo de la interfaz en Windows, con capturas.
- Entorno `meta` (Python 3.11, numpy, scipy, matplotlib, pywebview, PyInstaller) y repositorio git local.
- **Interfaz web** (por defecto): cuenca con mapa, bloques temáticos de MATLAB, portafolio en vivo, resumen, configuración del reporte con salida HTML y PDF, editar proyecto y ajustes ([interfaz.md](interfaz.md)).
- **Asistente** local con Ollama: explica, resume y calcula con aprobación.
- **Creación de cuencas** desde la base: región, delimitación con HydroSHEDS, recorte por bloques, cifras, series y mapa ([cuencas.md](cuencas.md)). Capas y cifras iguales a las de MATLAB para la misma cuenca.
- Verificado: 64 pruebas, recorrido de la interfaz web conectada (49 comprobaciones en dos tamaños) y prueba en la ventana real con proyecto, AP1 y una pregunta al asistente.

## Problemas de la aplicación

| Problema | Detalle |
|---|---|
| El `.exe` no abre en este PC | Windows respondió *Acceso denegado*. Causa probable: política de seguridad (sin confirmar). Consultar con TI. |
| `.exe` sin verificar | No se ha compilado desde que se añadieron `scipy` y `matplotlib`. Antes pesaba 216 MB. |
| Encabezado y pestañas | Las pestañas no tienen separación uniforme. |
| Precipitación de capa y de serie | En `Project_Dummy`, la capa `P` da en promedio unos 1,100 mm/año y la serie `P.csv` 1,288 mm/año (2013–2022). Deben ser fuentes o periodos distintos. La pestaña *Climate* usa la capa para las medias y la serie para la gráfica mensual. |
| Lagos y humedales | En `Project_Dummy`, `LakesArea` es el 65 % de la cuenca (11,414 de 17,489 ha), aunque el mapa es casi todo agricultura. Revisar la capa `Lakes` o cómo se calcula. |

## Errores de MATLAB corregidos en Python

Aprobados el 2026-11-30. **Los archivos de MATLAB no se modificaron**; las referencias de las pruebas usan copias temporales corregidas (`tests/matlab/use_corrections.m`).

| Dónde | Error | Corrección en Python |
|---|---|---|
| `Index_SPI.m` | La suma mensual usa `y == y(i)` (año del *registro* `i`): con datos diarios repetía el primer año. | Cada bloque usa su año. |
| `ClipInfo.m` (`georefpostings`) | Las capas recortadas declaran un píxel `n/(n−1)` veces más ancho que el real. | Al leer el proyecto se recupera el píxel real (coincide con el de la base). |
| `Plot_TS_SWY.m` | Recarga y almacenamiento se dividían siempre por 10. | Se dividen por los años de la serie. |
| `Porfolio_CR.m` | La tercera etapa reutilizaba el número de píxeles de la anterior. | Se recalcula, como en `Porfolio_CR_V2.m`. |
| `Porfolio_CR.m` | El límite al área de la cuenca mezclaba unidades. | Se limita a los píxeles que caben en la cuenca. |
| `Porfolio_CR.m` y `Porfolio_CR_V2.m`, etapa de conservación (aprobada el 2026-12-03) | `(LULC == 2) ~= (LULC_BaU == 2)` también tomaba píxeles que no son bosque hoy pero sí en BaU: quedan como bosque igual que la línea base, no dan beneficio y gastan área del portafolio. | Solo bosque de hoy que se pierde en BaU: `(LULC == 2) & (LULC_BaU ~= 2)`. |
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
- Con la corrección de la etapa de conservación (2026-12-03), la cuenca solo tiene 16 píxeles de bosque que se pierde en BaU: **150 ha**, no las 235 de la etapa anterior (−36 %) ni las 249 que mostraba MATLAB. Son un subconjunto de los 24 píxeles que guardó la app MATLAB, con los mismos valores. MATLAB con la corrección (`use_corrections.m`) da el mismo resultado; las referencias se regeneraron el 2026-12-04 con el `Project_Dummy` original restaurado. CR escorrentía, recarga y almacenamiento no cambian en las pruebas.

## Posibles errores en MATLAB (pendientes de decisión)

La app los reproduce. Cada uno cambia un método y necesita confirmación.

| # | Dónde | Observación | Efecto |
|---|---|---|---|
| 1 | Botón GGI5 | Calcula "sin proyecto − con proyecto": un aumento de inundación da negativo. | Signo. |
| 2 | Botón GGI7 | Resta la evaporación (mm/1000) a un volumen, sin multiplicar por área. | Pérdida casi nula. |
| 3 | `Index_SPI.m` (elección de distribución) | Con 10 datos por mes, la distribución de menor RMSE puede dar valores extremos. En `Project_Dummy`, enero de 2021 (44 mm, apenas sobre el segundo mayor, 43 mm) da SPI 6.2 con Pareto generalizada. | La gráfica y la clase de sequía pueden ser poco creíbles. |
| 4 | `ClipInfo.m`, área de humedales (**reproducido en la creación de cuencas**) | En `Project_Dummy` da 4784 ha (62 % de la cuenca) aunque la cobertura solo tiene bosque y agricultura; en la cuenca de 17 km² de ese punto da **1944 ha, más que la propia cuenca**. La base guarda 127 en gran parte de esa zona (¿código sin dato?) y cada píxel original se suma 9 veces tras remuestrear. Falta confirmar las unidades de `Lakes`. | El reporte sobrestima los humedales. |
| 5 | Recarga (A-15) | En la gráfica mensual de `Project_Dummy` la recarga es cero de 2013 a mediados de 2020 en ambos escenarios. Por revisar si es esperado. | Indicador de recarga. |
| 6 | `CN_With_AgriPrac.m` en zonas muy secas | Un píxel del portafolio que no genera escorrentía con la lluvia del percentil 95 queda sin CN (`interp1` fuera de rango) y sale del promedio. En una cuenca de prueba de `SA_7` (percentil 95: 13.6 mm), 9 de 25 píxeles quedan fuera, el CN "con proyecto" supera al de "sin proyecto" y **AP1 da negativo**. | AP1 negativo o mal estimado en zonas áridas. |

Dos detalles de formato del reporte sí se corrigieron porque no cambian resultados: las filas HTML se cierran con `</tr>`, y `Report.csv` ya no corre las columnas cuando no se incluye el carbono (quedan ceros).

## Cambios de la interfaz frente a MATLAB (no cambian resultados)

- Los valores escritos y los resultados se guardan en el proyecto.
- Las tablas de fracciones (GGI2 y WASH) se escriben en un campo separado por `;`.
- Los campos sin valor o fuera de los límites de MATLAB muestran un mensaje.
- Los campos que el usuario escribe empiezan con el valor inicial de `config/texts` (`default`) mientras no se hayan guardado. Se había perdido al retirar la interfaz clásica y se restituyó el 2026-12-09. AP2 empieza con 1 recarga por año: es el valor más conservador que aún da beneficio, porque el resultado crece en proporción a ese número.
- Se quitó el campo *TNC acres*, que no intervenía en ningún cálculo.
- Si un portafolio no puede elegir ningún píxel (cuenca sin área disponible, o área menor que un píxel), se muestra un mensaje en lugar de calcular sobre un portafolio vacío.
- AP3 y GGI6 (A-13): la escorrentía post-proyecto ya no sale de la base de datos y la ingresa el usuario. MATLAB la calculaba con el CN **sin** actividades, que no es post-proyecto. Se aplican los límites del apéndice: `IIA ≤ TIN`, `TIN > 0` (MATLAB pedía ≥ 1, lo que impedía metas de concentración como 0.05 mg/L), `NL` entero de 1 a 4 y `NA` entero ≤ `NL`. Aprobado el 2026-12-03.
- Límites más estrictos que en MATLAB: CN > 0; enteros en desafíos, recargas, inundaciones, llenados y beneficiarios; marchitez ≤ capacidad de campo ≤ saturación en el análisis estacional; profundidad de raíces > 0. La página no deja calcular mientras un valor no los cumpla.
- Los valores de la base que dependen del portafolio (número de curva con prácticas y con conservación, CO2e con prácticas) siguen el área elegida en el mapa antes de calcular. En MATLAB, primero se creaba el portafolio con su botón y después se pedía el valor. La fórmula es la misma.
- *Choose CSV…* revisa la serie al elegirla y rechaza la que no tenga el formato de `P.csv`. MATLAB aceptaba cualquier CSV de 4 columnas, revisaba al calcular y cambiaba vacíos y negativos por cero. Al calcular se sigue leyendo como en MATLAB (`read_time_series`), así que los resultados no cambian. La serie elegida se copia al proyecto.
- La pantalla *Basin* añade información que MATLAB no tenía: países, coberturas hoy y futuras, y clima (pestañas *Overview*, *Land cover* y *Climate*; ver [interfaz.md](interfaz.md)).
- *Edit basin* (como en MATLAB) vuelve a delimitar la cuenca del proyecto. La delimitación es un borrador hasta pulsar *Save and clip database*, que pide confirmación y borra los resultados ([interfaz.md](interfaz.md)).

## Pendiente

- Probar la app con proyectos propios y en el PC de un colega.
- Confirmar el umbral de ríos y la diferencia de redes de drenaje ([cuencas.md](cuencas.md)). Las regiones ya se probaron todas, incluido el meridiano 180.
- Decidir los posibles errores de MATLAB de la tabla anterior.
- Probar `install.bat` en el PC de un colega (en este PC se probó en una carpeta aislada).

## Limitaciones del asistente

- Usa un modelo pequeño (`qwen3:4b` por defecto desde el 2026-12-01; antes `qwen3:8b`): puede redactar con errores o confundir detalles. Las explicaciones deben contrastarse con el método de la pestaña.
- `qwen3:4b` siempre razona antes de responder: con `think` apagado, el razonamiento aparece como respuesta. Por eso el modo *thinking* va activado.
- Responde en 15–130 s en este PC (mediana 37 s en la batería de 19 preguntas); la primera respuesta tarda más porque carga el modelo.
- La revisión de cifras detecta números que no están en los datos, no errores de interpretación.
- Fallos conocidos (batería del 2026-12-01, 17/19):
  - A veces no llama a la herramienta aunque sea la única disponible: explicó cómo se eligió el CN con prácticas sin leer el 24.5 % de `tool/parameters.md`.
  - A veces resta cifras por su cuenta (cambio del CN) en lugar de usar `analyze_results`; la revisión de cifras lo avisa.
  - Puede atribuir una frase al autor equivocado (los 15 cm de raíces a Haberle & Svoboda, que dan 68 cm).

## Notas

- La interfaz clásica (customtkinter) se retiró el 2026-12-01; está en el historial de git.
- `docs/CLAUDE_anterior.md` es la copia del CLAUDE.md previo.
