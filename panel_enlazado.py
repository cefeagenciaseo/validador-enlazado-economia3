# panel_enlazado.py
import streamlit as st
import pandas as pd
import re

# Configuración del Toolkit Visual de la Agencia
st.set_page_config(page_title="Economía 3 - Panel de Enlazado Interno", layout="wide")

st.markdown("# 🔌 Sistema de Enlazado Interno · Economía 3")
st.caption("Foco: Módulos dinámicos y distribución de autoridad semántica (Junio 2026)")
st.markdown("---")

# MAPEO DE LA ANATOMÍA DEL PERIÓDICO (Jerarquía Oficial)
JERARQUIA_E3 = {
    "Anatomía Financiera": ["General"],
    "Economía": ["Macro", "Finanzas", "Sector-publico", "Asociaciones", "Licitaciones", "Economia-social", "Entidades", "Criptomonedas"],
    "Empresas": ["Pymes", "Startups", "Franquicias", "Autonomos", "Mujeres-al-timon", "Liderazgo", "Grandes-empresas"],
    "Mercados": ["Mercados-bursatiles", "Conceptos-bolsa-inversion"],
    "I+D+I": ["Ciencia", "Tecnologia", "Digitalizacion-empresas", "Innovacion"],
    "35 Aniversario": ["General"],
    "Opinión": ["General"],
    "Marketing": ["Plan-marketing", "Digital-marketing", "Marketing-directo"],
    "Formación": ["General"],
    "Emprender": ["General"],
    "Sector Inmobiliario": ["General"],
    "Salud": ["General"],
    "Hostelería y Turismo": ["General"],
    "Motor": ["General"],
    "Recursos Humanos": ["General"],
    "Legal": ["General"],
    "Energía": ["General"],
    "Transporte y Logística": ["General"],
    "Agro": ["General"],
    "Living": ["Estilo-de-vida", "Cultura", "Gastronomia"],
    "Destinos": ["Espana"]
}

@st.cache_data
def load_data():
    try:
        df = pd.read_csv("economia3_inventario.csv")
    except FileNotFoundError:
        st.warning("No se encontró el CSV. Inicializando datos por sitemap...")
        from sitemap_parser import procesar_sitemap_index_completo
        df = procesar_sitemap_index_completo()
    return df

df_inventario = load_data()

# ==========================================
# MOTOR LOGIC: FILTRADO ESTRICTO DE /TEMA/ Y /TAG/
# ==========================================
def obtener_enlaces_relacionados(df, url_actual, tipo_buscado, categoria, subcategoria, tags_actuales, titulo_buscado, max_resultados):
    """
    Busca enlaces cruzados aplicando: Coincidencia de Entidad -> Tags -> Subcategoría -> Categoría -> General.
    Excluye la propia URL y filtra de forma estricta las URLs de tipo /tema/, /tag/ o /categoria/.
    """
    # Filtro base por tipología y exclusión de sí mismo
    pool = df[(df['url'] != url_actual) & (df['tipo'] == tipo_buscado)].copy()
    
    # ❌ FILTRO CRÍTICO: Eliminamos del pool cualquier URL que apunte a listados (temas/tags)
    pool = pool[~pool['url'].str.contains(r'/tema/|/tag/|/categoria/', case=False, na=False)]
    
    enlaces_acumulados = pd.DataFrame()
    
    # Prioridad 1: Coincidencia de palabras clave/entidades en el título
    if isinstance(titulo_buscado, str) and len(titulo_buscado.strip()) > 2:
        query_limpia = titulo_buscado.lower().replace("el ", "").replace("la ", "").strip()
        match_entidad = pool[pool['titulo'].str.contains(query_limpia, case=False, na=False)]
        enlaces_acumulados = pd.concat([enlaces_acumulados, match_entidad]).drop_duplicates()

    # Prioridad 2: Buscar por Tags compartidos si faltan huecos
    if len(enlaces_acumulados) < max_resultados and isinstance(tags_actuales, str) and tags_actuales.strip():
        list_tags = [t.strip() for t in tags_actuales.split(",")]
        regex_tags = "|".join(list_tags)
        match_tags = pool[pool['tags'].str.contains(regex_tags, case=False, na=False)]
        enlaces_acumulados = pd.concat([enlaces_acumulados, match_tags]).drop_duplicates()
        
    # Prioridad 3: Fallback a Subcategoría jerárquica exacta
    if len(enlaces_acumulados) < max_resultados:
        match_subcat = pool[pool['subcategoria'] == subcategoria]
        enlaces_acumulados = pd.concat([enlaces_acumulados, match_subcat]).drop_duplicates()
        
    # Prioridad 4: Fallback a Categoría Principal
    if len(enlaces_acumulados) < max_resultados:
        match_cat = pool[pool['categoria'] == categoria]
        enlaces_acumulados = pd.concat([enlaces_acumulados, match_cat]).drop_duplicates()
        
    # Prioridad 5: Fallback General
    if len(enlaces_acumulados) < max_resultados:
        enlaces_acumulados = pd.concat([enlaces_acumulados, pool]).drop_duplicates()
        
    # Ordenamos por fecha para favorecer frescura
    enlaces_acumulados =Enlaces_acumulados = enlaces_acumulados.sort_values(by="fecha_publicacion", ascending=False)
    return enlaces_acumulados.head(max_resultados)

