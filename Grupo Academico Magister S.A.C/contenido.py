# Textos de "¿En qué punto está tu tesis?" y de los artículos de Resultados.
TEMAS = {
    "empezando": dict(titulo="Estoy empezando", icono="fa-book-open", asunto="Otra consulta",
        texto="No sé por dónde comenzar ni cómo estructurar mi investigación."),
    "estancado": dict(titulo="Estoy avanzando, pero estoy estancado", icono="fa-file-lines", asunto="Otra consulta",
        texto="Tengo capítulos y observaciones de mi asesor que no logro resolver."),
    "datos": dict(titulo="Tengo los datos, pero no sé analizarlos", icono="fa-chart-column", asunto="Análisis estadístico",
        texto="Necesito procesar e interpretar correctamente mis resultados."),
    "sustentar": dict(titulo="Estoy cerca de sustentar", icono="fa-graduation-cap", asunto="Otra consulta",
        texto="Quiero llegar preparado y seguro frente al jurado."),
}


def mensaje_de(tema, carrera):
    partes = ["Hola."]
    if carrera:
        partes.append(f'Estudio la carrera de {carrera["nombre"]}.')
    if tema:
        partes.append(f'Mi situación es: "{tema["titulo"]}". {tema["texto"]}')
    partes.append("Quisiera saber cómo pueden orientarme.")
    return " ".join(partes)


# slug: imagen en static/carreras/<slug>.jpg
CARRERAS = {s: dict(nombre=n, texto=t) for s, n, t in [
    ("derecho", "Derecho", "Estudios dogmáticos, sociojurídicos y de jurisprudencia."),
    ("administracion", "Administración", "Gestión, clima organizacional y desempeño."),
    ("arquitectura", "Arquitectura", "Habitabilidad, diseño urbano y espacio público."),
    ("comunicacion", "Comunicación", "Medios, audiencias y comunicación en las organizaciones."),
    ("contabilidad", "Contabilidad", "Tributación, costos, auditoría y finanzas."),
    ("economia", "Economía", "Modelos, series de datos y políticas públicas."),
    ("ing-civil", "Ingeniería Civil", "Estructuras, suelos, materiales y obras viales."),
    ("ing-industrial", "Ingeniería Industrial", "Procesos, productividad y calidad."),
    ("ing-sistemas", "Ingeniería de Sistemas", "Desarrollo de software, datos y seguridad informática."),
    ("marketing", "Marketing", "Consumidor, marca y estrategias digitales."),
    ("negocios", "Negocios Internacionales", "Exportación, logística y mercados externos."),
    ("psicologia", "Psicología", "Instrumentos, variables y estudios con personas."),
    ("educacion", "Educación", "Aprendizaje, didáctica y gestión educativa."),
]}


