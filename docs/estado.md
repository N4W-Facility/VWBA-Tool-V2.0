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
- **Asistente** local con Ollama: explica, resume, compara e interpreta; solo responde, no calcula.
- **Creación de cuencas** desde la base: región, delimitación con HydroSHEDS, recorte por bloques, cifras, series y mapa ([cuencas.md](cuencas.md)). Capas y cifras iguales a las de MATLAB para la misma cuenca.
- Verificado: 64 pruebas, recorrido de la interfaz web conectada (49 comprobaciones en dos tamaños) y prueba en la ventana real con proyecto, AP1 y una pregunta al asistente.

## Problemas de la aplicación

| Problema | Detalle |
|---|---|
| El `.exe` no abre en este PC | Windows respondió *Acceso denegado*. Causa probable: política de seguridad (sin confirmar). Consultar con TI. |
| `.exe` sin verificar | No se ha compilado desde que se añadieron `scipy` y `matplotlib`. Antes pesaba 216 MB. |
| Encabezado y pestañas | Las pestañas no tienen separación uniforme. |
| Precipitación de capa y de serie | En `Project_Dummy`, la capa `P` da en promedio unos 1,100 mm/año y la serie `P.csv` 1,288 mm/año (2013–2022). Deben ser fuentes o periodos distintos. La pestaña *Climate* usa la capa para las medias y la serie para la gráfica mensual. |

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
| Botón GGI5 (aprobada el 2026-12-09; antes, posible error n.º 1) | Calculaba "sin proyecto − con proyecto", al revés del Apéndice A-11: reconectar una llanura daba un beneficio negativo. Además usaba una sola área y un solo número de inundaciones para las dos condiciones. | `VWB = V con − V sin`, cada condición con su área, profundidad e inundaciones por año (sin proyecto puede ser 0). Los proyectos guardados copian su área e inundaciones a ambas condiciones y su resultado cambia de signo al abrirse (`project._upgrade_ggi5`). No va en `use_corrections.m`: es un botón de la app, no una función de `FUNCTIONS/`, y las referencias de MATLAB no lo calculan. |
| `Plot_TS_SWY.m`, almacenamiento estacional (aprobada el 2026-12-09) | Sumaba día a día el agua disponible del suelo en los días secos. El agua del suelo es una existencia, no un flujo: 1 mm más durante toda la temporada seca contaba como 1 mm por día. En `Project_Dummy` daba 3 964 042 m³/año, 15 veces la escorrentía que el proyecto evita en todo el año. | Promedio, en los días secos, del agua disponible ganada (SW − PMP) + la recarga ganada en esos días (que sí se suma, porque es un flujo). `Project_Dummy`: 22 484 m³/año. |
| `Plot_TS_SWY.m`, recarga y almacenamiento (aprobada el 2026-12-09) | Ponía en cero los días en que el proyecto da menos que la línea base antes de sumar, lo que infla el beneficio. | Diferencia neta (`VWB = con − sin`, como el Apéndice A-15). Sin cambio en `Project_Dummy`. |
| `CN_With_AgriPrac.m` (aprobada el 2026-12-09; antes, posible error n.º 6) | `interp1` dejaba en `NaN` los píxeles del portafolio sin escorrentía con la lluvia de diseño (P95): salían del promedio, que solo conservaba los CN altos. En una cuenca árida de `SA_7` (P95 13.6 mm), 9 de 25 píxeles; el CN con prácticas superaba al de sin prácticas y AP1 daba negativo. | Esos píxeles conservan su CN (no hay escorrentía que reducir). Una escorrentía reducida menor que la tabla toma el menor CN con escorrentía. Replicado en `use_corrections.m`. Sin cambio en `Project_Dummy`. |
| Área de los píxeles: `ClipInfo.m`, `Porfolio_AgriPrac.m`, `Porfolio_CR.m`, `CC_Avg.m`, `PWP_Avg.m`, `Smax_Avg.m` (aprobada el 2026-12-09) | Cada píxel valía `(cellsize × 110 567 m)²`, como si un grado de longitud midiera lo mismo en todas las latitudes (y ni en el ecuador mide 110 567 m). Sobrestima el área lejos del ecuador: +12.8 % en `Project_Dummy` (28.7° N), +41 % a 45°, el doble a 60°. | Área real de cada píxel sobre el elipsoide WGS84 (`numeric.cell_areas_m2`, `raster.cell_areas`), en la cuenca, el portafolio (se toman los píxeles cuya área acumulada cabe en el área pedida) y el contenido de agua del suelo. Los proyectos guardados recalculan el área de la cuenca desde `LULC.tif` al abrirse y borran los resultados que dependen de ella (`project._upgrade_area`, `basin.area_basis = "wgs84"`). Replicado en `use_corrections.m` (`RealPixelArea`). |
| Promedios de la cuenca: `CN_Without_AgriPrac.m`, `CN_With_AgriPrac.m`, `CN_With_CR.m`, `Ks_Avg.m`, `BD_Without_AgriPrac.m`, `Processing_TS_CS.m` (aprobada el 2026-12-09) | Promedio simple de los píxeles, aunque tienen áreas distintas. | Promedio ponderado por el área real de cada píxel (`numeric.nanmean(x, weights)`). En `Project_Dummy` cambia el CN en la 5.ª cifra. Replicado en `use_corrections.m` (`AreaMean`). |
| Carbono del reporte: peso de cada país (`CreateReport.m`, aprobada el 2026-12-09) | `groupcounts` de `Countries.tif`: cada país pesa por su número de píxeles, que en grados no tienen la misma área. | `carbon_mitigation(..., pixel_areas)` pesa con el área real de cada píxel (`raster.cell_areas`). Solo cambia en cuencas que cruzan países. No va en `use_corrections.m`: la referencia sintética no tiene coordenadas y conserva el conteo (`pixel_areas=None`). |
| Área de humedales: capa `Lakes` y `ClipInfo.m` (aprobada el 2026-12-09; antes, posible error n.º 4) | La capa `Lakes` se armó sumando las clases 1 y 4–33 de GLWD v2 (*area by class*, ha × 10), pero al pasar de 15″ a 30″ se tomó la celda de arriba a la izquierda de cada 2 × 2 (no la suma) y se guardó en 8 bits con signo, que topa en 127 (12.7 ha). Además `ClipInfo.m` la remuestrea a la malla de la cobertura (~9 copias de cada celda) antes de sumar. Las clases se recuperaron comparando con GLWD v2: coinciden en 9 383 267 de 9 383 276 celdas de `AS_2` y en 8 regiones. | Capa nueva `Wetlands/Wetland_<REGIÓN>.tif` (`tools/build_wetlands.py`): porcentaje × 100 de cada celda cubierto por humedal, a 15″. Área = Σ densidad × área real de cada celda con centro en la cuenca, en la malla de la propia capa (`basin/wetlands.py`). Los proyectos guardados se actualizan al abrirse si la base tiene la capa (`basin.lakes_basis = "glwd2"`). Sin la capa se usa el método anterior. No va en `use_corrections.m`: MATLAB no tiene esta capa. |
| Balance de suelo de A-15: `Method_A15.m` y `SWY_Metrics.m` (aprobada el 2026-12-09; antes, posible error n.º 5) | Restaba la ETP completa cada día aunque el suelo estuviera seco, y si quedaba negativo lo ponía en 0 (por debajo del punto de marchitez). Restaba además la intercepción, que es parte de la misma ETP. Con el suelo saturado recargaba toda el agua del día, no solo el exceso. Solo percolaba los días con lluvia (`R = I/(Smax − CC) × K`, con van Genuchten n = 1.56 fijo). La escorrentía salía de la lluvia bruta. El balance no cerraba: en `Project_Dummy` sobraban unos 135 mm/año, el suelo se vaciaba entre 20 y 100 días por año y la recarga era cero de 2013 a mediados de 2020. | Ecuaciones de SWAT, la referencia del apéndice (`methods/a15_recharge.py`): escorrentía de `P − CS`; ET real = `(ETP − CS)⁺ × k`, con `k` de FAO-56 entre CC y PMP, sin bajar de PMP; recarga = exceso sobre saturación + percolación diaria `(SW − CC)⁺ × (1 − e^(−Ks/(Smax − CC)))`; arranque con el estado tras el primer año. El balance cierra cada día (prueba `SoilWaterBalance`). Los resultados guardados de CR recarga y almacenamiento se borran al abrir el proyecto (`project.A15_BALANCE`). |
| Cambio de malla de capas finas: `ClipInfo.m` (aprobada el 2026-12-09) | Todas las capas pasaban a la malla de la cobertura (10″) por vecino más cercano. En `SG` y `Soil_Depth`, que están a 7.5″, cada píxel tomaba una sola de las celdas que lo cubren y descartaba las demás. | `SG` con la clase de mayor área y `Soil_Depth` con el promedio ponderado por el área cubierta (`basin/grid.py`, `Source.aggregate`). Las demás capas son iguales o más gruesas que la cobertura y no cambian. En `Project_Dummy` no cambia ningún píxel (la profundidad queda topada en 500 mm y el grupo de suelo coincide). Solo afecta a cuencas nuevas. |
| Series de P y ETP: `Processing_TS_P.m`, `Processing_TS_ETP.m` (aprobada el 2026-12-09) | Promedio simple de las celdas cuyo centro cae en el rectángulo que encierra la cuenca, ensanchado de 0.05° en 0.05° hasta encontrar una. Una celda que solo toca una esquina del rectángulo pesa igual que una que contiene casi toda la cuenca, y una celda que cubre parte de la cuenca queda fuera si su centro no está en el rectángulo. | Promedio de las celdas que tocan la cuenca, ponderado por el área real de la cuenca dentro de cada una (`basin/series.py`). Un día sin dato en una celda la deja fuera solo ese día. En `Project_Dummy` no cambia: la cuenca cabe en una celda. Solo afecta a cuencas nuevas; los proyectos guardados conservan sus series. |
| Botón GGI7 (aprobada el 2026-12-09; antes, posible error n.º 2) | Restaba la evaporación en metros (mm/1000) a un volumen, sin multiplicar por un área: la pérdida era casi nula. Además, la base llenaba el área de captación con el área de toda la cuenca, y el Apéndice A-4 pide el área que drena a la intervención. | Evaporación = `mm / 1000 × superficie de agua de la intervención [ha] × 10000` (campo nuevo). El área de captación la escribe el usuario. En los proyectos guardados sin evaporación el resultado no cambia (superficie 0); con evaporación, el resultado se borra para que se recalcule (`project._upgrade_ggi7`). Tampoco va en `use_corrections.m`, por la misma razón que GGI5. |

