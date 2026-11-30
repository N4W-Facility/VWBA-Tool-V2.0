# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Proyecto

Homologación a Python (`customtkinter` + `numpy`) de una app MATLAB AppDesigner: *Volumetric Water Benefit Accounting & TNC Freshwater Metrics Estimation* (The Nature Conservancy / Nature for Water Facility; autor MATLAB: Jonathan Nogales Pimentel).

**Objetivo:** traducir a Python la herramienta ya existente en `../01-Matlab/`.

- Los **métodos de cálculo no se cambian**: Python debe reproducir los de MATLAB. Si MATLAB parece tener un error, se documenta en `docs/estado.md` y se consulta antes de corregirlo.
- Lo **operativo** sí se puede mejorar (rendimiento, flujo de trabajo, manejo de datos, interfaz), siempre sin alterar los resultados.

Esta carpeta (`02-Python/`) es la aplicación y la raíz del repositorio git: todo lo de la app va aquí. Las carpetas vecinas son material del proyecto y no se versionan:

- `../01-Matlab/`: original, solo referencia. `FUNCTIONS/TopoToolbox/` es código de terceros: no leerlo.
- `../Screenshots/`: capturas de la app MATLAB.
- `../datos/`: base de datos de la herramienta MATLAB.

## Documentación

Escrita en español, clara y entendible. Al cambiar algo, actualizar en el mismo trabajo el documento que corresponda:

- `README.md`: instalación, uso, compilación y problemas frecuentes.
- `docs/metodos.md`: fórmulas y parámetros de cada sub-actividad.
- `docs/estado.md`: avance, pendientes y errores conocidos.

## Entorno

**La app es para Windows.** Claude Code se usa desde WSL: los comandos se escriben en bash, pero la app se ejecuta, valida y compila con los programas de Windows. El repositorio git es local, sin remoto; `.gitattributes` desactiva la conversión de finales de línea.

Desde esta carpeta:

```bash
MM=/mnt/c/Users/jonathan.nogales/AppData/Local/micromamba/micromamba.exe
PY=/mnt/c/Users/jonathan.nogales/micromamba/envs/meta/python.exe

"$MM" env create -y -f environment.yml    # una sola vez por PC
"$PY" -X utf8 main.py                     # abrir la app
```

Compilar (PyInstaller viene en `environment.yml`, no en `requirements.txt`):

```bash
"$PY" -m PyInstaller --noconfirm meta.spec    # genera dist/MetaVWBA.exe
```

## Pruebas y lint

No hay suite de tests ni configuración de lint en el repo.

```bash
# Casos de ejemplo del calculador (WCN1, AP3, GGI7)
"$PY" -X utf8 -m app.core.calculator

# Un solo método
"$PY" -X utf8 -c "from app.core import calculator as c; print(c.calculate('wcn1_withdrawal', {'flow_rate_ls': 10, 'duration_days': 365}, 0).volume_m3)"

ruff check app main.py                    # ruff de WSL
```

- Ejecutar siempre como módulo: `python app/core/calculator.py` falla por el import relativo.
- El calculador solo necesita `numpy`, así que para una prueba rápida sirve `python3 -B -m app.core.calculator` en WSL. La validación final es en Windows.

## Arquitectura

Flujo de un cálculo: `ResultBar` (botón) → `AppWindow._on_calculate` → vista activa (`get_active_subactivity`, `get_inputs`) → `calculator.calculate(clave, inputs, tnc_acres)` → `ResultBar.set_result`.

- **UI dirigida por datos.** Cada vista en `app/ui/views/` solo declara `config_key`; `BaseView` lee `config/texts/<config_key>.json` y arma selector, `InputPanel` y `MethodPanel`. Un cambio de layout en `base_view.py` afecta las cuatro vistas.
- Las vistas se crean todas al inicio, apiladas en la misma celda; cambiar de tab es `tkraise()`.
- `app/core/` no depende de la UI. Resultado siempre en **m³/yr**, como en MATLAB.
- `config/theme.json` es la única fuente de colores, fuentes y medidas.

### Contratos entre archivos

- **Nueva sub-actividad:** entrada en `subactivities` del JSON + función en `calculator.py` + registro en el diccionario `handlers` de `calculate()`.
- Las claves de `inputs[]` y `method` del JSON deben coincidir con los campos de `InputField` y `MethodInfo` (`app/core/models.py`), porque se cargan con `**dict`. Cada handler lee los inputs por su `key`.
- **Los errores son silenciosos:** una sub-actividad sin handler, un input con clave mal escrita o un texto no numérico terminan en `0` sin aviso. Verificar claves al añadir o renombrar.
- **Nueva vista:** JSON + subclase de `BaseView` + `NAV_ITEMS` en `components/tab_nav.py` + `view_classes` en `app_window.py`.

### Rutas y empaquetado

Toda ruta y lectura de JSON pasa por `app/core/paths.py` (`THEME`, `CONFIG_DIR`, `load_json`): resuelve `sys._MEIPASS` en el binario y fuerza UTF-8, necesario en Windows. No usar `Path(__file__).parents[N]` en la UI. Una carpeta nueva de recursos debe añadirse a `datas` en `meta.spec`.

## Referencia MATLAB

Las fórmulas están en `../01-Matlab/FUNCTIONS/Method_A*.m` y en los callbacks de `CODES/App_1_VWBA_Tools.mlapp`. El `.mlapp` es un ZIP con el código en `matlab/document.xml`:

```bash
python3 -m zipfile -e ../01-Matlab/CODES/App_1_VWBA_Tools.mlapp /tmp/App_1    # código en /tmp/App_1/matlab/document.xml
```

Antes de dar por equivalente un método, compararlo con su callback: no todos coinciden (ver `docs/estado.md`).
