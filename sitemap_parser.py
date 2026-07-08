# sitemap_parser.py
import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry
from bs4 import BeautifulSoup
import pandas as pd
import re
import time

TAXONOMIA = {
    "Anatomía Financiera": ["General"],
    "Economía": ["Macro", "Finanzas", "Sector-publico", "Asociaciones", "Licitaciones", "Economia-social", "Entidades", "Criptomonedas"],
    "Empresas": ["Pymes", "Startups", "Franquicias", "Autonomos", "Mujeres-al-timon", "Liderazgo", "Grandes-empresas"],
    "Mercados": ["Mercados-bursatiles", "Conceptos-bolsa-inversion"],
    "I+D+I": ["Ciencia", "Tecnologia", "Digitalizacion-empresas", "Innovacion"],
    "Marketing": ["Plan-marketing", "Digital-marketing", "Marketing-directo"],
    "Living": ["Estilo-de-vida", "Cultura", "Gastronomia"],
    "Destinos": ["Espana"]
}

def crear_sesion_con_reintentos():
    session = requests.Session()
    retry_strategy = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=[500, 502, 503, 504],
        raise_on_status=False
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session

def normalizar_categoria(texto_html):
    t = texto_html.strip().lower().replace("í", "i").replace("ó", "o")
    for cat_real in TAXONOMIA.keys():
        c_mod = cat_real.lower().replace("í", "i").replace("ó", "o").replace("+", "")
        if c_mod == t or t in c_mod:
            return cat_real
    return texto_html.capitalize()

def scrapear_breadcrumbs_reales(session, url, headers):
    try:
        response = session.get(url, headers=headers, timeout=8)
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            breadcrumb_element = soup.select_one("div.nm.np.mt40.height22")
            if not breadcrumb_element:
                breadcrumb_element = soup.select_one(".entry-category, .meta-category, .category-link")
            
            if breadcrumb_element:
                links = [el.text.strip() for el in breadcrumb_element.find_all("a") if el.text.strip()]
                if not links:
                    text_raw = breadcrumb_element.text.strip()
                    links = [e.strip() for e in re.split(r'[/›>»]', text_raw) if e.strip()]
                links = [l for l in links if l.lower() not in ["inicio", "home", "economía 3", "economia 3"]]
                if len(links) >= 2:
                    return normalizar_categoria(links[0]), links[1].capitalize()
                elif len(links) == 1:
                    return normalizar_categoria(links[0]), "General"
            
            meta_section = soup.find("meta", property="article:section")
            if meta_section and meta_section.get("content"):
                return normalizar_categoria(meta_section["content"]), "General"
    except Exception:
        pass
    return None

def clasificar_url_por_taxonomia(partes_url, slug_limpio):
    for parte in partes_url:
        parte_low = parte.lower()
        for cat_oficial, subcats in TAXONOMIA.items():
            if parte_low == cat_oficial.lower().replace("í", "i").replace("ó", "o").replace("+", ""):
                for sub in partes_url:
                    if sub.lower() in [s.lower() for s in subcats]:
                        return cat_oficial, sub.capitalize()
                return cat_oficial, "General"
    return None