# slug, categoría, título, resumen y dos apartados. Imagen: static/articulos/<slug>.jpg
ARTICULOS = {a[0]: dict(categoria=a[1], titulo=a[2], resumen=a[3], cuerpo=[a[4:6], a[6:8]]) for a in [
    ('que-es-tsp', 'Tesis', 'Titularte con tu experiencia laboral: la vía del TSP', 'Una alternativa a la tesis para bachilleres que ya ejercen.', 'La idea central', 'Presentas un informe sobre un problema que atendiste en tu trabajo y lo sustentas ante un jurado. La Ley Universitaria 30220 reconoce esta vía junto a la tesis.', 'Primer paso', 'Consulta en tu facultad cuánta experiencia piden, cómo se acredita y qué esquema debe seguir el informe.'),
    ('tesis-o-tsp', 'Tesis', 'Tesis o suficiencia profesional: ¿cuál va contigo?', 'Compara ambas rutas antes de matricularte.', 'En qué se diferencian', 'La tesis responde una pregunta de investigación; el informe de suficiencia demuestra tu competencia a partir de casos de tu práctica.', 'Cómo decidir', 'Pesa tu experiencia, el tiempo disponible y lo que permite el reglamento de tu universidad.'),
    ('costo-asesoria', 'Tesis', 'Antes de cotizar: qué mueve el precio de una asesoría', 'Cinco datos que conviene tener listos.', 'Lo que se evalúa', 'Nivel académico, avance actual, tipo de análisis, observaciones pendientes y fecha límite.', 'Para comparar bien', 'Pide que cada propuesta detalle entregables, número de revisiones y forma de pago.'),
    ('elegir-asesoria', 'Tesis', 'Señales de una asesoría seria', 'Qué revisar antes de dejar un adelanto.', 'Verificable', 'Busca contrato, comprobante, dirección y personas identificables.', 'Ética', 'Desconfía de quien ofrece entregar la tesis hecha o promete una nota. La autoría debe ser tuya.'),
    ('asesor-interno-externo', 'Tesis', 'Dos asesores, un solo autor', 'Cómo coordinar al asesor de tu universidad con un apoyo externo.', 'Roles', 'El asesor oficial supervisa y aprueba según el reglamento. El apoyo externo explica método y comenta borradores.', 'Si hay diferencias', 'Prevalece el criterio de tu asesor oficial; lleva tus dudas por escrito a la reunión.'),
    ('asesoria-virtual', 'Tesis', 'Asesorarte a distancia sin perder el hilo', 'Organiza reuniones y revisiones por internet.', 'Cómo trabajar', 'Acuerden un calendario, una carpeta compartida y un formato para anotar cambios.', 'Cuida tu avance', 'Guarda cada versión con su fecha y resume los acuerdos al terminar cada sesión.'),
    ('proyecto-tesis', 'Tesis', 'Tu proyecto de tesis, pieza por pieza', 'Lo que suele incluir antes de su aprobación.', 'Componentes', 'Problema, objetivos, antecedentes, marco teórico, hipótesis cuando corresponde, método, cronograma y presupuesto.', 'Orden recomendado', 'Cierra primero problema y objetivos: el resto depende de ellos.'),
    ('marco-teorico', 'Tesis', 'Un marco teórico que dialogue, no que copie', 'Cómo usar fuentes sin caer en plagio.', 'Construye', 'Agrupa las fuentes por ideas, compáralas y explica qué aportan a tu estudio.', 'Cita', 'Toda idea ajena lleva referencia, también cuando la escribes con tus palabras.'),
    ('tema-viable', 'Metodología', 'Pon a prueba tu tema en una tarde', 'Cuatro preguntas antes de comprometerte.', 'Pregúntate', '¿Hay fuentes? ¿Puedo acceder a los datos? ¿Me alcanza el plazo? ¿Cuento con los permisos?', 'Si algo falla', 'Reduce el lugar, el periodo o las variables antes de descartar la idea.'),
    ('plantear-problema', 'Metodología', 'Del tema general al problema concreto', 'Acota lo que de verdad vas a investigar.', 'Describe', 'Muestra con datos qué ocurre, dónde, desde cuándo y a quién afecta.', 'Pregunta', 'Cierra con una interrogante clara que tu estudio pueda responder.'),
    ('objetivos', 'Metodología', 'Objetivos que se pueden cumplir', 'Verbos precisos y coherencia con tus preguntas.', 'Redacción', 'Empieza con un verbo en infinitivo como describir, analizar, comparar o determinar.', 'Control', 'Cada objetivo específico debe aportar al general y tener un resultado que lo responda.'),
    ('hipotesis', 'Metodología', 'Cómo escribir una hipótesis comprobable', 'Convierte tu intuición en una afirmación que se pueda contrastar.', 'Características', 'Nombra las variables, la relación esperada y la población.', 'Ojo', 'No todo estudio la necesita; muchos descriptivos o cualitativos trabajan sin ella.'),
    ('operacionalizacion', 'Metodología', 'De la variable al ítem: operacionalizar', 'Haz medible un concepto abstracto.', 'La cadena', 'Define la variable, divídela en dimensiones, fija indicadores y redacta los ítems.', 'Respaldo', 'Toma las dimensiones de autores que puedas citar.'),
    ('matriz-consistencia', 'Metodología', 'La matriz de consistencia como mapa', 'Detecta incoherencias de un vistazo.', 'Qué cruza', 'Problemas, objetivos, hipótesis, variables y método en una sola tabla.', 'Cómo revisarla', 'Lee cada fila de izquierda a derecha: todas deben hablar de lo mismo.'),
    ('validez-confiabilidad', 'Metodología', '¿Tu cuestionario mide lo que dice medir?', 'Validez y confiabilidad explicadas sin enredos.', 'Validez', 'El juicio de expertos revisa que los ítems representen la variable.', 'Confiabilidad', 'Una prueba piloto permite calcular indicadores como el alfa de Cronbach en escalas.'),
    ('analisis-datos', 'Estadística', 'Qué prueba estadística usar', 'Tres decisiones que orientan la elección.', 'Decide', 'Define si vas a comparar o relacionar, qué tipo de variables tienes y cuántos grupos hay.', 'Verifica', 'Revisa normalidad y demás supuestos antes de optar por una prueba paramétrica.'),
    ('poblacion-muestra', 'Estadística', 'A quiénes estudiar y a cuántos', 'Población, muestra y muestreo.', 'Delimita', 'Define quiénes entran, quiénes quedan fuera, el lugar y el periodo.', 'Calcula', 'El tamaño depende del diseño, la precisión buscada y la población; justifica el método elegido.'),
    ('hipotesis-nula', 'Estadística', 'H0 y H1: leer un contraste sin confundirse', 'Qué significa realmente el valor p.', 'Las dos hipótesis', 'La nula plantea que no hay efecto o relación; la alternativa, que sí.', 'La decisión', 'Si p es menor que tu nivel de significancia, rechazas H0. Eso no mide la importancia del efecto.'),
    ('correlacion-causalidad', 'Estadística', 'Que se muevan juntas no significa que una cause otra', 'Evita una conclusión que el jurado cuestiona.', 'El riesgo', 'Una tercera variable puede explicar la relación observada.', 'Cómo redactar', 'En un diseño correlacional escribe «se asocia con», no «provoca».'),
    ('diseno-investigacion', 'Investigación', 'Elegir el diseño de tu estudio', 'El diseño nace de la pregunta.', 'Opciones', 'Experimental o no experimental; transversal o longitudinal.', 'Criterio', 'Elige según si vas a intervenir sobre una variable y cuántas veces medirás.'),
    ('indicador-ia', 'Investigación', 'El indicador de IA de Turnitin, con calma', 'Qué es y qué no es ese porcentaje.', 'Qué muestra', 'Estima cuánto texto parece generado por IA. Es distinto del índice de similitud, y los valores bajo 20 % aparecen con asterisco por ser menos fiables.', 'Qué hacer', 'Conserva borradores y notas, revisa las reglas de tu universidad y conversa con tu asesor.'),
    ('detectores-ia', 'Investigación', 'Detectores de IA: por qué pueden equivocarse', 'No son una prueba definitiva.', 'Limitaciones', 'Pueden marcar texto humano como artificial, con más riesgo en quienes escriben en un segundo idioma.', 'Protégete', 'Guarda el historial de versiones para mostrar cómo construiste tu trabajo.'),
    ('sustentacion', 'Sustentación', 'Ensaya tu defensa antes del gran día', 'Tiempo, orden y preguntas difíciles.', 'Exposición', 'Dedica la mayor parte a resultados y conclusiones, y ensaya con cronómetro.', 'Preguntas', 'Prepara por qué elegiste el método y qué límites tiene tu estudio.'),
    ('observaciones-jurado', 'Sustentación', 'Te observaron la tesis: cómo responder', 'Ordena las correcciones sin desesperar.', 'Clasifica', 'Separa las de fondo de las de forma y anota quién pidió cada una.', 'Responde', 'Arma una tabla con la observación, el cambio hecho y la página donde está.'),
]}