### Efecto en `Project_Dummy`

| Indicador (m³) | MATLAB original | App corregida | Cambio |
|---|---|---|---|
| AP1 | 120 183 | 126 550 | +5.3 % |
| AP2 | 5 314 | 6 323 | +19 % |
| CR escorrentía evitada | 269 898 | 239 149 | −11 % |
| CR recarga | 5 803 | 43 142 | ×7.4 (711 antes de corregir el balance de A-15) |
| CR almacenamiento estacional | 8 498 857 | 43 449 | −99.5 % (19 918 antes de corregir el balance de A-15; 3 964 042 antes de las demás correcciones del 2026-12-09) |
| Área de la cuenca | 7 725.69 ha | 6 846.16 ha | −11.4 % |
| Lagos y humedales (reporte) | 4 783.5 ha | 2 796.1 ha | −42 % (capa `Wetlands`; [datos.md](datos.md)) |

- CR recarga y almacenamiento cambian sobre todo por el balance de A-15: con el balance que cierra hay recarga los 10 años (antes, 3), y el suelo vuelve rápido a capacidad de campo en ambos escenarios. Por eso el agua extra que deja la conservación sale como recarga, y el almacenamiento queda casi igual a la recarga (+307 m³ de agua en el suelo).
- AP1 y AP2 cambian por el píxel real: 579 ha son 69 píxeles de su área real (61 con el píxel estirado de `ClipInfo.m`, 54 con el de MATLAB). Recarga y almacenamiento, por el SPI y el píxel.
- CR escorrentía, recarga y almacenamiento bajan con el área real de la cuenca (−11.4 %), porque son lámina × área. AP1 casi no cambia: el área baja, pero 579 ha son más píxeles.
- El portafolio de conservación sigue limitado a 16 píxeles: 133 ha de área real (150 con el área de MATLAB).
- Capacidad de campo, punto de marchitez y `Smax` bajan 5.5 %.
- Con la corrección de la etapa de conservación (2026-12-03), la cuenca solo tiene 16 píxeles de bosque que se pierde en BaU: **150 ha**, no las 235 de la etapa anterior (−36 %) ni las 249 que mostraba MATLAB. Son un subconjunto de los 24 píxeles que guardó la app MATLAB, con los mismos valores. MATLAB con la corrección (`use_corrections.m`) da el mismo resultado; las referencias se regeneraron el 2026-12-04 con el `Project_Dummy` original restaurado. CR escorrentía, recarga y almacenamiento no cambian en las pruebas.

