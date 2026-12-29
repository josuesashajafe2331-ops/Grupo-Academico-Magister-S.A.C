import os, secrets, time
from decimal import Decimal, InvalidOperation
import psycopg
from psycopg.rows import dict_row
from flask import Flask, abort, g, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from indice import CAPITULOS
from contenido import ARTICULOS, CARRERAS, TEMAS, mensaje_de

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(MAX_CONTENT_LENGTH=64 * 1024, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")))
WHATSAPP = os.environ.get("WHATSAPP", "51999999999")
ASUNTOS = ("Tesis de pregrado", "Tesis de maestría", "Tesis doctoral", "Segunda especialidad",
           "Análisis estadístico", "Otra consulta")
ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (id SERIAL PRIMARY KEY, nombre TEXT NOT NULL,
 correo TEXT UNIQUE NOT NULL, clave TEXT NOT NULL, rol TEXT NOT NULL, aprobado BOOLEAN NOT NULL);
CREATE TABLE IF NOT EXISTS mensajes (id SERIAL PRIMARY KEY, nombre TEXT NOT NULL, apellido TEXT NOT NULL,
 correo TEXT NOT NULL, telefono TEXT NOT NULL, asunto TEXT NOT NULL, mensaje TEXT NOT NULL,
 creado TIMESTAMPTZ NOT NULL DEFAULT now());
ALTER TABLE mensajes ADD COLUMN IF NOT EXISTS usuario_id INT;
ALTER TABLE mensajes ADD COLUMN IF NOT EXISTS carrera TEXT;
ALTER TABLE mensajes ADD COLUMN IF NOT EXISTS respuesta TEXT;
CREATE TABLE IF NOT EXISTS ventas (id SERIAL PRIMARY KEY, cliente_id INT NOT NULL REFERENCES usuarios,
 operario_id INT REFERENCES usuarios, servicio TEXT NOT NULL, precio NUMERIC(10,2) NOT NULL,
 c1 BOOLEAN NOT NULL DEFAULT false, c2 BOOLEAN NOT NULL DEFAULT false, c3 BOOLEAN NOT NULL DEFAULT false,
 avance INT NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS resumen (clave TEXT PRIMARY KEY, monto NUMERIC(12,2) NOT NULL);
CREATE TABLE IF NOT EXISTS avances (id SERIAL PRIMARY KEY, venta_id INT NOT NULL REFERENCES ventas ON DELETE CASCADE,
 texto TEXT NOT NULL, estado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pagos (id SERIAL PRIMARY KEY, venta_id INT NOT NULL REFERENCES ventas ON DELETE CASCADE,
 concepto TEXT NOT NULL, monto NUMERIC(10,2) NOT NULL, pagado BOOLEAN NOT NULL DEFAULT false);
CREATE TABLE IF NOT EXISTS respuestas (id SERIAL PRIMARY KEY, mensaje_id INT NOT NULL REFERENCES mensajes ON DELETE CASCADE,
 de_admin BOOLEAN NOT NULL, texto TEXT NOT NULL);
INSERT INTO respuestas (mensaje_id,de_admin,texto) SELECT id,true,respuesta FROM mensajes WHERE respuesta IS NOT NULL;
UPDATE mensajes SET respuesta=NULL WHERE respuesta IS NOT NULL
"""
TOTALES = {"ventas": "Ventas Contratadas", "cobrado": "Dinero Cobrado", "pago": "Pago a Operarios",
           "com": "Tus Comisiones", "margen": "Margen Bruto Empresa", "gastos": "Gastos Fijos del Mes",
           "utilidad": "Utilidad Neta del Negocio"}
ESTADOS = ("Entregado", "En revisión", "Pendiente")
listo, fallos = False, {}


def q(sql, *p):
    global listo
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10, row_factory=dict_row) as con:
        if not listo:
            con.execute(ESQUEMA)
            listo = True
        cur = con.execute(sql, p)
        return cur.fetchall() if cur.description else []


@app.before_request
def cargar():
    if request.endpoint == "static":
        return
    session.setdefault("token", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("token") != session["token"]:
        abort(400, "La página venció. Vuelve atrás y recarga.")
    g.user = None
    if session.get("admin"):
        g.user = {"id": None, "nombre": "Dirección General", "rol": "admin", "correo": ""}
    elif session.get("uid"):
        r = q("SELECT * FROM usuarios WHERE id=%s", session["uid"])
        g.user = r[0] if r else None


@app.after_request
def numero_whatsapp(r):
    if r.mimetype == "text/html" and not r.direct_passthrough:
        r.set_data(r.get_data(as_text=True).replace("51999999999", WHATSAPP))
    return r


def entrar(**datos):
    previo = {k: session[k] for k in ("tema", "carrera") if k in session}
    session.clear()
    session.update(datos)
    if previo and not datos.get("admin"):
        session.update(previo)
        return redirect("/contacto")
    return redirect("/panel")


@app.get("/")
def inicio():
    return render_template("index.html", temas=TEMAS, carreras=CARRERAS,
                           fotos=imagenes("carreras", CARRERAS))


@app.get("/tarifas")
def tarifas():
    return render_template("tarifas.html")


@app.get("/indice")
def indice():
    return render_template("indice.html", capitulos=CAPITULOS)


@app.get("/asesoria")
def asesoria():
    return render_template("asesoria.html", articulos=ARTICULOS, imagenes=imagenes("articulos", ARTICULOS))


def imagenes(carpeta, nombres):
    # Usa static/<carpeta>/<nombre>.jpg, .jpeg, .png o .webp
    return {s: f"{carpeta}/{s}.{e}" for s in nombres for e in ("jpg", "jpeg", "png", "webp")
            if os.path.exists(os.path.join(app.static_folder, carpeta, f"{s}.{e}"))}


@app.get("/asesoria/<slug>")
def articulo(slug):
    if slug not in ARTICULOS:
        abort(404)
    return render_template("articulo.html", slug=slug, a=ARTICULOS[slug], imagenes=imagenes("articulos", ARTICULOS))


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect("/panel")
    error = None
    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        clave = request.form.get("clave", "")
        llave = (request.access_route[0] if request.access_route else "", correo)
        intentos = [t for t in fallos.get(llave, []) if time.time() - t < 600]
        admin = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        admin_clave = os.environ.get("ADMIN_PASSWORD", "")
        if len(intentos) >= 8:
            error = "Demasiados intentos. Espera 10 minutos."
        elif admin and correo == admin:
            if admin_clave and secrets.compare_digest(clave.encode(), admin_clave.encode()):
                return entrar(admin=True)
            error = "Correo o contraseña incorrectos."
        else:
            r = q("SELECT * FROM usuarios WHERE correo=%s", correo)
            if not r or not check_password_hash(r[0]["clave"], clave):
                error = "Correo o contraseña incorrectos."
            else:
                return entrar(uid=r[0]["id"])
        fallos[llave] = intentos + [time.time()]
    return render_template("cuenta/login.html", error=error)


@app.route("/registro", methods=["GET", "POST"])
def registro():
    error = None
    if request.method == "POST":
        f = request.form
        nombre = f.get("nombre", "").strip()[:120]
        correo = f.get("correo", "").strip().lower()[:120]
        clave = f.get("clave", "")
        rol = "especialista" if f.get("rol") == "especialista" else "estudiante"
        if not nombre or "@" not in correo or len(clave) < 8:
            error = "Completa tus datos. La contraseña necesita 8 caracteres o más."
        elif correo == os.environ.get("ADMIN_EMAIL", "").strip().lower() or q(
                "SELECT 1 FROM usuarios WHERE correo=%s", correo):
            error = "Ese correo ya está registrado."
        else:
            r = q("INSERT INTO usuarios (nombre,correo,clave,rol,aprobado) VALUES (%s,%s,%s,%s,%s) RETURNING id",
                  nombre, correo, generate_password_hash(clave), rol, rol == "estudiante")
            entrar(uid=r[0]["id"])
            return redirect("/contacto" if session.get("tema") or session.get("carrera") or rol != "estudiante" else "/panel")
    return render_template("cuenta/registro.html", error=error)


@app.post("/salir")
def salir():
    session.clear()
    return redirect("/")


@app.route("/contacto", methods=["GET", "POST"])
def contacto():
    error = None
    puede = bool(g.user) and g.user["rol"] != "admin"
    if request.args.get("tema") in TEMAS:
        session["tema"] = request.args["tema"]
    if request.args.get("carrera") in CARRERAS:
        session["carrera"] = request.args["carrera"]
    tema = TEMAS.get(session.get("tema"))
    carrera = CARRERAS.get(session.get("carrera"))
    if request.method == "POST":
        if not puede:
            abort(403)
        f = request.form
        datos = [f.get(c, "").strip()[:3000] for c in ("nombre", "apellido", "telefono", "asunto", "mensaje", "carrera")]
        if not all(datos) or not f.get("acepto"):
            error = "Completa todos los campos y acepta la política."
        else:
            q("INSERT INTO mensajes (nombre,apellido,telefono,asunto,mensaje,carrera,correo,usuario_id) "
              "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", *datos, g.user["correo"], g.user["id"])
            session.pop("tema", None)
            session.pop("carrera", None)
            return redirect("/contacto?ok=1")
    return render_template("contacto.html", token=session["token"], error=error, puede=puede,
                           asuntos=ASUNTOS, tema=tema, mensaje=mensaje_de(tema, carrera) if tema or carrera else "",
                           carrera=carrera, carreras=CARRERAS, ok=request.args.get("ok"))


def calcular(v):
    p = v["precio"]
    v["po"], v["pc"] = (35, 20) if v["operario_id"] else (0, 45)
    v["pago"], v["com"] = p * v["po"] / 100, p * v["pc"] / 100
    v["margen"] = p - v["pago"] - v["com"]
    v["avances"] = q("SELECT * FROM avances WHERE venta_id=%s ORDER BY id", v["id"])
    v["pagos"] = q("SELECT * FROM pagos WHERE venta_id=%s ORDER BY id", v["id"])
    v["cobrado"] = sum(x["monto"] for x in v["pagos"] if x["pagado"])
    return v


def ventas(donde="", *p):
    return [calcular(v) for v in q(
        "SELECT v.*, c.nombre cliente, o.nombre operario FROM ventas v "
        "JOIN usuarios c ON c.id=v.cliente_id LEFT JOIN usuarios o ON o.id=v.operario_id "
        + donde + " ORDER BY v.id", *p)]


def hilos(donde="", *p):
    filas = q("SELECT m.*, u.rol, u.aprobado FROM mensajes m LEFT JOIN usuarios u ON u.id=m.usuario_id "
              + donde + " ORDER BY m.id DESC LIMIT 200", *p)
    for m in filas:
        m["chat"] = q("SELECT * FROM respuestas WHERE mensaje_id=%s ORDER BY id", m["id"])
    return filas


@app.get("/panel")
def panel():
    if not g.user:
        return redirect("/login")
    rol, d = g.user["rol"], {}
    if rol == "admin":
        d["vista"] = request.args.get("v", "ventas")
        d["ventas"] = ventas()
        d["totales"] = TOTALES
        d["montos"] = {r["clave"]: r["monto"] for r in q("SELECT * FROM resumen")}
        d["usuarios"] = q("SELECT * FROM usuarios ORDER BY aprobado, nombre")
        d["dudas"] = hilos()
    else:
        d["ventas"] = []
        if rol == "estudiante" or g.user["aprobado"]:
            campo = "cliente_id" if rol == "estudiante" else "operario_id"
            d["ventas"] = ventas(f"WHERE v.{campo}=%s", g.user["id"])
        d["dudas"] = hilos("WHERE m.usuario_id=%s", g.user["id"])
    return render_template("panel.html", u=g.user, token=session["token"], estados=ESTADOS, **d)


def monto(nombre, minimo=0):
    try:
        n = Decimal(request.form.get(nombre) or "0")
    except InvalidOperation:
        abort(400)
    if not (n.is_finite() and minimo <= n < 10**8):
        abort(400)
    return n


@app.post("/responder")
def responder():
    i, texto = request.form.get("id", type=int), request.form.get("texto", "").strip()[:3000]
    if not g.user:
        abort(403)
    es_admin = g.user["rol"] == "admin"
    if not es_admin and not q("SELECT 1 FROM mensajes WHERE id=%s AND usuario_id=%s", i, g.user["id"]):
        abort(403)
    if texto:
        q("INSERT INTO respuestas (mensaje_id,de_admin,texto) VALUES (%s,%s,%s)", i, es_admin, texto)
    return redirect("/panel?v=" + request.form.get("vista", "dudas") if es_admin else "/panel")


@app.post("/avance/<accion>")
def avance(accion):
    if not g.user or g.user["rol"] == "estudiante":
        abort(403)
    f, i = request.form, request.form.get("id", type=int)
    venta = f.get("venta", type=int)
    if g.user["rol"] != "admin" and not (g.user["aprobado"] and q(
            "SELECT 1 FROM ventas WHERE id=%s AND operario_id=%s", venta, g.user["id"])):
        abort(403)
    if accion == "quitar":
        q("DELETE FROM avances WHERE id=%s AND venta_id=%s", i, venta)
    elif f.get("texto", "").strip() and f.get("estado") in ESTADOS:
        q("INSERT INTO avances (venta_id,texto,estado) VALUES (%s,%s,%s)", venta, f["texto"].strip()[:300], f["estado"])
    return redirect("/panel")


@app.post("/admin/<accion>")
def admin(accion):
    if not g.user or g.user["rol"] != "admin":
        abort(403)
    f, i, vista = request.form, request.form.get("id", type=int), "ventas"
    if accion == "venta":
        cliente, servicio = f.get("cliente", type=int), f.get("servicio", "").strip()[:120]
        if not (cliente and servicio):
            abort(400)
        q("INSERT INTO ventas (cliente_id,operario_id,servicio,precio) VALUES (%s,%s,%s,%s)",
          cliente, f.get("operario", type=int), servicio, monto("precio", 1))
    elif accion == "quitar":
        q("DELETE FROM ventas WHERE id=%s", i)
    elif accion == "totales":
        for clave in TOTALES:
            q("INSERT INTO resumen VALUES (%s,%s) ON CONFLICT (clave) DO UPDATE SET monto=EXCLUDED.monto",
              clave, monto(clave, -10**7))
    elif accion == "pago" and f.get("concepto", "").strip():
        q("INSERT INTO pagos (venta_id,concepto,monto) VALUES (%s,%s,%s)", i, f["concepto"].strip()[:120], monto("monto", 1))
    elif accion == "pagado":
        q("UPDATE pagos SET pagado = NOT pagado WHERE id=%s", i)
    elif accion == "quitarpago":
        q("DELETE FROM pagos WHERE id=%s", i)
    elif accion == "permiso":
        vista = "permisos"
        q("UPDATE usuarios SET aprobado = NOT aprobado WHERE id=%s AND rol='especialista' AND "
          "(aprobado OR EXISTS (SELECT 1 FROM mensajes WHERE usuario_id=usuarios.id))", i)
    else:
        abort(404)
    return redirect(f"/panel?v={vista}")


if __name__ == "__main__":
    app.run()
