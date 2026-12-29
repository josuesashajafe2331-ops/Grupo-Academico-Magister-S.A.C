import os, secrets
import psycopg
from flask import Flask, Response, redirect, render_template, request, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
WHATSAPP = os.environ.get("WHATSAPP", "51999999999")
CAMPOS = ("nombre", "apellido", "correo", "telefono", "asunto", "mensaje")
TABLA = """CREATE TABLE IF NOT EXISTS mensajes (
  id SERIAL PRIMARY KEY, nombre TEXT NOT NULL, apellido TEXT NOT NULL,
  correo TEXT NOT NULL, telefono TEXT NOT NULL, asunto TEXT NOT NULL,
  mensaje TEXT NOT NULL, creado TIMESTAMPTZ NOT NULL DEFAULT now())"""


def db():
    con = psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10)
    con.execute(TABLA)
    return con


@app.after_request
def numero_whatsapp(r):
    if r.mimetype == "text/html" and not r.direct_passthrough:
        r.set_data(r.get_data(as_text=True).replace("51999999999", WHATSAPP))
    return r


@app.get("/")
def inicio():
    return render_template("index.html")


@app.route("/contacto", methods=["GET", "POST"])
def contacto():
    token = session.setdefault("token", secrets.token_hex(16))
    error = None
    if request.method == "POST":
        f = request.form
        datos = [f.get(c, "").strip()[:3000] for c in CAMPOS]
        if f.get("website"):
            return redirect("/contacto?ok=1")
        if f.get("token") != token:
            error = "La página venció. Vuelve a enviar el mensaje."
        elif not all(datos) or not f.get("acepto"):
            error = "Completa todos los campos y acepta la política."
        else:
            try:
                with db() as con:
                    con.execute(
                        f"INSERT INTO mensajes ({','.join(CAMPOS)}) VALUES (%s,%s,%s,%s,%s,%s)",
                        datos)
                return redirect("/contacto?ok=1")
            except Exception:
                app.logger.exception("No se pudo guardar el mensaje")
                error = "No se pudo enviar. Inténtalo otra vez o escríbenos por WhatsApp."
    return render_template("contacto.html", token=token, error=error,
                           ok=request.args.get("ok"))


@app.get("/admin/mensajes")
def mensajes():
    clave = os.environ.get("ADMIN_PASSWORD")
    a = request.authorization
    if not (clave and a and a.username == "admin"
            and secrets.compare_digest((a.password or "").encode(), clave.encode())):
        return Response("Acceso restringido", 401, {"WWW-Authenticate": 'Basic realm="admin"'})
    with db() as con:
        filas = con.execute(
            f"SELECT to_char(creado AT TIME ZONE 'America/Lima','DD/MM/YYYY HH24:MI'),{','.join(CAMPOS)} "
            "FROM mensajes ORDER BY id DESC LIMIT 200").fetchall()
    return render_template("admin.html", filas=filas, columnas=("fecha",) + CAMPOS)


if __name__ == "__main__":
    app.run()
