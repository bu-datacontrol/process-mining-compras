# Process Mining · Proceso de Compras (Procure-to-Pay)

**¿Por qué una solicitud de compra tarda 10 días en cerrarse si el trabajo efectivo suma menos de 12 horas?**

Este análisis reconstruye el proceso real de compras a partir de su *event log* del ERP con **PM4Py**. Lo compara con el proceso de referencia, mide dónde se pierde el tiempo y traduce los hallazgos a una **matriz de decisión cuantificada**, con tablas listas para **Power BI**.

> Datos **sintéticos**: 180 solicitudes de compra, 1.858 eventos, 10 actividades y 13 responsables, de enero a mayo de 2025.

### ▶ [Abrir el tablero interactivo](https://bu-datacontrol.github.io/process-mining-compras/)

Mapa del proceso, cuellos de botella, **simulador de mejoras** (cada palanca recalculada caso a caso) y explorador de solicitudes con su línea de tiempo.

📓 **[Ver el notebook completo](process_mining_compras.ipynb)**

![Simulador de mejoras del tablero](images/07_tablero_simulador.png)

---

## Resultados clave

| Indicador | Valor |
|---|---:|
| Lead time promedio | **10,0 días** (P90: 12,6) |
| Trabajo efectivo por caso | 11,4 horas |
| **Eficiencia de flujo** (trabajo / lead time) | **4,7 %** |
| Casos conformes al proceso de referencia | 70 % (fitness 0,97) |
| Casos con reproceso | 30 % (+1,4 días por caso) |

![Lead time y eficiencia de flujo](images/03_lead_time_eficiencia.png)

## Hallazgos

### 1. El proceso se cumple, pero es lento
Hay solo 5 variantes, y ninguna se salta pasos, cambia el orden ni omite controles. Las desviaciones son repeticiones de una actividad. **El problema no es de cumplimiento, sino de flujo.**

<p align="center"><img src="images/01_mapa_proceso_dfg.png" width="330" alt="Mapa del proceso descubierto"></p>

### 2. El cuello de botella es el traspaso entre áreas, no la actividad
Cada actividad toma ~1,5 horas, pero antes de cada una la solicitud espera ~24 horas. Con 9 traspasos por caso, **la espera explica el 95 % del lead time**. Optimizar una actividad aislada no mueve el resultado.

![Espera por traspaso](images/04_esperas_por_traspaso.png)

### 3. La automatización está a medias
El **ERP Bot** emite la orden de compra y cierra la orden en 0 minutos, pero la solicitud espera lo mismo que cuando lo hace un analista: 26 horas contra 25 (Mann-Whitney p = 0,51). Se automatizó la *tarea*, pero no el *disparador*, porque el bot procesa por lotes.

### 4. Los reprocesos son de diseño, no de personas
La **re-aprobación del jefe** afecta al 17 % de los casos y agrega +1,6 días. Ni la re-aprobación ni la tasa de reproceso difieren de forma significativa según el jefe, el solicitante, el cotizador, la bodega o el validador (chi-cuadrado, todos con p > 0,05). La causa probable son criterios de aprobación poco claros o solicitudes incompletas.

![Costo de los reprocesos](images/05_costo_reprocesos.png)

## Matriz de decisión

Cada palanca se calculó **caso a caso sobre los datos**, eliminando el tiempo que ataca. La excepción es el SLA, que es un escenario de gestión.

| Palanca | Evidencia | Días ahorrados por caso | Esfuerzo | Prioridad |
|---|---|---:|---|---|
| Disparar el ERP Bot por evento (no por lote) | El bot espera igual que una persona | 1,5 | Baja | **Quick win** |
| Extender el bot a todas las OC y cierres | El analista emite el 52 % de las OC con 0 min de trabajo | 2,1 | Media | Alta |
| Checklist de solicitud y criterios de aprobación | 30 % de los casos con reproceso | 0,4 | Media | Media |
| SLA de 12 h por traspaso + alertas *(escenario)* | La espera explica el 95 % del lead time | 4,1 | Media | Alta |

![Escenarios de lead time](images/06_escenarios_lead_time.png)

Las palancas medibles (bot + reprocesos) bajan el lead time de **10,0 a 7,6 días (−24 %)**. Si además se aplica el SLA, que es un escenario, bajaría a **~3,5 días**. La mayor oportunidad está en gestionar las colas entre áreas.

## Metodología

1. **Calidad del event log.** Se revisan nulos, duplicados, duraciones negativas, solapamientos, inicio y fin de cada caso, y la consistencia entre variante declarada y ruta observada. Todos los controles pasan.
2. **Preparación.** Se calcula la duración (trabajo) y la espera (cola) de cada evento. Se verifica la identidad `lead time = trabajo + espera`.
3. **Descubrimiento.** Se construye el grafo de seguimiento directo (DFG) con PM4Py y se analizan las variantes.
4. **Conformidad.** Se arma una red de Petri del proceso de referencia y se hace *token-based replay* sobre el log completo.
5. **Desempeño.** Se miden el lead time, la eficiencia de flujo y la espera por traspaso.
6. **Reprocesos y recursos.** Se usan pruebas estadísticas (Mann-Whitney, chi-cuadrado) antes de atribuir causas a personas.
7. **Decisión.** Las palancas se cuantifican caso a caso y se combinan en un escenario sin doble conteo.

## Tablero interactivo

`index.html` es un solo archivo, sin librerías externas, que se genera desde las tablas de `output/`:

```bash
python dashboard/build_dashboard.py
```

| Pestaña | Qué muestra |
|---|---|
| Resumen | KPIs, distribución del lead time, trabajo vs. espera y hallazgos |
| Mapa del proceso | Grafo de seguimiento directo con casos o espera mediana por flecha, rutas y actividades |
| Cuellos de botella | Espera por traspaso, bot vs. analista, costo de los reprocesos y carga por responsable |
| Simulador de mejoras | Activa las palancas (bot por evento, sin reprocesos, SLA) y recalcula el lead time caso a caso, sin doble conteo |
| Explorador de casos | Búsqueda, filtros, línea de tiempo de cada solicitud y exportación a CSV |

Los filtros por mes y por ruta recalculan todas las pestañas.

## Salida para Power BI

La carpeta `output/` trae 4 tablas en CSV (UTF-8, separador `;` y coma decimal) para un modelo estrella liviano:

| Archivo | Grano | Uso |
|---|---|---|
| `fact_eventos.csv` | evento | duración, espera, traspaso, reprocesos |
| `fact_casos.csv` | caso | lead time, tipo de variante, mes |
| `analisis_esperas_traspaso.csv` | traspaso | cuellos de botella |
| `matriz_decision.csv` | palanca | priorización |

## Cómo ejecutarlo

```bash
pip install -r requirements.txt
jupyter notebook process_mining_compras.ipynb
```

**En Google Colab:** sube el notebook y crea la carpeta `data/` con el archivo `solicitudes_compra_event_log.csv`. La primera celda instala PM4Py si no está disponible.

## Limitaciones

- **Log sintético:** tiene actividad las 24 horas y los 7 días, así que los tiempos se miden en horas corridas, no en horas hábiles.
- **Sin montos de compra:** el impacto se mide en días, no en costo financiero ni de capital de trabajo.
- **El SLA es un supuesto:** el ahorro de 4,1 días depende de lograr esperas máximas de 12 horas.

## Stack

Python · pandas · PM4Py · SciPy · matplotlib · Power BI

---

<sub>Proyecto de portafolio. Desarrollado con apoyo de herramientas de IA para la generación de código. El enfoque de mejora de procesos, la interpretación de negocio y la validación de resultados son propios.</sub>
