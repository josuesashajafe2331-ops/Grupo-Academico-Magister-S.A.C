"""Entregables de tesis: el especialista los solicita y califica; el estudiante los entrega."""
import io, os
from datetime import datetime, timedelta, timezone
from flask import Blueprint, abort, g, redirect, render_template, request, send_file, session

LIMA = timezone(timedelta(hours=-5))
APRUEBA = float(os.environ.get("NOTA_APROBATORIA", "11"))  # escala vigesimal
SECCIONES = ("Proyecto de tesis", "Capítulo I: Planteamiento del problema", "Capítulo II: Marco teórico",
             "Capítulo III: Hipótesis y variables", "Capítulo IV: Metodología", "Capítulo V: Resultados",
             "Capítulo VI: Discusión", "Conclusiones y recomendaciones", "Referencias y anexos",
             "Informe final de tesis")
ESQUEMA = """
CREATE TABLE IF NOT EXISTS entregables (id SERIAL PRIMARY KEY,
 estudiante_id INT NOT NULL REFERENCES usuarios ON DELETE CASCADE,
 especialista_id INT NOT NULL REFERENCES usuarios ON DELETE CASCADE,
 seccion TEXT NOT NULL, indicaciones TEXT NOT NULL, plazo TIMESTAMPTZ NOT NULL,
 archivo BYTEA, nombre_archivo TEXT, entregado TIMESTAMPTZ, nota NUMERIC(4,1), comentario TEXT);
CREATE TABLE IF NOT EXISTS notas_finales (estudiante_id INT NOT NULL REFERENCES usuarios ON DELETE CASCADE,
 especialista_id INT NOT NULL REFERENCES usuarios ON DELETE CASCADE, promedio NUMERIC(4,2) NOT NULL,
 PRIMARY KEY (estudiante_id, especialista_id));
ALTER TABLE entregables ADD COLUMN IF NOT EXISTS enlaces TEXT;
ALTER TABLE entregables ADD COLUMN IF NOT EXISTS nota_estudiante TEXT
"""