# ==========================================
# NAVEGACIÓN POR PESTAÑAS
# ==========================================
tab1, tab2, tab3 = st.tabs(["✍️ Asistente Editorial", "⚙️ Simulador de Plantillas", "🔍 Auditoría SEO de Control"])

# PESTAÑA 1: ASISTENTE EDITORIAL
with tab1:
    st.subheader("Fase 1: Flujo diario para redactores")
    st.markdown("Genera recomendaciones basadas en la coincidencia exacta de entidades y la jerarquía oficial del medio.")
    
    col1, col2 = st.columns(2)
    with col1:
        nuevo_titulo = st.text_input("Título de la nueva noticia / artículo (Entidad a buscar):", "Corte Inglés")
        nuevo_tipo = st.selectbox("Tipo de contenido:", ["noticia", "evergreen"])
        nuevos_tags = st.text_input("Etiquetas (separadas por comas):", "empresas, tiendas, valencia")
        
    with col2:
        categorias_oficiales = list(JERARQUIA_E3.keys())
        nueva_cat = st.selectbox("Categoría Principal:", categorias_oficiales)
        subcategorias_permitidas = JERARQUIA_E3[nueva_cat]
        nueva_subcat = st.selectbox("Subcategoría dependiente:", subcategorias_permitidas)
        
    if st.button("✨ Generar Bloques de Enlazado"):
        st.markdown("---")
        st.markdown("### 📋 Enlaces sugeridos por relevancia:")
        
        tipo_a_buscar = "evergreen" if nuevo_tipo == "noticia" else "noticia"
        resultados = obtener_enlaces_relacionados(df_inventario, "nueva_url", tipo_a_buscar, nueva_cat, nueva_subcat, nuevos_tags, nuevo_titulo, 4)
        
        if nuevo_tipo == "noticia":
            st.info(f"**Bloque SEO 1 · Contexto Relacionado (Artículos Evergreen) para '{nuevo_titulo}'**")
            resultados_noticia = resultados.head(2)
            if len(resultados_noticia) >= 2:
                for idx, row in resultados_noticia.iterrows():
                    st.markdown(f"🔗 **[{row['titulo']}]({row['url']})**")
            else:
                st.error("🚨 **Bloque Ocultado:** No hay suficientes contenidos evergreen hermanos para esta vertical.")
        else:
            st.info(f"**Bloque SEO 1 · Actualidad Relacionada (Noticias Recientes) para '{nuevo_titulo}'**")
            if len(resultados) >= 2:
                for idx, row in resultados.iterrows():
                    st.markdown(f"🔗 **[{row['titulo']}]({row['url']})** — *Publicado el: {row['fecha_publicacion']}*")
            else:
                st.error("🚨 **Bloque Ocultado:** Falta de actualidad reciente asociada a esta entidad.")

