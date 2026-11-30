# Volumetric Water Benefit Accounting & TNC Freshwater Metrics Estimation

Aplicación de escritorio para Windows que calcula **beneficios volumétricos de agua** (en m³/año) de actividades de conservación y gestión del agua. Es la versión en Python de una herramienta hecha en MATLAB para The Nature Conservancy / Nature for Water Facility.

## Qué hace

Se elige una pestaña y una sub-actividad, se escriben los parámetros y se pulsa **Calculate**.

| Pestaña | Sub-actividades |
|---|---|
| Agricultural Practices | AP1 a AP3 |
| Demand Management | WCN1 a WCN5 |
| Green & Grey Infrastructure | GGI1 a GGI7 |
| Land Conservation & Restoration | CR1 |

Las fórmulas y parámetros de cada una están en [docs/metodos.md](docs/metodos.md).

> **Antes de usar resultados reales:** algunos métodos no coinciden con el original en MATLAB o tienen errores conocidos. Revisar [docs/estado.md](docs/estado.md).

## Carpetas

Esta carpeta (`02-Python/`) contiene la aplicación y es la única con git.

| Carpeta | Contenido |
|---|---|
| `app/` | Código: cálculos (`core/`) e interfaz (`ui/`) |
| `config/` | Textos, parámetros y estilo |
| `docs/` | Estado del proyecto y métodos de cálculo |

Material del proyecto, junto a la aplicación y **sin versionar**:

| Carpeta | Contenido |
|---|---|
| `../01-Matlab/` | Herramienta original, referencia para la traducción |
| `../Screenshots/` | Capturas de la aplicación MATLAB |
| `../datos/` | Base de datos de la herramienta MATLAB |

## Preparar un PC nuevo

La aplicación corre en Windows. Los comandos se escriben en una terminal **WSL (bash)** y usan los programas de Windows. Si el usuario de Windows no es `jonathan.nogales`, cambiarlo en las rutas.

Requisito: micromamba instalado en Windows.

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
MM=/mnt/c/Users/jonathan.nogales/AppData/Local/micromamba/micromamba.exe

# Crea el entorno "meta" con Python y las librerías (una sola vez)
"$MM" env create -y -f environment.yml
```

## Uso diario

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
PY=/mnt/c/Users/jonathan.nogales/micromamba/envs/meta/python.exe

"$PY" -X utf8 main.py                    # abrir la aplicación
"$PY" -X utf8 -m app.core.calculator     # probar los cálculos
```

La prueba de cálculos debe mostrar:

```
WCN1 withdrawal:  315,360 m³/yr
AP3 nonpoint:     7,500 m³/yr
GGI7 infiltration: 2,800 m³/yr
```

Estos tres casos comprueban que el cálculo se ejecuta y da lo mismo que antes. No demuestran que las fórmulas sean científicamente correctas.

### PyCharm

Abrir `C:\WSL\Meta_VWBA\02-Python` y, en *Settings → Python → Interpreter → Add Interpreter → Select existing*, elegir:

`C:\Users\jonathan.nogales\micromamba\envs\meta\python.exe`

## Generar el ejecutable

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
"$PY" -m PyInstaller --noconfirm meta.spec
```

El resultado queda en `dist/MetaVWBA.exe` (unos 216 MB).

**Limitación en este PC (2026-11-30):** el `.exe` se genera, pero Windows respondió *Acceso denegado* al intentar abrirlo. La causa probable es una política de seguridad del equipo (no confirmada). Consultarlo con el área de TI antes de distribuirlo.

## Cambiar la aplicación

| Quiero cambiar… | Archivo |
|---|---|
| Textos, nombres de parámetros, valores por defecto | `config/texts/*.json` |
| Colores, fuentes, tamaños | `config/theme.json` |
| Una fórmula | `app/core/calculator.py` |
| La disposición de la pantalla | `app/ui/` |

Para **añadir una sub-actividad**:

1. Añadirla en el JSON de su pestaña.
2. Escribir su función en `calculator.py`.
3. Registrarla en el diccionario `handlers` de `calculate()`, con la misma clave del JSON.
4. Documentarla en `docs/metodos.md`.

Si el resultado sale `0` sin motivo, revisar que las claves del JSON y de `calculator.py` sean idénticas: la aplicación no muestra errores en ese caso.

## Guardar cambios con git

El repositorio es local (todavía no hay copia en GitHub, así que **no sirve como respaldo** si falla el disco).

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
git status                      # ver qué cambió
git diff                        # ver el detalle
git add -A                      # preparar todos los cambios
git commit -m "Describe el cambio"
git log --oneline               # ver el historial
```

## Problemas frecuentes

| Síntoma | Solución |
|---|---|
| `ModuleNotFoundError: customtkinter` | Se está usando el Python de WSL. Usar `"$PY"`. |
| `attempted relative import with no known parent package` | Ejecutar como módulo: `-m app.core.calculator`. |
| `"$PY": command not found` o ruta vacía | Volver a definir `PY=...` en esa terminal. |