## Posibles errores en MATLAB (pendientes de decisión)

La app los reproduce. Cada uno cambia un método y necesita confirmación.

| # | Dónde | Observación | Efecto |
|---|---|---|---|
| 3 | `Index_SPI.m` (elección de distribución) | Con 10 datos por mes, la distribución de menor RMSE puede dar valores extremos. En `Project_Dummy`, enero de 2021 (44 mm, apenas sobre el segundo mayor, 43 mm) da SPI 6.2 con Pareto generalizada. | La gráfica y la clase de sequía pueden ser poco creíbles. **Decisión del 2026-12-09: no se corrige** (los meses secos, SPI < 0, no cambian). |

Dos detalles de formato del reporte sí se corrigieron porque no cambian resultados: las filas HTML se cierran con `</tr>`, y `Report.csv` ya no corre las columnas cuando no se incluye el carbono (quedan ceros).

## Cambios de la interfaz frente a MATLAB (no cambian resultados)

- Los valores escritos y los resultados se guardan en el proyecto.
- Las tablas de fracciones (GGI2 y WASH) se escriben en un campo separado por `;`.
- Los campos sin valor o fuera de los límites de MATLAB muestran un mensaje.
- Los campos que el usuario escribe empiezan con el valor inicial de `config/texts` (`default`) mientras no se hayan guardado. Se había perdido al retirar la interfaz clásica y se restituyó el 2026-12-09. AP2 empieza con 1 recarga por año: es el valor más conservador que aún da beneficio, porque el resultado crece en proporción a ese número.
- WCN5: la cobertura de especies invasoras se muestra como fracción de 0 a 1. MATLAB la rotulaba «Invasive species cover (%)», pero su campo solo acepta valores de 0 a 1 y los multiplica tal cual, sin dividir por 100.
- Se quitó el campo *TNC acres*, que no intervenía en ningún cálculo.
- Si un portafolio no puede elegir ningún píxel (cuenca sin área disponible, o área menor que un píxel), se muestra un mensaje en lugar de calcular sobre un portafolio vacío.
- AP3 y GGI6 (A-13): la escorrentía post-proyecto ya no sale de la base de datos y la ingresa el usuario. MATLAB la calculaba con el CN **sin** actividades, que no es post-proyecto. Se aplican los límites del apéndice: `IIA ≤ TIN`, `TIN > 0` (MATLAB pedía ≥ 1, lo que impedía metas de concentración como 0.05 mg/L), `NL` entero de 1 a 4 y `NA` entero ≤ `NL`. Aprobado el 2026-12-03.
- Límites más estrictos que en MATLAB: CN > 0; enteros en desafíos, recargas, inundaciones, llenados y beneficiarios; marchitez ≤ capacidad de campo ≤ saturación en el análisis estacional; profundidad de raíces > 0. La página no deja calcular mientras un valor no los cumpla.
- Los valores de la base que dependen del portafolio (número de curva con prácticas y con conservación, CO2e con prácticas) siguen el área elegida en el mapa antes de calcular. En MATLAB, primero se creaba el portafolio con su botón y después se pedía el valor. La fórmula es la misma.
- *Choose CSV…* revisa la serie al elegirla y rechaza la que no tenga el formato de `P.csv`. MATLAB aceptaba cualquier CSV de 4 columnas, revisaba al calcular y cambiaba vacíos y negativos por cero. Al calcular se sigue leyendo como en MATLAB (`read_time_series`), así que los resultados no cambian. La serie elegida se copia al proyecto.
- La pantalla *Basin* añade información que MATLAB no tenía: países, coberturas hoy y futuras, y clima (pestañas *Overview*, *Land cover* y *Climate*; ver [interfaz.md](interfaz.md)).
- Las series diarias de P y ETP de las cuencas nuevas se leen de `P/Daily` y `ETP/Daily` (netCDF por año desde las fuentes originales; [datos.md](datos.md)), no de `P.mat` ni `ETP.mat`. Es la misma malla y la misma selección de celdas; solo cambia el redondeo: los `.mat` estaban redondeados a 0.01 mm y los originales no, así que la serie cambia como máximo 0.005 mm/día. Los proyectos ya creados no cambian. 2026-12-09.
- *Edit basin* (como en MATLAB) vuelve a delimitar la cuenca del proyecto. La delimitación es un borrador hasta pulsar *Save and clip database*, que pide confirmación y borra los resultados ([interfaz.md](interfaz.md)).