# PESTAÑA 2: SIMULADOR DE PLANTILLAS
with tab2:
    st.subheader("⚙️ Validación de bloques automáticos por URL")
    st.markdown("Simula exactamente qué enlaces pintaría el algoritmo al final de un artículo real guardado en el sitemap.")
    
    url_seleccionada = st.selectbox("Selecciona una URL del sitemap para auditar:", df_inventario['url'].unique())
    target_row = df_inventario[df_inventario['url'] == url_seleccionada].iloc[0]
    
    st.markdown("---")
    col_info1, col_info2, col_info3 = st.columns(3)
    col_info1.markdown(f"**Tipo de plantilla:** `{target_row['tipo'].upper()}`")
    col_info2.markdown(f"**Categoría asignada:** `{target_row['categoria']}`")
    col_info3.markdown(f"**Subcategoría:** `{target_row['subcategoria']}`")
    st.markdown(f"**Título detectado en la web:** *{target_row['titulo']}*")
    st.markdown("---")
    
    if target_row['tipo'] == 'evergreen':
        st.info("🧱 **Renderizando Plantilla Automática Inferior para Artículos Evergreen (Sección 04)**")
        
        b1 = obtener_enlaces_relacionados(df_inventario, url_seleccionada, "noticia", target_row['categoria'], target_row['subcategoria'], target_row['tags'], target_row['titulo'], 4)
        st.markdown("#### 1️⃣ Bloque: Actualidad Relacionada (Límite: 4 Noticias)")
        if len(b1) >= 2:
            st.dataframe(b1[['titulo', 'url', 'fecha_publicacion']], use_container_width=True)
        else:
            st.error("🚨 **Bloque Ocultado (Sección 08):** No hay masa crítica de noticias recientes (Mínimo requerido: 2).")
            
        b2 = obtener_enlaces_relacionados(df_inventario, url_seleccionada, "evergreen", target_row['categoria'], target_row['subcategoria'], target_row['tags'], target_row['titulo'], 3)
        st.markdown("#### 2️⃣ Bloque: Más contenidos sobre este tema (Límite: 3 Evergreen)")
        if len(b2) >= 2:
            st.dataframe(b2[['titulo', 'url']], use_container_width=True)
        else:
            st.error("🚨 **Bloque Ocultado (Sección 08):** No hay suficientes contenidos estables hermanos.")
            
    else:
        st.info("🧱 **Renderizando Plantilla Automática Inferior para Noticias (Sección 05)**")
        
        b1_n = obtener_enlaces_relacionados(df_inventario, url_seleccionada, "evergreen", target_row['categoria'], target_row['subcategoria'], target_row['tags'], target_row['titulo'], 2)
        st.markdown("#### 1️⃣ Bloque: Contexto Relacionado / Para entender esta noticia (Límite: 2 Evergreen)")
        if len(b1_n) >= 2:
            st.dataframe(b1_n[['titulo', 'url']], use_container_width=True)
        else:
            st.error("🚨 **Bloque Ocultado (Sección 08):** No existen 2 contenidos útiles de contexto temático.")

# PESTAÑA 3: AUDITORÍA SEO DE CONTROL
with tab3:
    st.subheader("🔍 Cuadro de Mando de Higiene y Masa Crítica")
    st.markdown("Análisis masivo del sitemap para detectar puntos ciegos y caídas de rendimiento (Sección 09: Reglas de control).")
    
    col_m1, col_m2, col_m3 = st.columns(3)
    col_m1.metric("URLs indexadas en Evergreen", len(df_inventario[df_inventario['tipo'] == 'evergreen']))
    col_m2.metric("Noticias de Actualidad cruzadas", len(df_inventario[df_inventario['tipo'] == 'noticia']))
    col_m3.metric("Secciones Activas Analizadas", f"{len(df_inventario['categoria'].unique())} Verticales")
    
    st.markdown("---")
    st.markdown("### 🚨 Informe de Riesgo Semántico (Silos vacíos detectados automáticamente)")
    
    alertas_riesgo = []
    df_solo_evergreen = df_inventario[df_inventario['tipo'] == 'evergreen'].head(40)
    
    for idx, r in df_solo_evergreen.iterrows():
        b_test = obtener_enlaces_relacionados(df_inventario, r['url'], "evergreen", r['categoria'], r['subcategoria'], r['tags'], r['titulo'], 3)
        if len(b_test) < 2:
            alertas_riesgo.append({
                "URL en Riesgo de Aislamiento": r['url'],
                "Categoría Principal": r['categoria'],
                "Subcategoría": r['subcategoria'],
                "Estado en Web real": "⚠️ OCULTADO (Masa crítica < 2)"
            })
            
    if alertas_riesgo:
        st.table(pd.DataFrame(alertas_riesgo))
    else:
        st.success("¡Higiene perfecta! Todas las secciones disponen de masa crítica suficiente para interconectarse.")