def crear(q):
    bp = Blueprint("entregas", __name__)

    def especialista():
        if not g.user or g.user["rol"] != "especialista" or not g.user["aprobado"]:
            abort(403)
        return g.user["id"]

    def plazo_del_formulario():
        try:
            plazo = datetime.fromisoformat(request.form.get("plazo", "")).replace(tzinfo=LIMA)
        except ValueError:
            abort(400, "Indica una fecha límite válida.")
        if plazo <= datetime.now(LIMA):
            abort(400, "La fecha límite debe ser posterior a este momento.")
        return plazo

    def anular_final(estudiante, profe):
        q("DELETE FROM notas_finales WHERE estudiante_id=%s AND especialista_id=%s", estudiante, profe)

    @bp.get("/entregables")
    def lista():
        u = g.user
        if not u:
            return redirect("/login")
        if u["rol"] == "admin" or (u["rol"] == "especialista" and not u["aprobado"]):
            return redirect("/panel")
        profe = u["rol"] == "especialista"
        mia, otra = ("especialista_id", "estudiante_id") if profe else ("estudiante_id", "especialista_id")
        filas = q(f"SELECT e.id, e.estudiante_id, e.especialista_id, e.seccion, e.indicaciones, e.plazo, "
                  f"e.nombre_archivo, e.enlaces, e.nota_estudiante, e.entregado, e.nota, e.comentario, p.nombre, p.correo "
                  f"FROM entregables e JOIN usuarios p ON p.id=e.{otra} WHERE e.{mia}=%s ORDER BY e.plazo, e.id", u["id"])
        finales = {(f["estudiante_id"], f["especialista_id"]): float(f["promedio"])
                   for f in q(f"SELECT * FROM notas_finales WHERE {mia}=%s", u["id"])}
        ahora, grupos = datetime.now(LIMA), {}
        for e in filas:
            par = (e["estudiante_id"], e["especialista_id"])
            x = grupos.setdefault(par, {"estudiante": e["estudiante_id"], "nombre": e["nombre"],
                                        "correo": e["correo"], "items": [], "final": finales.get(par)})
            e["vencido"] = ahora > e["plazo"]
            e["limite"] = e["plazo"].astimezone(LIMA).strftime("%d/%m/%Y %H:%M")
            x["items"].append(e)
        for x in grupos.values():
            notas = [float(e["nota"]) for e in x["items"] if e["nota"] is not None]
            x["promedio"] = round(sum(notas) / len(notas), 2) if notas else None
            x["completo"] = len(notas) == len(x["items"])
        estudiantes = q("SELECT id, nombre, correo FROM usuarios WHERE rol='estudiante' ORDER BY nombre") if profe else []
        return render_template("entregables.html", u=u, token=session["token"], profe=profe, grupos=grupos.values(),
                               estudiantes=estudiantes, secciones=SECCIONES, aprueba=APRUEBA,
                               ahora=ahora.strftime("%Y-%m-%dT%H:%M"))

    @bp.post("/entregables/solicitar")
    def solicitar():
        yo, f = especialista(), request.form
        estudiante = f.get("estudiante", type=int)
        seccion, indicaciones = f.get("seccion"), f.get("indicaciones", "").strip()[:3000]
        if seccion not in SECCIONES or not q("SELECT 1 FROM usuarios WHERE id=%s AND rol='estudiante'", estudiante):
            abort(400)
        q("INSERT INTO entregables (estudiante_id,especialista_id,seccion,indicaciones,plazo) VALUES (%s,%s,%s,%s,%s)",
          estudiante, yo, seccion, indicaciones, plazo_del_formulario())
        anular_final(estudiante, yo)
        return redirect("/entregables")

    @bp.post("/entregables/<int:i>/entregar")
    def entregar(i):
        if not g.user or g.user["rol"] != "estudiante":
            abort(403)
        a = request.files.get("archivo")
        nombre, datos = None, None
        if a and a.filename:
            nombre = os.path.basename(a.filename)[-150:]
            if not nombre.lower().endswith((".pdf", ".docx")):
                abort(400, "Sube tu entregable en PDF o Word (.docx).")
            datos = a.read()
            if not datos:
                abort(400, "El archivo está vacío.")
        enlaces = request.form.get("enlaces", "")[:3000].split()
        # Solo direcciones web: así nadie puede colar un enlace que ejecute código.
        if any(not x.lower().startswith(("http://", "https://")) for x in enlaces):
            abort(400, "Cada enlace debe empezar con http:// o https://, uno por línea.")
        enlaces = "\n".join(enlaces) or None
        comentario = request.form.get("nota_estudiante", "").strip()[:3000] or None
        # Sin archivo nuevo se conserva el anterior. Debe quedar al menos un archivo o un enlace.
        # La condición en SQL impide entregar fuera de plazo, ya calificado o ajeno.
        if not q("UPDATE entregables SET archivo=COALESCE(%s::bytea, archivo), "
                 "nombre_archivo=COALESCE(%s::text, nombre_archivo), enlaces=%s, nota_estudiante=%s, entregado=now() "
                 "WHERE id=%s AND estudiante_id=%s AND nota IS NULL AND plazo >= now() "
                 "AND (%s::text IS NOT NULL OR %s::text IS NOT NULL OR archivo IS NOT NULL) RETURNING id",
                 datos, nombre, enlaces, comentario, i, g.user["id"], nombre, enlaces):
            abort(409, "Adjunta un archivo o un enlace, y revisa que el plazo siga abierto.")
        return redirect("/entregables")

    @bp.get("/entregables/<int:i>/archivo")
    def archivo(i):
        if not g.user:
            abort(403)
        r = q("SELECT archivo, nombre_archivo FROM entregables WHERE id=%s AND archivo IS NOT NULL "
              "AND (estudiante_id=%s OR especialista_id=%s)", i, g.user["id"], g.user["id"])
        if not r:
            abort(404)
        return send_file(io.BytesIO(r[0]["archivo"]), as_attachment=True, download_name=r[0]["nombre_archivo"])

    @bp.post("/entregables/<int:i>/<any(calificar, plazo, eliminar):accion>")
    def gestionar(i, accion):
        yo, f = especialista(), request.form
        r = q("SELECT estudiante_id, entregado, plazo < now() AS vencido FROM entregables "
              "WHERE id=%s AND especialista_id=%s", i, yo)
        if not r:
            abort(404)
        if accion == "calificar":
            nota = f.get("nota", type=float)
            if nota is None or not 0 <= nota <= 20:
                abort(400, "La nota va de 0 a 20.")
            if not r[0]["entregado"] and not r[0]["vencido"]:
                abort(409, "Aún está dentro del plazo y no hay entrega.")
            q("UPDATE entregables SET nota=%s, comentario=%s WHERE id=%s",
              nota, f.get("comentario", "").strip()[:3000], i)
        elif accion == "plazo":
            q("UPDATE entregables SET plazo=%s WHERE id=%s", plazo_del_formulario(), i)
        else:
            q("DELETE FROM entregables WHERE id=%s", i)
        anular_final(r[0]["estudiante_id"], yo)
        return redirect("/entregables")

    @bp.post("/entregables/final")
    def final():
        yo, estudiante = especialista(), request.form.get("estudiante", type=int)
        r = q("SELECT count(*) AS total, count(nota) AS calificados, avg(nota) AS promedio FROM entregables "
              "WHERE estudiante_id=%s AND especialista_id=%s", estudiante, yo)[0]
        if not r["total"] or r["total"] != r["calificados"]:
            abort(409, "Califica todos los entregables antes de publicar la nota final.")
        q("INSERT INTO notas_finales VALUES (%s,%s,%s) ON CONFLICT (estudiante_id,especialista_id) "
          "DO UPDATE SET promedio=excluded.promedio", estudiante, yo, round(r["promedio"], 2))
        return redirect("/entregables")

    return bp