def extraer_urls_de_sitemap_especifico(session, url_sitemap, tipo_contenido, sitemap_name, headers, max_scraping_urls=100):
    data = []
    try:
        response = session.get(url_sitemap, headers=headers, timeout=25)
        if response.status_code != 200:
            print(f"   ⚠️ No se pudo acceder a {sitemap_name} (Status: {response.status_code})")
            return data
            
        soup = BeautifulSoup(response.content, 'xml')
        urls = soup.find_all('url')
        total_urls = len(urls)
        
        print(f"   📊 [{sitemap_name}] Detectadas {total_urls} URLs totales.")
        
        scraping_count = 0
        for count, url in enumerate(urls, 1):
            loc = url.find('loc').text if url.find('loc') else ""
            lastmod = url.find('lastmod').text if url.find('lastmod') else "2026-01-01"
            
            if not loc or "sitemap" in loc:
                continue
                
            ruta_limpia = loc.replace("https://economia3.com/", "").strip("/")
            partes = [p for p in ruta_limpia.split("/") if p]
            if not partes:
                continue
                
            slug_final = partes[-1]
            slug_limpio = re.sub(r'^\d+-?', '', slug_final)
            partes_filtradas = [p for p in partes if not re.match(r'^\d+$', p)]
            
            # Forzar categoría raíz según el sitemap semántico de procedencia (Ahorra peticiones HTML)
            if "economia-sitemap" in sitemap_name:
                categoria, subcategoria = "Economía", "General"
            elif "empresas-sitemap" in sitemap_name:
                categoria, subcategoria = "Empresas", "General"
            elif "opinion-sitemap" in sitemap_name:
                categoria, subcategoria = "Opinión", "General"
            else:
                # Si es un sitemap general/evergreen/tag, aplicamos el clasificador rápido
                resultado_clasificacion = clasificar_url_por_taxonomia(partes_filtradas, slug_limpio)
                if resultado_clasificacion:
                    categoria, subcategoria = resultado_clasificacion
                else:
                    # Raspado HTML inteligente controlado por límites
                    if scraping_count < max_scraping_urls:
                        scraping_count += 1
                        print(f"   🔍 [{sitemap_name}] Scraping HTML ({scraping_count}/{max_scraping_urls}): {slug_limpio[:30]}...")
                        resultado_html = scrapear_breadcrumbs_reales(session, loc, headers)
                        if resultado_html:
                            categoria, subcategoria = resultado_html
                        else:
                            categoria = "Marketing" if "resenas" in slug_limpio or "google" in slug_limpio else "Economía"
                            subcategoria = "General"
                        time.sleep(0.1)
                    else:
                        categoria = "Marketing" if "resenas" in slug_limpio or "google" in slug_limpio else "Economía"
                        subcategoria = "General"
                
            data.append({
                "url": loc,
                "tipo": tipo_contenido,
                "titulo": slug_limpio.replace("-", " ").capitalize(),
                "categoria": categoria,
                "subcategoria": subcategoria,
                "tags": slug_limpio.replace("-", ", "),
                "fecha_publicacion": lastmod[:10]
            })
    except Exception as e:
        print(f"⚠️ Error procesando {sitemap_name}: {e}")
    return data

def ejecutar_rastreo_sitemaps_interes():
    """Ejecuta de forma secuencial la extracción controlada de los 7 sitemaps solicitados."""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) SEO-Data-Suite/6.0'}
    session = crear_sesion_con_reintentos()
    all_data = []
    
    # MAPEO DE TUS SITEMAPS DE INTERÉS CON SU TIPOLOGÍA CORRESPONDIENTE
    SITEMAPS_ESTRATEGICOS = [
        {"url": "https://economia3.com/evergreen-post-sitemap.xml", "tipo": "evergreen", "name": "evergreen-sitemap"},
        {"url": "https://economia3.com/economia-sitemap.xml", "tipo": "noticia", "name": "economia-sitemap"},
        {"url": "https://economia3.com/editorial-complementario-sitemap.xml", "tipo": "noticia", "name": "editorial-sitemap"},
        {"url": "https://economia3.com/empresas-sitemap.xml", "tipo": "noticia", "name": "empresas-sitemap"},
        {"url": "https://economia3.com/opinion-sitemap.xml", "tipo": "noticia", "name": "opinion-sitemap"},
        {"url": "https://economia3.com/regional-sitemap.xml", "tipo": "noticia", "name": "regional-sitemap"},
        {"url": "https://economia3.com/tag-sitemap.xml", "tipo": "noticia", "name": "tag-sitemap"}
    ]
    
    print("="*60)
    print("🚀 ARRANCANDO EXTRACCIÓN AVANZADA DE SITEMAPS DE INTERÉS")
    print("="*60)
    
    for item in SITEMAPS_ESTRATEGICOS:
        print(f"\n📡 Conectando con: {item['url']}")
        # Extraemos hasta 100 URLs de cada uno para poblar de verdad los bloques semánticos
        urls_sitemap = extraer_urls_de_sitemap_especifico(session, item['url'], item['tipo'], item['name'], headers, max_scraping_urls=100)
        all_data.extend(urls_sitemap)
        
    # Consolidación de base de datos eliminando duplicados por URL de destino
    df_final = pd.DataFrame(all_data).drop_duplicates(subset=["url"])
    df_final.to_csv("economia3_inventario.csv", index=False, encoding="utf-8")
    
    print("\n" + "="*60)
    print(f"✅ EXTRACCIÓN TERMINADA. Base de datos cacheada con {len(df_final)} URLs reales.")
    print("="*60)
    return df_final

if __name__ == "__main__":
    ejecutar_rastreo_sitemaps_interes()