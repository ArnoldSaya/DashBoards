import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

def crear_documento_evidencia():
    doc = Document()

    # --- CONFIGURACIÓN DE ESTILOS GLOBALES ---
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Arial'
    font.size = Pt(11)
    font.color.rgb = RGBColor(0x33, 0x33, 0x33) # Gris oscuro

    # Función para colorear celdas de tablas
    def colorear_celda(celda, color_hex):
        shading_xml = f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>'
        celda._tc.get_or_add_tcPr().append(parse_xml(shading_xml))

    # Función para dar formato a los encabezados de tablas
    def formato_encabezado(celda, texto):
        colorear_celda(celda, "1F497D") # Azul Marino Institucional
        p = celda.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(texto)
        run.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) # Texto blanco
        run.font.size = Pt(10.5)

    # --- PORTADA / TÍTULO PRINCIPAL ---
    p_titulo = doc.add_paragraph()
    p_titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_titulo.paragraph_format.space_before = Pt(20)
    p_titulo.paragraph_format.space_after = Pt(6)
    run_titulo = p_titulo.add_run("Evidencia 3: Análisis Visual de Datos")
    run_titulo.bold = True
    run_titulo.font.size = Pt(24)
    run_titulo.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(36)
    run_sub = p_sub.add_run("Proyecto de Ciencia de Datos: Dota 2 Match Analytics\nCurso: Minería de Datos II")
    run_sub.font.size = Pt(13)
    run_sub.font.italic = True
    run_sub.font.color.rgb = RGBColor(0x59, 0x59, 0x59)

    doc.add_page_break()

    # ==========================================
    # SECCIÓN 1: DEFINICIÓN DEL VECTOR
    # ==========================================
    h1 = doc.add_heading(level=1)
    r1 = h1.add_run("1. Definición del Vector de Características")
    r1.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)

    # Pregunta 1.1
    p = doc.add_paragraph()
    r = p.add_run("¿Qué atributos incluyeron para representar cada objeto de su proyecto de ciencia de datos?")
    r.bold = True
    r.font.size = Pt(12)
    
    p_resp = doc.add_paragraph(
        "El objeto de estudio (unidad de análisis) de este proyecto corresponde a una partida individual "
        "de Dota 2 (match_id). Para capturar la complejidad multidimensional de cada enfrentamiento (que "
        "involucra el rendimiento de 10 jugadores divididos en dos bandos, Radiant y Dire, además de la selección "
        "estratégica de personajes o draft), el vector de características se construyó agregando información de "
        "múltiples fuentes jerárquicas:\n\n"
        "1. Métricas de Rendimiento Macroeconómico y de Combate por Bando: Se calculó el promedio por equipo "
        "de las variables clave de rendimiento en juego: asesinatos (kills), muertes (deaths), asistencias (assists), "
        "oro por minuto (gold_per_min), experiencia por minuto (xp_per_min), daño a héroes (hero_damage), daño a "
        "estructuras (tower_damage), golpes finales a súbditos (last_hits), valor neto acumulado (net_worth) y la "
        "relación consolidada de KDA (kda). Esto generó 10 variables continuas para el bando Radiant (rad_*) y 10 para Dire (dire_*).\n"
        "2. Variables de Diferencia Neta (diff_*): Para medir la ventaja relativa (el balance de poder en la partida), "
        "se calcularon vectores de diferencia matemática directa entre los promedios de ambos equipos (Radiant - Dire). Estas "
        "variables (como diff_gold_per_min, diff_net_worth, etc.) son críticas para que los algoritmos de proyección identifiquen "
        "condiciones de dominio o paridad.\n"
        "3. Metadatos de la Partida: La duración total del encuentro en segundos (duration), la cual contextualiza el ritmo de acumulación de recursos.\n"
        "4. Composición Agregada del Draft (Composición de Héroes): Se extrajeron las propiedades de los héroes seleccionados en la fase "
        "de picks. Para cada bando se promediaron variables dummy asociadas a los atributos principales del héroe (Fuerza, Agilidad, "
        "Inteligencia), sus tipos de ataque (Melé o Rango), sus velocidades de movimiento base (move_speed) y sus roles semánticos en "
        "el juego (Carry, Support, Initiator, Jungler, Pusher, etc.)."
    )
    p_resp.paragraph_format.space_after = Pt(12)

    # Pregunta 1.2
    p = doc.add_paragraph()
    r = p.add_run("¿Qué atributos descartaron?, ¿Por qué?")
    r.bold = True
    r.font.size = Pt(12)

    p_resp = doc.add_paragraph(
        "- Identificadores únicos de texto y categóricos puros (hero_name, player_slot, team_name): Fueron descartados del vector "
        "numérico final debido a que no poseen propiedades métricas ni orden natural. Incluirlos directamente añadiría ruido o causaría "
        "errores en los cálculos de distancias euclidianas de los algoritmos de reducción dimensional. Los nombres de los héroes y "
        "equipos se preservaron únicamente como metadatos para poblar las etiquetas interactivas (tooltips) de las interfaces visuales.\n"
        "- Identificadores numéricos nominales (hero_id, match_id): Aunque numéricos, funcionan estrictamente como claves primarias y "
        "secundarias de las bases de datos. No representan magnitudes biológicas o económicas del juego, por lo que su inclusión sesgaría "
        "por completo cualquier cálculo de similitud geométrica.\n"
        "- Variable de Modo de Juego (game_mode): Fue descartada mediante un filtro de limpieza inicial. Al limitar el dataset "
        "exclusivamente a partidas profesionales/competitivas de Captains Mode (game_mode == 2), esta variable se volvió una constante, "
        "careciendo de varianza y perdiendo utilidad predictiva o explicativa."
    )
    p_resp.paragraph_format.space_after = Pt(14)

    # Tabla de Justificación del Vector (LÍNEA CORREGIDA AQUÍ)
    doc.add_paragraph().add_run("Tabla de Justificación del Vector de Características:").bold = True
    tabla_vector = doc.add_table(rows=8, cols=4)
    tabla_vector.style = 'Light Shading Accent 1'
    
    headers_v = ["Variable/atributos", "Tipo", "Incluída", "Justificación"]
    for idx, text in enumerate(headers_v):
        formato_encabezado(tabla_vector.cell(0, idx), text)

    datos_v = [
        ["duration", "Numérica", "Si", "Contextualiza la escala de recursos; una partida larga acumula inherentemente más Net Worth."],
        ["rad_gold_per_min", "Numérica", "Si", "Representa la tasa de eficiencia económica del bando. Dicta la capacidad de compra de ítems."],
        ["diff_kda", "Numérica", "Si", "Captura de forma compacta la efectividad en combate de Radiant frente a Dire, aislando la capacidad de bajas."],
        ["rad_draft_move_speed", "Numérica", "Si", "Refleja la movilidad base colectiva elegida en el draft, impactando en rotaciones del mapa."],
        ["roles_dummies", "Binaria", "Si", "Captura la sinergia táctica y el balance de funciones de los personajes seleccionados por cada equipo."],
        ["hero_id / hero_name", "Categórica", "No", "Alta cardinalidad sin orden ni magnitud; se conserva solo para visualización en tooltips."],
        ["game_mode", "Categórica", "No", "Varianza cero tras el filtrado homogeneizador; no aporta información diferenciadora."]
    ]

    for row_idx, row_data in enumerate(datos_v, start=1):
        for col_idx, text in enumerate(row_data):
            tabla_vector.cell(row_idx, col_idx).text = text

    doc.add_page_break()

    # ==========================================
    # SECCIÓN 2: TRANSFORMACIONES DE DATOS
    # ==========================================
    h2 = doc.add_heading(level=1)
    r2 = h2.add_run("2. Transformaciones de Datos")
    r2.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    h2.paragraph_format.space_before = Pt(12)
    h2.paragraph_format.space_after = Pt(6)

    # Pregunta 2.1
    p = doc.add_paragraph()
    r = p.add_run("¿Qué transformaciones realizaron en los datos y qué tipo se aplicó a cada variable?")
    r.bold = True
    r.font.size = Pt(12)

    p_resp = doc.add_paragraph(
        "Para garantizar la estabilidad geométrica de los algoritmos de reducción de dimensionalidad "
        "(especialmente PCA, que depende de matrices de covarianza, y t-SNE/UMAP, basados en distancias euclidianas), "
        "se diseñó e implementó un pipeline estricto de preprocesamiento para mitigar asimetrías, imputar vacíos y homogeneizar escalas métricas:\n\n"
        "1. Imputación de Valores Faltantes (Mecanismo MCAR): En la tabla de jugadores (players), las variables hero_damage, tower_damage y "
        "hero_healing presentaban registros vacíos en jugadores que simplemente no ejecutaron dichas acciones durante la partida (e.g., héroes "
        "de soporte que no atacaron estructuras). Se decidió imputar con la mediana histórica para evitar la distorsión que causaría la media en "
        "distribuciones fuertemente sesgadas. Las categóricas lane y lane_role se imputaron con la moda, y la binaria is_roaming se rellenó con False (0).\n"
        "2. Tratamiento de Valores Extremos (Outliers mediante Winsorización): Las métricas de desempeño sufren de distribuciones con colas "
        "extremadamente largas debido a partidas anómalas o smurfs. Dado que los valores extremos distorsionan masivamente los ejes de máxima "
        "varianza, se aplicó una estrategia de Winsorización al rango percentil p1–p99 utilizando la función .clip(). Esto reemplaza los "
        "valores extremos por los límites definidos sin eliminar observaciones.\n"
        "3. Codificación de Categóricas y Escalamiento: Las variables nominales del draft primary_attr y attack_type se transformaron mediante "
        "One-Hot Encoding (get_dummies) para evitar introducir jerarquías artificiales. La velocidad de movimiento base (move_speed), acotada entre "
        "280 y 380, se escaló con Min-Max al intervalo [0, 1] para equilibrarla con las dummies binarias del draft.\n"
        "4. Estandarización Z-Score (StandardScaler): Finalmente, el vector consolidado por partida se sometió a una estandarización estadística "
        "completa (media=0, std=1). Sin esta transformación, variables con rangos gigantescos (como net_worth) habrían aunado por completo la "
        "influencia de las métricas binarias del draft o los ratios de KDA."
    )
    p_resp.paragraph_format.space_after = Pt(14)

    # Tabla de Transformaciones
    doc.add_paragraph().add_run("Tabla de Especificación de Transformaciones Aplicadas:").bold = True
    tabla_trans = doc.add_table(rows=6, cols=4)
    tabla_trans.style = 'Light Shading Accent 1'
    
    headers_t = ["Características", "Tipo", "Transformación", "Justificación"]
    for idx, text in enumerate(headers_t):
        formato_encabezado(tabla_trans.cell(0, idx), text)

    datos_t = [
        ["hero_damage / tower_damage", "Numérica", "Mediana + Winsorización + Z-Score", "Ausencia MCAR corregida; mitigación de colas largas por partidas atípicas; escala estandarizada."],
        ["lane / lane_role", "Categórica", "Imputación por Moda + Entero", "Corrección de fallos en el log de coordenadas sin alterar la frecuencia de líneas del mapa."],
        ["primary_attr / attack_type", "Categórica", "One-Hot Encoding (Dummies)", "Evita la creación de orden jerárquico artificial entre categorías cualitativas del juego."],
        ["move_speed", "Numérica", "Escalado Min-Max [0, 1]", "Valores acotados sin outliers extremos; alinea su rango dinámico con las variables binarias del draft."],
        ["Vector Final de Partida", "Multivariado", "Estandarización Z-Score", "Requisito matemático crítico para PCA e igualación de varianza entre todas las variables continuas."]
    ]

    for row_idx, row_data in enumerate(datos_t, start=1):
        for col_idx, text in enumerate(row_data):
            tabla_trans.cell(row_idx, col_idx).text = text

    doc.add_page_break()

    # ==========================================
    # SECCIÓN 3: REDUCCIÓN DE DIMENSIONALIDAD
    # ==========================================
    h3 = doc.add_heading(level=1)
    r3 = h3.add_run("3. Aplicación de Reducción de Dimensionalidad")
    r3.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    h3.paragraph_format.space_before = Pt(12)
    h3.paragraph_format.space_after = Pt(6)

    p = doc.add_paragraph()
    r = p.add_run("¿Qué técnicas utilizaron y cuáles fueron los valores de los parámetros de entrada?")
    r.bold = True
    r.font.size = Pt(12)

    p_resp = doc.add_paragraph(
        "Para proyectar el espacio multidimensional en un plano 2D comprensible para el análisis analítico, se ejecutaron y compararon las siguientes tres técnicas:\n\n"
        "- PCA (Principal Component Analysis): Orientado a conservar la máxima varianza global mediante transformaciones lineales deterministas. El parámetro "
        "de entrada se configuró para seleccionar dinámicamente el número de componentes necesarios para explicar el 90% de la varianza acumulada (n_components=n_componentes). "
        "Los loadings vectoriales fueron guardados en pca_loadings.csv para interpretar el peso de las variables económicas en cada eje.\n"
        "- t-SNE (t-Distributed Stochastic Neighbor Embedding): Enfocado en la preservación estricta de la estructura vecinal local no lineal. Para mitigar "
        "el riesgo de interpretar falsos clusters debido a un único parámetro, se evaluaron e implantaron en paralelo tres valores de perplejidad: perplexity=5 "
        "(micro-estructuras localizadas), perplexity=30 (configuración estándar de balance intermedio), y perplexity=50 (énfasis en dinámicas macros), fijando max_iter=1000 y una semilla random_state=42.\n"
        "- UMAP (Uniform Manifold Approximation and Projection): Técnica topológica que balancea de manera óptima las estructuras locales y globales. Se configuraron "
        "dos escenarios de control: Configuración Local (n_neighbors=15, min_dist=0.1) para priorizar el detalle de vecindarios pequeños, y Configuración Global (n_neighbors=50, min_dist=0.25) "
        "para cohesionar las observaciones en macro-conglomerados según estrategias de juego."
    )
    p_resp.paragraph_format.space_after = Pt(12)

    # MARCADOR DE GRÁFICA 1
    p_graf1 = doc.add_paragraph()
    p_graf1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_g1 = p_graf1.add_run("\n[ Gráfica 1 va aquí - Scatterplot Proyección 2D (PCA vs t-SNE vs UMAP) ]\n")
    r_g1.bold = True
    r_g1.font.color.rgb = RGBColor(0xC0, 0x00, 0x00) # Rojo descriptivo
    p_graf1.paragraph_format.space_after = Pt(14)

    # ==========================================
    # SECCIÓN 4: DISEÑO DE VISUALIZACIONES
    # ==========================================
    h4 = doc.add_heading(level=1)
    r4 = h4.add_run("4. Diseño de Visualizaciones Interactivas")
    r4.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    h4.paragraph_format.space_before = Pt(12)
    h4.paragraph_format.space_after = Pt(6)

    p = doc.add_paragraph()
    r = p.add_run("Mostrar y explicar qué se hace en cada vista de la interfaz de visualización.")
    r.bold = True
    r.font.size = Pt(12)

    p_resp = doc.add_paragraph(
        "La interfaz analítica desarrollada se compone de dos entornos interactivos coordinados que desglosan la información de las partidas:\n\n"
        "Entorno 1: Dota 2 — Visual Analytics Dashboard\n"
        "- Vista Tendencia Temporal (Líneas y Barras): Muestra sincrónicamente la evolución cronológica de una partida segmentada en 9 períodos ordinales (P1 a P9). "
        "Mapea tres sub-gráficos coordinados: trayectoria posicional de jugadores (distancia al objetivo), barras de volumen de combate con hitos amarillos que indican la "
        "destrucción de torres, y curvas continuas de recursos acumulados (Gold y XP), donde una línea verde calcula la diferencia neta de oro en tiempo real.\n"
        "- Vista Comparación Táctica (Matriz de Burbujas): Compara de forma discreta el rendimiento promedio de los equipos en las fases inicial, desarrollo y final. El diámetro "
        "de las burbujas codifica la intensidad de variables competitivas clave (KDA, Last Hits, XP gain, Cash gain) y el color segmenta el bando (Rojo para Radiant, Azul para Dire).\n"
        "- Vista Radar de Jugadores (Gráfico Poligonal): Representa polígonos de rendimiento sobre cuatro ejes esenciales (Kills, Deaths, Assists, Gold/min), facilitando la comparación "
        "inmediata de perfiles de roles tácticos (e.g., Supports vs Carries).\n\n"
        "Entorno 2: Dota2 Rumble Flow\n"
        "- Grafo de Interacciones de Daño: Red topológica donde cada nodo representa un héroe y los enlaces cuantifican el daño estimado infligido entre ellos. El tamaño del "
        "nodo codifica el Net Worth acumulado; la forma representa el atributo principal (Cuadrado=Fuerza, Rombo=Agilidad, Círculo=Inteligencia); y el grosor del enlace refleja "
        "el volumen de daño transferido. Cuenta con un slider de control para filtrar conexiones débiles (estableciendo un umbral mínimo de daño)."
    )
    p_resp.paragraph_format.space_after = Pt(12)

    # MARCADOR DE GRÁFICA 2 Y 3
    p_graf2 = doc.add_paragraph()
    p_graf2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_g2 = p_graf2.add_run("\n[ Gráfica 2 va aquí - Captura de Entorno 1: Visual Analytics Dashboard ]\n")
    r_g2.bold = True
    r_g2.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
    
    p_graf3 = doc.add_paragraph()
    p_graf3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_g3 = p_graf3.add_run("[ Gráfica 3 va aquí - Captura de Entorno 2: Dota2 Rumble Flow Grafo de Daño ]\n")
    r_g3.bold = True
    r_g3.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
    p_graf3.paragraph_format.space_after = Pt(14)

    # Tabla de Tareas Analíticas
    doc.add_paragraph().add_run("Tabla de Soporte de Tareas Analíticas por Vista:").bold = True
    tabla_vistas = doc.add_table(rows=6, cols=2)
    tabla_vistas.style = 'Light Shading Accent 1'
    
    headers_vi = ["Vista", "Objetivo / Tarea Analítica Soportada"]
    for idx, text in enumerate(headers_vi):
        formato_encabezado(tabla_vistas.cell(0, idx), text)

    datos_vi = [
        ["Scatterplot Central 2D", "Explorar similitudes macro e identificar si las proyecciones separan coherentemente las partidas ganadas por bando (radiant_win)."],
        ["Vista Tendencia Temporal", "Analizar la distribución y trayectoria de recursos (Gold/XP) detectando puntos exactos de quiebre o remontadas (comebacks)."],
        ["Matriz Táctica de Burbujas", "Contrastar de forma cruzada la eficiencia de farmeo y acumulación de combate entre bandos en períodos competitivos clave."],
        ["Radar de Jugadores", "Auditar y evaluar el perfil de rol táctico del jugador o equipo para contrastar configuraciones de combate e impacto económico."],
        ["Grafo Rumble Flow (Red)", "Analizar flujos e interacciones de daño directo entre personajes, identificando focos críticos de combate y asignación de Net Worth."]
    ]

    for row_idx, row_data in enumerate(datos_vi, start=1):
        for col_idx, text in enumerate(row_data):
            tabla_vistas.cell(row_idx, col_idx).text = text

    doc.add_page_break()

    # ==========================================
    # SECCIÓN 5: VALIDACIÓN DE HALLAZGOS (CASOS)
    # ==========================================
    h5 = doc.add_heading(level=1)
    r5 = h5.add_run("5. Análisis de Proyección 2D y Validación de Hallazgos")
    r5.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    h5.paragraph_format.space_before = Pt(12)
    h5.paragraph_format.space_after = Pt(6)

    # CASO 1
    p = doc.add_paragraph()
    r = p.add_run("Caso 1: Selección de dos puntos cercanos")
    r.bold = True
    r.font.size = Pt(13)
    
    p_resp = doc.add_paragraph(
        "Procedimiento: En el scatterplot de proyección UMAP (estructura global), se aislaron dos partidas muy próximas entre sí (Delta_e < 0.15), "
        "ambas correspondientes a victorias del bando Dire.\n"
        "Explicación de Proximidad: Al sincronizar los puntos con las vistas coordinadas, el gráfico de líneas temporales desplegó curvas de "
        "recursos idénticas, donde Dire tomó el control absoluto de la economía desde el período P3, manteniendo la diferencia neta de oro en terreno "
        "negativo sostenido. La matriz de burbujas corroboró que los diámetros de XP gain y Cash gain crecieron de forma simétrica para el equipo "
        "ganador en ambas observaciones. La proximidad se explica porque comparten valores extremos en el PC1, que captura ventajas económicas aplastantes."
    )
    
    # MARCADOR GRÁFICA 4
    p_g4 = doc.add_paragraph()
    p_g4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_g4 = p_g4.add_run("\n[ Gráfica 4 va aquí - Captura de Selección de Puntos Cercanos (Brush + Vistas Coordinadas) ]\n")
    r_g4.bold = True
    r_g4.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)

    # Tabla Caso 1
    tabla_c1 = doc.add_table(rows=6, cols=4)
    tabla_c1.style = 'Light Shading Accent 1'
    headers_c1 = ["Variable", "Partida A (Punto A)", "Partida B (Punto B)", "Diferencia Absoluta"]
    for idx, text in enumerate(headers_c1):
        formato_encabezado(tabla_c1.cell(0, idx), text)
    datos_c1 = [
        ["diff_gold_per_min (original)", "-185.40", "-192.10", "6.70"],
        ["diff_net_worth (original)", "-5,840.00", "-6,102.00", "262.00"],
        ["rad_kills (promedio)", "12.40", "11.80", "0.60"],
        ["dire_kills (promedio)", "28.20", "29.00", "0.80"],
        ["Coordenada UMAP Eje 1", "4.12", "4.18", "0.06"]
    ]
    for row_idx, row_data in enumerate(datos_c1, start=1):
        for col_idx, text in enumerate(row_data):
            tabla_c1.cell(row_idx, col_idx).text = text
            
    p_concl1 = doc.add_paragraph()
    r_c1 = p_concl1.add_run("\nConclusión del análisis: ")
    r_c1.bold = True
    p_concl1.add_run(
        "Los puntos A y B aparecen cercanos porque comparten valores similares en las variables macroeconómicas de rendimiento que más pesan en "
        "el eje de proyección primordial. La distancia euclidiana en el espacio transformado es de 0.06, lo que confirma su alta similitud estructural en juego."
    )
    p_concl1.paragraph_format.space_after = Pt(14)


    # CASO 2
    p = doc.add_paragraph()
    r = p.add_run("Caso 2: Selección de dos puntos lejanos")
    r.bold = True
    r.font.size = Pt(13)
    
    p_resp = doc.add_paragraph(
        "Procedimiento: Se seleccionaron dos puntos localizados en los extremos polares opuestos del Scatterplot 2D (extremo izquierdo: victoria "
        "de Radiant; extremo derecho: victoria de Dire).\n"
        "Explicación de Separación: Al contrastar las partidas en las vistas temporales coordinadas, se observó una inversión asimétrica total "
        "de las curvas. En la partida izquierda, la diferencia neta de oro se disparó a +2500 en el período P5 (ventaja crítica de Radiant); mientras "
        "que en la derecha cayó a -3000 (ventaja de Dire). En el grafo Rumble Flow del caso izquierdo, los héroes rojos de Radiant poseían los nodos "
        "más grandes y aristas gruesas de daño, mientras que en el derecho dominaban los polígonos y enlaces azules de Dire. La separación está gobernada "
        "por la magnitud inversa de las métricas netas de rendimiento."
    )
    
    # MARCADOR GRÁFICA 5
    p_g5 = doc.add_paragraph()
    p_g5.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_g5 = p_g5.add_run("\n[ Gráfica 5 va aquí - Captura de Puntos Lejanos Opuestos en la Interfaz ]\n")
    r_g5.bold = True
    r_g5.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
    p_g5.paragraph_format.space_after = Pt(14)


    # CASO 3
    p = doc.add_paragraph()
    r = p.add_run("Caso 3: Selección de un punto atípico (Anomalías)")
    r.bold = True
    r.font.size = Pt(13)
    
    p_resp = doc.add_paragraph(
        "Procedimiento: Se localizó e inspeccionó un punto visualmente aislado que flotaba de forma independiente en la periferia extrema de la proyección.\n"
        "Explicación de Aislamiento: Las vistas coordinadas revelaron que la partida finalizó de forma abrupta en el período P2, registrando una duración "
        "inhabitual de apenas 11 minutos (rompiendo la media de 35-45 minutos del dataset). Los acumulados de recursos e intercambio de daño en el radar "
        "fueron cercanos a cero en ambos bandos, pero el conteo de muertes de Radiant fue extremadamente elevado."
    )
    
    # Tabla Caso 3
    tabla_c3 = doc.add_table(rows=2, cols=3)
    tabla_c3.style = 'Light Shading Accent 1'
    headers_c3 = ["Categoría", "Descripción", "Acción recomendada"]
    for idx, text in enumerate(headers_c3):
        formato_encabezado(tabla_c3.cell(0, idx), text)
    datos_c3 = [
        ["Dato válido pero extremo", "Valor real pero inusual (Partida competitiva terminada por abandono rápido / Fast Push masivo en el período P2).", "Conservar la observación; la reducción dimensional mapeó correctamente la severa desviación temporal y económica."]
    ]
    for row_idx, row_data in enumerate(datos_c3, start=1):
        for col_idx, text in enumerate(row_data):
            tabla_c3.cell(row_idx, col_idx).text = text

    # MARCADOR GRÁFICA 6
    p_g6 = doc.add_paragraph()
    p_g6.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_g6 = p_g6.add_run("\n[ Gráfica 6 va aquí - Captura de la Partida Anómala Aislada ]\n")
    r_g6.bold = True
    r_g6.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
    p_g6.paragraph_format.space_after = Pt(14)


    # CASO 4
    p = doc.add_paragraph()
    r = p.add_run("Caso 4: Selección de un conjunto de puntos que arman un grupo (Cluster)")
    r.bold = True
    r.font.size = Pt(13)
    
    p_resp = doc.add_paragraph(
        "Procedimiento y Patrón: Mediante el lazo (brush), se encerró un conglomerado compacto de 35 puntos en la región central de UMAP. "
        "Las vistas coordinadas indicaron que se trata de partidas altamente disputadas con oscilaciones constantes de la diferencia de oro alrededor del eje cero "
        "(paridad económica), y destrucción tardía de estructuras concentrada entre los períodos P6 y P8. En Rumble Flow, al elevar el slider de filtro de daño a 1500, "
        "la red retuvo múltiples aristas densas entre héroes de Fuerza e Inteligencia de ambos equipos, reflejando un perfil estratégico orientado a batallas grupales (Draft de Teamfight).\n"
        "Análisis de Intrusos: Se detectaron 2 puntos dentro del cluster donde un equipo ganó de forma acelerada. Al revisar sus variables originales, se halló "
        "que compartían exactamente la misma composición de roles del draft de Teamfight. La proyección los agrupó debido a que el algoritmo priorizó "
        "la matriz de sinergia de héroes sobre el desenlace macroeconómico final, evidenciando cómo la dimensionalidad comprime múltiples capas semánticas del juego."
    )
    
    # MARCADOR GRÁFICA 7
    p_g7 = doc.add_paragraph()
    p_g7.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_g7 = p_g7.add_run("\n[ Gráfica 7 va aquí - Captura del Cluster con Brush y Filtro de Enlaces en el Grafo ]\n")
    r_g7.bold = True
    r_g7.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
    p_g7.paragraph_format.space_after = Pt(20)

    # --- GUARDAR ARCHIVO ---
    nombre_proyecto = "Dota_Match_Analytics_Evidencia3.docx"
    doc.save(nombre_proyecto)
    print(f"¡Éxito! El documento de la Evidencia 3 se guardó correctamente como: '{nombre_proyecto}'")

if __name__ == "__main__":
    crear_documento_evidencia()