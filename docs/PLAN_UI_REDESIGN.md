> **Reemplazado** por [`interfaz.md`](interfaz.md): la interfaz pasará a web. Se conserva como historial.

# Plan: Rediseño UI — Meta VWBA App

**Stack:** Python · customtkinter · `config/theme.json`  
**Ejecutar:** `cd 02-Python && python main.py`

---

## Diagnóstico

| Problema | Causa raíz | Impacto visual |
|---|---|---|
| Dropdown "de los 80" | `CTkOptionMenu` tiene botón-flecha chunky separado | Alto |
| Sidebar ocupa 200px | Nav vertical con texto de 2 líneas | Alto — roba espacio al contenido |
| Paneles sin jerarquía | Cards sin header, sin separación visual | Medio |
| Tipografía pequeña y plana | `size_body=12`, sin escalas claras | Medio |
| Footer apretado | Padding insuficiente, result display pequeño | Bajo-medio |

---

## Fase 1 — Theme: nueva escala tipográfica y tokens de spacing

**Archivo:** `config/theme.json`

**Cambios:**
```json
"fonts": {
  "family":       "Segoe UI",
  "size_display": 22,
  "size_title":   16,
  "size_heading": 14,
  "size_body":    13,
  "size_label":   12,
  "size_small":   11
},
"layout": {
  "tab_height":       48,
  "footer_height":    64,
  "corner_radius":    10,
  "corner_radius_sm": 6,
  "padding":          20,
  "padding_sm":       12,
  "input_height":     36,
  "panel_gap":        12
}
```

**Nuevos tokens de color:**
```json
"tab_active_bg":   "#0B5E6E",
"tab_active_text": "#FFFFFF",
"tab_idle_bg":     "transparent",
"tab_idle_text":   "#6B6B6B",
"panel_header_bg": "#F0F5F6",
"divider":         "#E2E8EA",
"input_focus":     "#0B5E6E"
```

**Verificación:** `python -c "from app.core.paths import THEME; print(THEME['fonts'])"` — sin error.

---

## Fase 2 — Navegación: sidebar → tabs horizontales

**Archivo:** `app/ui/components/tab_nav.py` (NUEVO, reemplaza `sidebar.py`)  
**Archivo:** `app/ui/app_window.py` (adaptar grid)

**Motivación:** La app MATLAB original usa tabs horizontales. Libera ~200px de ancho para el contenido. Los labels de 2 líneas ("Green & Grey\nInfrastructure") no quedan bien en vertical.

**Diseño de `TabNav`:**
- `CTkFrame` horizontal con altura fija (`tab_height=48`), `fg_color=bg_sidebar`, `corner_radius=0`
- Un `CTkButton` por tab, `anchor="center"`, sin newlines en el label
- Estado activo: `fg_color=accent`, `text_color=#FFFFFF`, `font=(family, size_body, "bold")`
- Estado idle: `fg_color=transparent`, `text_color=text_secondary`, sin bold
- El frame de tabs ocupa `row=1, column=0, columnspan=2, sticky="ew"` (debajo del header)

**Labels de tabs (sin newlines):**
```python
NAV_ITEMS = [
    {"key": "agricultural",   "label": "Agricultural Practices"},
    {"key": "demand",         "label": "Demand Management"},
    {"key": "infrastructure", "label": "Green & Grey Infrastructure"},
    {"key": "conservation",   "label": "Land Conservation & Restoration"},
]
```

**Grid resultante en `app_window.py`:**
```
row=0  → Header        (col 0..1, sticky=ew)
row=1  → TabNav        (col 0..1, sticky=ew)
row=2  → Content       (col 0..1, sticky=nsew, weight=1)
row=3  → Footer        (col 0..1, sticky=ew)
```

**Anti-patrones:**
- NO usar `CTkTabview` — no permite estilo libre de los tabs
- NO usar `CTkSegmentedButton` — no soporta wrap y los labels largos se cortan

**Verificación:** Clic en cada tab → vista cambia, tab activo tiene fondo accent.

---

## Fase 3 — Sub-activity selector: reemplazar CTkOptionMenu

**Archivo:** `app/ui/views/base_view.py`

**Problema:** `CTkOptionMenu` renderiza un botón con flecha separada que parece widget Win32 antiguo.

**Solución — `CTkComboBox` estilizado:**
```python
dropdown = ctk.CTkComboBox(
    self,
    variable=self._dropdown_var,
    values=sa_labels,
    width=420,
    height=36,
    font=(F["family"], F["size_body"]),
    fg_color=C["bg_card"],
    border_color=C["border"],
    border_width=1,
    button_color=C["accent"],
    button_hover_color=C["accent_hover"],
    text_color=C["text_primary"],
    dropdown_fg_color=C["bg_card"],
    dropdown_text_color=C["text_primary"],
    dropdown_hover_color=C["bg_nav_active"],
    corner_radius=L["corner_radius_sm"],
    state="readonly",
    command=self._on_subactivity_change,
)
```

