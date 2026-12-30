import os, secrets, threading, time
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from flask import Flask, abort, g, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from indice import CAPITULOS
import entregas
import legal
from contenido import ARTICULOS, CARRERAS, TEMAS, mensaje_de

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(MAX_CONTENT_LENGTH=5 * 1024 * 1024 + 64 * 1024, SESSION_COOKIE_SAMESITE="Lax",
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
UPDATE mensajes SET respuesta=NULL WHERE respuesta IS NOT NULL;
ALTER TABLE mensajes ADD COLUMN IF NOT EXISTS estado TEXT NOT NULL DEFAULT 'abierto';
ALTER TABLE mensajes ADD COLUMN IF NOT EXISTS tipo TEXT NOT NULL DEFAULT 'duda';
ALTER TABLE mensajes ADD COLUMN IF NOT EXISTS editado BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE respuestas ADD COLUMN IF NOT EXISTS editado BOOLEAN NOT NULL DEFAULT false
"""
fondo, fallos = None, {}
candado = threading.Lock()


def conexiones():
    # Las conexiones quedan abiertas y se reutilizan: abrir una por consulta demoraba cada mensaje.
    global fondo
    if fondo is None:
        with candado:
            if fondo is None:
                nuevo = ConnectionPool(os.environ["DATABASE_URL"], min_size=1, max_size=8, open=True,
                                       check=ConnectionPool.check_connection,
                                       kwargs={"connect_timeout": 10, "row_factory": dict_row,
                                               "prepare_threshold": None})
                with nuevo.connection() as con:
                    con.execute(ESQUEMA)
                    con.execute(entregas.ESQUEMA)
                    con.execute(legal.ESQUEMA)
                fondo = nuevo
    return fondo


def q(sql, *p):
    with conexiones().connection() as con:
        cur = con.execute(sql, p)
        return cur.fetchall() if cur.description else []


app.register_blueprint(entregas.crear(q))
app.register_blueprint(legal.crear(q))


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
    r.headers.setdefault("X-Content-Type-Options", "nosniff")
    r.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    r.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if r.mimetype == "text/html" and not r.direct_passthrough:
        r.set_data(r.get_data(as_text=True).replace("51999999999", WHATSAPP))
    return r


def entrar(**datos):
    reclamo = None if datos.get("admin") else session.get("reclamo")
    previo = {k: session[k] for k in ("tema", "carrera") if k in session}
    session.clear()
    session.update(datos)
    if reclamo:
        session.update(previo, reclamo=reclamo)
        return redirect(f"/libro-de-reclamaciones/{reclamo}")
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
    return redirect("/contacto")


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
            if rol == "especialista":
                nuevo_chat(r[0]["id"], nombre, correo, "Solicitud de especialista",
                           "Hola, deseo que me aprueben como especialista.", "solicitud")
            destino = entrar(uid=r[0]["id"])
            if session.get("reclamo"):
                return destino
            return redirect("/contacto" if rol == "estudiante" and (session.get("tema") or session.get("carrera")) else "/panel")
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
            r = q("INSERT INTO mensajes (nombre,apellido,telefono,asunto,mensaje,carrera,correo,usuario_id) "
              "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id", *datos, g.user["correo"], g.user["id"])
            session.pop("tema", None)
            session.pop("carrera", None)
            return redirect(f"/panel?chat={r[0]['id']}")
    return render_template("contacto.html", token=session["token"], error=error, puede=puede,
                           asuntos=ASUNTOS, tema=tema, mensaje=mensaje_de(tema, carrera) if tema or carrera else "",
                           carrera=carrera, carreras=CARRERAS, ok=request.args.get("ok"))


def nuevo_chat(uid, nombre, correo, asunto, mensaje, tipo="duda"):
    return q("INSERT INTO mensajes (nombre,apellido,correo,telefono,asunto,mensaje,usuario_id,tipo) "
             "VALUES (%s,'',%s,'',%s,%s,%s,%s) RETURNING id", nombre, correo, asunto, mensaje, uid, tipo)[0]["id"]


def datos_panel(vista):
    donde = "SELECT m.*, u.rol, u.aprobado FROM mensajes m LEFT JOIN usuarios u ON u.id=m.usuario_id "
    if g.user["rol"] == "admin":
        chats = q(donde + "ORDER BY m.id DESC LIMIT 200")
    else:
        chats = q(donde + "WHERE m.usuario_id=%s ORDER BY m.id DESC LIMIT 200", g.user["id"])
    por_chat = {}
    for r in q("SELECT * FROM respuestas WHERE mensaje_id = ANY(%s) ORDER BY id", [c["id"] for c in chats]):
        por_chat.setdefault(r["mensaje_id"], []).append(r)
    for c in chats:
        c["chat"] = por_chat.get(c["id"], [])
    cuentas = {"dudas": sum(c["tipo"] == "duda" and c["estado"] != "finalizado" for c in chats),
               "permisos": sum(c["tipo"] == "solicitud" and not c["aprobado"] and c["estado"] != "finalizado"
                               for c in chats)}
    if g.user["rol"] == "admin":
        tipo = "solicitud" if vista == "permisos" else "duda"
        chats = [c for c in chats if c["tipo"] == tipo]
    especialistas = []
    if g.user["rol"] == "admin" and vista == "permisos":
        especialistas = q("SELECT id, nombre, correo FROM usuarios WHERE rol='especialista' AND aprobado ORDER BY nombre")
    sin_solicitud = (g.user["rol"] == "especialista" and not g.user["aprobado"]
                     and not any(c["tipo"] == "solicitud" for c in chats))
    return dict(especialistas=especialistas, sin_solicitud=sin_solicitud, u=g.user, token=session["token"], vista=vista, chats=chats, cuentas=cuentas)


@app.get("/panel")
def panel():
    if not g.user:
        return redirect("/login")
    vista = "permisos" if request.args.get("v") == "permisos" else "dudas"
    return render_template("panel.html", **datos_panel(vista))


@app.get("/chats")
def chats():
    if not g.user:
        abort(401)
    return render_template("partes/chats.html", **datos_panel(request.args.get("v", "dudas")))


@app.post("/especialista/<int:uid>/quitar")
def quitar_especialista(uid):
    if not g.user or g.user["rol"] != "admin":
        abort(403)
    q("UPDATE usuarios SET aprobado=false WHERE id=%s AND rol='especialista'", uid)
    return redirect("/panel?v=permisos")


@app.post("/chat/<accion>")
def chat(accion):
    if not g.user:
        abort(403)
    f, es_admin = request.form, g.user["rol"] == "admin"
    i, r = f.get("id", type=int), f.get("r", type=int)
    texto = f.get("texto", "").strip()[:3000]
    if accion == "solicitar":
        # El especialista sin aprobar vuelve a pedir permiso si su chat fue eliminado.
        if g.user["rol"] != "especialista" or g.user["aprobado"] or q(
                "SELECT 1 FROM mensajes WHERE usuario_id=%s AND tipo='solicitud'", g.user["id"]):
            abort(400)
        i = nuevo_chat(g.user["id"], g.user["nombre"], g.user["correo"], "Solicitud de especialista",
                       "Hola, deseo que me aprueben como especialista.", "solicitud")
    else:
        c = q("SELECT * FROM mensajes WHERE id=%s", i)
        if not c or not (es_admin or c[0]["usuario_id"] == g.user["id"]):
            abort(403)
        c = c[0]
        if accion in ("responder", "editar", "borrar", "finalizar") and c["estado"] == "finalizado":
            abort(409, "Este chat ya está finalizado.")
        if accion in ("reabrir", "rechazar_cierre", "aprobar", "rechazar", "quitar_permiso", "eliminar") and not es_admin:
            abort(403)
        if accion == "responder" and texto:
            q("INSERT INTO respuestas (mensaje_id,de_admin,texto) VALUES (%s,%s,%s)", i, es_admin, texto)
        elif accion in ("editar", "borrar"):
            # Cada quien edita o borra solo sus mensajes. Sin "r" es el primer mensaje, que es del usuario.
            if (not r and es_admin) or (accion == "editar" and not texto):
                abort(403)
            if r and accion == "editar":
                q("UPDATE respuestas SET texto=%s, editado=true WHERE id=%s AND mensaje_id=%s AND de_admin=%s",
                  texto, r, i, es_admin)
            elif r:
                q("DELETE FROM respuestas WHERE id=%s AND mensaje_id=%s AND de_admin=%s", r, i, es_admin)
            else:
                q("UPDATE mensajes SET mensaje=%s, editado=%s WHERE id=%s",
                  texto if accion == "editar" else "", accion == "editar", i)
        elif accion == "finalizar" and es_admin:
            # Cierre definitivo: se borra el chat y, en cascada, todas sus respuestas.
            q("DELETE FROM mensajes WHERE id=%s", i)
        elif accion == "finalizar":
            q("UPDATE mensajes SET estado=%s WHERE id=%s", "finalizado" if es_admin else "pendiente", i)
        elif accion == "eliminar":
            q("DELETE FROM mensajes WHERE id=%s", i)
        elif accion in ("reabrir", "rechazar_cierre"):
            q("UPDATE mensajes SET estado='abierto' WHERE id=%s", i)
        elif accion in ("aprobar", "rechazar", "quitar_permiso") and c["tipo"] == "solicitud":
            q("UPDATE usuarios SET aprobado=%s WHERE id=%s AND rol='especialista'", accion == "aprobar", c["usuario_id"])
            aviso = {"aprobar": "Tu solicitud fue aprobada. Ya eres especialista.",
                     "rechazar": "Tu solicitud no fue aprobada.",
                     "quitar_permiso": "Se retiró tu permiso de especialista."}[accion]
            q("INSERT INTO respuestas (mensaje_id,de_admin,texto) VALUES (%s,true,%s)", i, aviso)
            q("UPDATE mensajes SET estado=%s WHERE id=%s", "abierto" if accion == "aprobar" else "finalizado", i)
    if request.headers.get("X-Requested-With"):
        # Se devuelve la lista ya actualizada para ahorrar una segunda petición.
        return render_template("partes/chats.html", **datos_panel(f.get("vista", "dudas")))
    return redirect("/panel?v=permisos" if es_admin and f.get("vista") == "permisos" else f"/panel?chat={i}")


if __name__ == "__main__":
    app.run()