## Ampliaciones según los apéndices

Opciones de los apéndices oficiales (`../References/`) que MATLAB no tenía. Se añadieron sin cambiar el método de MATLAB, que sigue siendo el método por defecto y da el mismo resultado. Los proyectos guardados antes se abren con ese método.

| Actividad | Apéndice | Qué se añadió (aprobado el 2026-12-09) |
|---|---|---|
| WASH – Volumen provisto | A-3 | Selector de método: beneficiarios (MATLAB), medido, capacidad del sistema y cosecha de lluvia. Tope opcional por capacidad de suministro (beneficiarios) y por oferta de lluvia disponible (cosecha). Días por año con máximo de 366. |
| WASH – Volumen tratado | A-6 | El volumen anual puede ser medido (MATLAB), por capacidad de diseño o por beneficiarios (22 L/persona/día por defecto), con tope opcional por capacidad de diseño. |
| GGI1 – Volumen capturado | A-5 | Métodos de restauración o protección de cuerpos de agua: área × profundidad (con − sin proyecto) y volumen de sedimento retirado. |
| GGI2 – Volumen tratado | A-6 | Los mismos métodos que WASH – Volumen tratado. |
| GGI3 – Volumen provisto | A-3 | Los mismos métodos que WASH – Volumen provisto, con los límites de MATLAB (≥ 1 beneficiario, ≥ 1 día) y máximo de 366 días. |
| GGI4 – Hábitat | A-12 | Caudal mínimo y duración propios de cada condición (`Q con × días con − Q sin × días sin`). |
| GGI7 – Recarga | A-4 | Área de captación opcional (sin ella, capturado = potencial), recarga sin proyecto opcional, y los métodos de humedal (área encharcada × infiltración × días) y de almacenamiento subterráneo (área × cambio de espesor saturado × rendimiento específico). |