**Layout del selector:** Envolverlo en un frame con label "Sub-activity:" encima:
```
[Label: "Select sub-activity"]
[ComboBox ─────────────────── ▼]
```

**Anti-patrones:**
- NO usar `CTkOptionMenu` — es el widget que causó el problema
- `state="readonly"` evita que el usuario tipee texto libre

**Verificación:** El dropdown muestra lista limpia sin botón-flecha chunky separado.

---

## Fase 4 — InputPanel y MethodPanel: jerarquía visual y spacing

### InputPanel (`app/ui/components/input_panel.py`)

**Cambios:**
1. Agregar header de sección con ícono Unicode:
   ```python
   ctk.CTkLabel(self, text="⚙  Input Parameters",
                font=(F["family"], F["size_heading"], "bold"),
                text_color=C["accent"])
   ```
2. Layout de cada campo: label arriba a la izquierda, unidad como badge a la derecha del entry:
   ```
   [Label texto]
   [Entry ──────────────] [unit]
   ```
   - El badge de unidad es un `CTkLabel` con `fg_color=panel_header_bg`, `corner_radius=4`, `padx=6`
3. Separador sutil entre campos: `pady=(16, 0)` en el label.

### MethodPanel (`app/ui/components/method_panel.py`)

**Cambios:**
1. Header de sección con ícono:
   ```python
   ctk.CTkLabel(self, text="📖  Methodology",
                font=(F["family"], F["size_heading"], "bold"),
                text_color=C["accent"])
   ```
2. `wraplength` dinámico: NO usar valor fijo 340. Usar `self.winfo_width() - 32` via `bind("<Configure>", ...)` o un valor suficientemente amplio (500).
3. Links como botones pill:
   ```python
   ctk.CTkButton(self, text=f"↗  {link['label']}",
                font=(F["family"], F["size_label"]),
                fg_color=C["bg_nav_active"],
                text_color=C["accent"],
                hover_color=C["border"],
                height=28, corner_radius=14,
                command=lambda u=link["url"]: webbrowser.open(u))
   ```

**Anti-patrones:**
- NO usar `wraplength=340` fijo — se ve mal en pantallas más anchas.
- NO usar `ctk.CTkLabel` con `cursor="hand2"` y bind para links — usar `CTkButton` pill es más limpio.

**Verificación:** Panel izquierdo y derecho tienen headers visibles y consistent padding.

---

## Fase 5 — Header y ResultBar: refinamiento final

### Header (`app/ui/app_window.py → _build_header`)

**Cambios:**
1. Separar en dos columnas bien definidas: izquierda (Project label + entry), derecha (App title).
2. Añadir línea divisoria inferior (frame de 1px, `fg_color=divider`).
3. Aumentar `header_height` a `68`.
4. Project entry: `width=280`, placeholder "Project name…" en lugar de valor por defecto.

### ResultBar (`app/ui/components/result_bar.py`)

**Cambios:**
1. `footer_height=64` (ya en el theme).
2. TNC acres label + entry a la izquierda, Calculate button en el centro, resultado a la derecha (con `weight=1` en la columna del resultado).
3. Calculate button más ancho y prominente:
   ```python
   ctk.CTkButton(..., width=160, height=40,
                text="▶  Calculate",
                font=(F["family"], F["size_heading"], "bold"))
   ```
4. Resultado: número grande (`size_display=22`, bold) + unidad pequeña (`size_small`) en el mismo frame.

**Anti-patrones:**
- NO usar `pack()` dentro del result_frame — mantener `grid` consistente.

**Verificación:** Footer visualmente balanceado; resultado legible a distancia.

---

## Orden de ejecución

```
Fase 1 → Fase 2 → Fase 3 → Fase 4 → Fase 5
theme    tabs     dropdown  paneles  header+footer
```

Cada fase es independiente y testeable con `python main.py` al finalizar.

---

## Archivos a modificar / crear

| Archivo | Acción |
|---|---|
| `config/theme.json` | Modificar |
| `app/ui/components/tab_nav.py` | CREAR (nuevo) |
| `app/ui/app_window.py` | Modificar (grid + TabNav) |
| `app/ui/views/base_view.py` | Modificar (CTkComboBox + layout) |
| `app/ui/components/input_panel.py` | Modificar (header + unit badge) |
| `app/ui/components/method_panel.py` | Modificar (header + link pills) |
| `app/ui/components/result_bar.py` | Modificar (layout + tamaños) |
| `app/ui/components/sidebar.py` | **ELIMINAR** (reemplazado por tab_nav.py) |
