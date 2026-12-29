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


def mensaje_de(tema):
    return f'Hola, mi situación es: "{tema["titulo"]}". {tema["texto"]} Quisiera saber qué harían en mi caso.'


ARTICULOS = {
    "que-es-tsp": dict(categoria="Tesis", titulo="¿Qué es un Trabajo de Suficiencia Profesional?",
        resumen="En qué consiste y en qué se diferencia de la tesis.",
        cuerpo=[("En qué consiste", "Es un informe en el que sustentas tu competencia profesional a partir de la experiencia en tu carrera. La Ley Universitaria 30220 lo admite, junto con la tesis, para obtener el título profesional."),
                ("Antes de elegirlo", "Los requisitos, la experiencia mínima y el esquema los fija cada universidad. Revisa el reglamento de grados y títulos de tu facultad.")]),
    "costo-asesoria": dict(categoria="Tesis", titulo="¿Qué define el costo de una asesoría de tesis?",
        resumen="Factores que conviene revisar antes de contratar.",
        cuerpo=[("Factores", "Influyen el nivel académico, el avance que ya tienes, el tipo de análisis y el plazo."),
                ("Qué preguntar", "Pide por escrito qué incluye el servicio, cuántas revisiones hay y cómo se paga.")]),
    "asesor-interno-externo": dict(categoria="Tesis", titulo="Asesor universitario y asesor externo",
        resumen="Qué hace cada uno y cómo trabajar con ambos.",
        cuerpo=[("Asesor universitario", "Lo asigna o aprueba tu universidad y supervisa tu trabajo dentro del reglamento."),
                ("Asesor externo", "Te ayuda a entender la metodología y revisa tus avances. No reemplaza al asesor oficial ni tu autoría.")]),
    "tema-viable": dict(categoria="Metodología", titulo="Cómo saber si tu tema de tesis es viable",
        resumen="Preguntas para probar un tema antes de comprometerte.",
        cuerpo=[("Acceso a la información", "Confirma que existan fuentes y que puedas llegar a la población o a los documentos que necesitas."),
                ("Alcance y plazo", "Delimita lugar, periodo y variables para que el estudio se pueda terminar a tiempo.")]),
    "analisis-datos": dict(categoria="Estadística", titulo="Cómo elegir el análisis para tus datos",
        resumen="El diseño y el tipo de variable guían la prueba.",
        cuerpo=[("Empieza por el objetivo", "Describir, comparar y relacionar requieren análisis distintos."),
                ("Revisa los supuestos", "El tipo de variable, el tamaño de la muestra y la distribución determinan si corresponde una prueba paramétrica o no paramétrica.")]),
    "sustentacion": dict(categoria="Sustentación", titulo="Cómo preparar tu sustentación",
        resumen="Ordena tu exposición y practica las preguntas.",
        cuerpo=[("La exposición", "Presenta problema, objetivos, método, resultados y conclusiones dentro del tiempo asignado."),
                ("Las preguntas", "Practica cómo justificar tu método, tus hallazgos y las limitaciones del estudio.")]),
}
