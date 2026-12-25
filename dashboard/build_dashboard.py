"""Genera index.html (raíz del repo) desde las tablas de output/ que exporta el notebook.

Uso, desde la raíz del repo:  python dashboard/build_dashboard.py
"""
import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
lee = lambda f: pd.read_csv(RAIZ / "output" / f, sep=";", decimal=",", encoding="utf-8-sig")
ev, ca, mz = lee("fact_eventos.csv"), lee("fact_casos.csv"), lee("matriz_decision.csv")

ev["inicio"], ev["fin"] = pd.to_datetime(ev["inicio"]), pd.to_datetime(ev["fin"])
ev["repeticion"] = ev["repeticion"].astype(str).str.lower().eq("true")
ev = ev.sort_values(["caso", "secuencia"])

acts = list(ev.groupby("actividad")["secuencia"].median().sort_values().index)          # orden del proceso
recursos = sorted(ev["recurso"].unique())
tipos = ["Conforme (happy path)"] + sorted(t for t in ca["tipo"].unique() if t != "Conforme (happy path)")
pos = {c: i for i, c in enumerate(ca["caso"])}
BASE = pd.Timestamp("2025-01-01")
minutos = lambda s: ((s - BASE).dt.total_seconds() / 60).round().astype(int)

casos = [{"id": int(r.caso), "m": r.mes, "t": tipos.index(r.tipo), "ev": int(r.eventos),
          "tr": round(float(r.trabajo_h), 3), "es": round(float(r.espera_h), 2), "lt": round(float(r.lead_time_dias), 4)}
         for r in ca.itertuples()]
eventos = [[pos[c], acts.index(a), recursos.index(r), i, f, round(float(d), 4), None if pd.isna(e) else round(float(e), 2), bool(rp)]
           for c, a, r, i, f, d, e, rp in zip(ev["caso"], ev["actividad"], ev["recurso"], minutos(ev["inicio"]), minutos(ev["fin"]),
                                             ev["duracion_h"], ev["espera_h"], ev["repeticion"])]
act_bot = [bool((ev.loc[ev["actividad"] == a, "recurso"] == "ERP Bot").any()) for a in acts]

# Controles de integridad antes de publicar
assert len(casos) == ca["caso"].nunique() and len(eventos) == len(ev)
assert abs(((ca["trabajo_h"] + ca["espera_h"]) / 24 - ca["lead_time_dias"]).abs().max()) < 1e-6, "lead time ≠ trabajo + espera"
assert ev.groupby("caso").size().reindex(ca["caso"]).tolist() == ca["eventos"].tolist()

lt, tr, es = ca["lead_time_dias"].mean(), ca["trabajo_h"].mean(), ca["espera_h"].mean()
DATA = {
    "casos": casos, "ev": eventos, "acts": acts, "act_bot": act_bot, "recursos": recursos, "tipos": tipos,
    "meses": sorted(ca["mes"].unique()),
    "matriz": [[r[0], r[1], r[2], float(r[3]), r[4], r[5], float(r[6])] for r in mz.itertuples(index=False)],
    "hallazgos": [
        ("El proceso se cumple, pero es lento", f"Solo {len(tipos)} rutas y ninguna se salta controles: el problema no es de cumplimiento, sino de flujo. Lead time promedio de {f'{lt:.1f}'.replace('.', ',')} días."),
        ("El cuello de botella es el traspaso, no la actividad", f"Cada paso toma ~1,5 h, pero antes de cada uno la solicitud espera ~24 h. La espera explica el {es / (tr + es) * 100:.0f} % del lead time."),
        ("La automatización está a medias", "El ERP Bot emite la orden en 0 minutos, pero la solicitud espera lo mismo que con un analista (p = 0,51): se automatizó la tarea, no el disparador."),
        ("Los reprocesos son de diseño, no de personas", f"El {(ca['tipo'] != 'Conforme (happy path)').mean() * 100:.0f} % de las solicitudes repite un paso, sin diferencias significativas entre responsables: apunta a criterios poco claros o solicitudes incompletas."),
    ],
    "nota": 'Datos sintéticos generados para el portafolio · código, notebook y metodología en '
            '<a href="https://github.com/bu-datacontrol/process-mining-compras">github.com/bu-datacontrol/process-mining-compras</a> · '
            'generado desde las tablas de <code>output/</code> del notebook, sin librerías externas.',
}
html = (RAIZ / "dashboard/plantilla.html").read_text(encoding="utf-8")
assert "/*__DATA__*/null" in html
html = html.replace("/*__DATA__*/null", json.dumps(DATA, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
(RAIZ / "index.html").write_text(html, encoding="utf-8")
print(f"index.html generado ({len(html) / 1024:.0f} KB)")