Fórmulas en [metodos.md](metodos.md#wash). La oferta de lluvia la escribe el usuario: el apéndice no da un coeficiente de escorrentía para calcularla desde la precipitación del proyecto.

## Beneficios de calidad del agua (WQBA), 2026-12-10

Programados los métodos D-1 a D-7 de la guía WQBA ([metodos.md](metodos.md#beneficios-de-calidad-del-agua-wqba)). Los datos los escribe el usuario. Cada proyecto elige qué beneficios contabiliza: volumétricos (VWBA), de calidad (WQBA) o ambos. Un proyecto solo WQBA no necesita cuenca ni base de datos.

Erratas de la guía y cómo se resolvieron:

| Dónde | Errata | En la app |
|---|---|---|
| D-2, factor de conversión | El texto dice 2.2266×10⁻¹ (mg/L) y 2.2266×10⁻⁴ (µg/L); el ejemplo usa 2.266×10⁻⁴ | Se calcula en SI con factores exactos (1 µg/L·acre·in = 2.2662×10⁻⁴ lb) |
| D-2, ejemplo del cobre | Rv sin proyecto = 0.34; la suma da 0.3435 | Se usa el valor exacto: 1.389 lb/año en vez de 1.35 |
| D-3, carga ligada al sedimento | `(A_pre·PF_pre) − (A_post·PF_pre)` | Un solo PF para las dos condiciones (la guía dice que el PF no suele cambiar) |
| D-5, sitio de control | `C_control` en los dos términos | El término del proyecto usa `C_proyecto` |
| D-6 | «a separate simulation for without-project conditions» (dos veces *without*) | La segunda corrida es la condición con proyecto |
| D3.1, ejemplo | Con C de 0.003 a 0.001 y P de 1 a 0.45, el sedimento debería bajar al 15 % (48.4 → 7.3 t), no a 3.4 t | No se usa como prueba (faltan R, K y LS); solo se verifica el factor de fósforo |

Wiki (2026-12-10): grupo *Water quality* con una página general y una por método (D-1 a D-7), con las mismas secciones que las de VWBA y ejemplos calculados por la app. La tarjeta del método y las ecuaciones del editor salen de esas páginas. El asistente conoce los métodos (`assistant/knowledge.py`).

Corregido (2026-12-10): en D-3, el factor C de la USLE usaba los campos de concentración (`c_a`/`c_b`, en mg/L y sin máximo). Ahora tiene sus campos (`cover_a`/`cover_b`, de 0 a 1). Un beneficio D-3 guardado antes conserva su resultado; al editarlo hay que escribir C de nuevo.

Reporte (2026-12-10): un solo reporte con secciones según los marcos. Con WQBA trae la tabla de beneficios elegidos (resultado, sin los valores escritos) y los totales de carga; un proyecto solo WQBA tiene reporte sin cuenca ni base (sin `Report.csv`, con los logos de la app).

Pendiente de WQBA:

- Participación del financiador (% del costo), que usan los ejemplos de la guía: no se pide todavía.

## Pendiente

- Probar la app con proyectos propios y en el PC de un colega.
- Confirmar el umbral de ríos y la diferencia de redes de drenaje ([cuencas.md](cuencas.md)). Las regiones ya se probaron todas, incluido el meridiano 180.
- Decidir los posibles errores de MATLAB de la tabla anterior.
- Distribuir la capa `Wetlands/` a quienes tengan la base: se genera con `tools/build_wetlands.py` desde GLWD v2 (`../datos/GLWD_v2/`, 1.6 GB).
- Probar `install.bat` en el PC de un colega (en este PC se probó en una carpeta aislada).

## Limitaciones del asistente

- Usa un modelo pequeño (`qwen3:4b` por defecto desde el 2026-12-01; antes `qwen3:8b`): puede redactar con errores o confundir detalles. Las explicaciones deben contrastarse con el método de la pestaña.
- `qwen3:4b` siempre razona antes de responder: con `think` apagado, el razonamiento aparece como respuesta. Por eso el modo *thinking* va activado.
- Responde en 17–98 s en este PC (mediana 44 s en la batería de 29 preguntas del 2026-12-09); la primera respuesta tarda más porque carga el modelo.
- Solo responde: no calcula ni cambia el proyecto. La app elige qué datos lee el modelo según las palabras de la pregunta; si una pregunta no nombra la actividad ni el tipo, usa la pestaña abierta y la comparación de resultados.
- La revisión de cifras detecta números que no están en los datos (ni son la diferencia o el cociente de dos de ellos), no errores de interpretación.
- Fallos conocidos (batería del 2026-12-09, 28/29):
  - Una pregunta sobre un bloque entero ("cada práctica agrícola") recibe solo la actividad de la pestaña abierta.
  - Puede atribuir una frase al autor equivocado (los 15 cm de raíces a Haberle & Svoboda, que dan 68 cm).

## Notas

- La interfaz clásica (customtkinter) se retiró el 2026-12-01; está en el historial de git.
- `docs/CLAUDE_anterior.md` es la copia del CLAUDE.md previo.
