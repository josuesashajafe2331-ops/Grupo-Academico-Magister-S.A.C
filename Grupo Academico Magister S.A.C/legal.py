import os
from datetime import datetime, timedelta, timezone
from flask import Blueprint, abort, g, render_template, request, session
from paginas_legales import PAGINAS

ESQUEMA = """
CREATE TABLE IF NOT EXISTS reclamos (id SERIAL PRIMARY KEY, usuario_id INT, datos JSONB NOT NULL,
 creado TIMESTAMPTZ NOT NULL DEFAULT now())
"""
# (nombre del campo, etiqueta, tipo, obligatorio)
CAMPOS = (("nombre", "Nombres y apellidos", "text", True), ("documento", "DNI / CE / Pasaporte", "text", True),
          ("domicilio", "Domicilio", "text", True), ("telefono", "Teléfono", "tel", True),
          ("correo", "Correo electrónico", "email", True),
          ("apoderado", "Padre, madre o apoderado (si eres menor de edad)", "text", False),
          ("descripcion", "Servicio o producto contratado", "text", True),
          ("clase", "Tipo", ("Reclamo", "Queja"), True),
          ("pedido", "¿Qué solicitas?", "area", True))
EMPRESA = {"razon": "Grupo Académico Magister S.A.C.", "ruc": os.environ.get("RUC", ""),
           "direccion": "Jr. Carabaya N° 1128 – Of. 215, Cercado de Lima, Perú",
           "correo": "estudioacademiamagister@gmail.com"}


def crear(q):
    bp = Blueprint("legal", __name__)

    def hoja(r, **extra):
        fecha = r["creado"].astimezone(timezone(timedelta(hours=-5)))
        chat_id, chat, respuestas = r["datos"].get("chat"), None, []
        usuario = g.user if g.user and g.user["rol"] != "admin" else None
        # Si inició sesión después de enviar la hoja, el chat pasa a su cuenta.
        if chat_id and usuario and not r["usuario_id"] and session.get("reclamo") == r["id"]:
            q("UPDATE reclamos SET usuario_id=%s WHERE id=%s", usuario["id"], r["id"])
            q("UPDATE mensajes SET usuario_id=%s WHERE id=%s AND usuario_id IS NULL", usuario["id"], chat_id)
        if chat_id and g.user:
            c = q("SELECT * FROM mensajes WHERE id=%s", chat_id)
            if c and (g.user["rol"] == "admin" or c[0].get("usuario_id") == g.user["id"]):
                chat = c[0]
                respuestas = q("SELECT * FROM respuestas WHERE mensaje_id=%s ORDER BY id", chat_id)
        extra.update(chat=chat, respuestas=respuestas)
        return render_template("reclamo_constancia.html", d=r["datos"], campos=CAMPOS, empresa=EMPRESA,
                               numero=f"{r['id']:06d}-{fecha.year}", fecha=fecha.strftime("%d/%m/%Y %H:%M"),
                               token=session["token"], **extra)

    @bp.route("/libro-de-reclamaciones", methods=["GET", "POST"])
    def libro():
        error = None
        if request.method == "POST":
            f = request.form
            if f.get("website"):
                abort(400)
            d = {c: f.get(c, "").strip()[:1500 if t == "area" else 200] for c, _, t, _ in CAMPOS}
            falta = any(o and not d[c] for c, _, _, o in CAMPOS)
            mal = any(isinstance(t, tuple) and d[c] not in t for c, _, t, _ in CAMPOS)
            if falta or mal or "@" not in d["correo"] or not f.get("acepto"):
                error = "Completa los campos obligatorios, revisa tu correo y acepta la política de privacidad."
            else:
                # No exige cuenta. Con sesión de usuario, además se puede conversar desde "Mi panel".
                uid = g.user["id"] if g.user else None
                from psycopg.types.json import Jsonb
                r = q("INSERT INTO reclamos (usuario_id,datos) VALUES (%s,%s) RETURNING *", uid, Jsonb(d))[0]
                texto = f"Hoja N° {r['id']:06d}\n" + "\n".join(f"{e}: {d[c]}" for c, e, _, _ in CAMPOS if d[c])
                chat = q("INSERT INTO mensajes (nombre,apellido,correo,telefono,asunto,mensaje,usuario_id,tipo) "
                  "VALUES (%s,'',%s,%s,'Libro de reclamaciones',%s,%s,'duda') RETURNING id",
                  d["nombre"], d["correo"], d["telefono"], texto, uid)[0]["id"]
                r["datos"] = {**d, "chat": chat}
                q("UPDATE reclamos SET datos=%s WHERE id=%s", Jsonb(r["datos"]), r["id"])
                session["reclamo"] = r["id"]
                return hoja(r, nuevo=True)
        return render_template("reclamaciones.html", campos=CAMPOS, empresa=EMPRESA, error=error,
                               token=session["token"])

    @bp.get("/libro-de-reclamaciones/<int:n>")
    def constancia(n):
        r = q("SELECT * FROM reclamos WHERE id=%s", n)
        permitido = r and (session.get("reclamo") == n or (g.user and (
            g.user["rol"] == "admin" or r[0]["usuario_id"] == g.user["id"])))
        if not permitido:
            abort(404)
        return hoja(r[0], nuevo=False)

    @bp.get("/<any(privacidad,cookies,terminos):pagina>")
    def texto_legal(pagina):
        titulo, secciones = PAGINAS[pagina]
        return render_template("legal.html", titulo_pagina=titulo, secciones=secciones, empresa=EMPRESA,
                               token=session["token"])

    return bp
