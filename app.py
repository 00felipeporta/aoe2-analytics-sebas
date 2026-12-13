import base64  # Permite codificar imágenes PNG/JPG en texto base64 para incrustarlas en HTML
from pathlib import Path  # Permite verificar rutas de archivos de forma multiplataforma
from urllib.parse import quote  # Permite codificar nombres de secciones para enlaces URL
import numpy as np  # Permite calcular desplazamientos (jitter) para evitar solapamientos
import pandas as pd  # Permite cargar, filtrar y manipular el dataset de partidas
import plotly.express as px  # Permite crear gráficos interactivos exploratorios
import plotly.graph_objects as go  # Permite construir gráficos avanzados con capas y anotaciones
import streamlit as st  # Framework para construir la aplicación web interactiva
import streamlit.components.v1 as components  # Permite ejecutar JS ligero para evitar el teclado móvil en selectores
from sklearn.ensemble import RandomForestClassifier  # Modelo predictivo para el simulador en vivo

# Configuración inicial de la página en modo ancho
st.set_page_config(page_title="AoE2 Analytics | Sebastian", layout="wide")


# Detecta si el usuario accede desde un smartphone leyendo el User-Agent del navegador
def detectar_celular():
    try:
        user_agent = st.context.headers.get("User-Agent", "").lower()
        palabras_movil = ("android", "iphone", "ipad", "ipod", "mobile", "opera mini", "iemobile")
        return any(palabra in user_agent for palabra in palabras_movil)
    except Exception:
        return False


es_celular = detectar_celular()

# Lista limpia de vistas (coincide con los títulos de las imágenes de Inicio) y estado inicial
SECCIONES = [
    "Inicio",
    "Civilización propia y rival",
    "Etapa de la partida y efecto bola de nieve",
    "Simulador de victoria",
    "Más…",
]
if "vista_activa" not in st.session_state or st.session_state["vista_activa"] not in SECCIONES:
    st.session_state["vista_activa"] = "Inicio"

# Si se navegó haciendo clic en una imagen de la portada (?vista=...), sincroniza el estado y limpia la URL
vista_url = st.query_params.get("vista")
if vista_url in SECCIONES:
    st.session_state["vista_activa"] = vista_url
    st.query_params.clear()

# Mapeo de etiquetas amigables para el contexto en la serie
MAPA_CONTEXTO_SERIE = {
    "Game 1 (Inicio de serie)": "Primer partido",
    "Viene de GANAR": "Ganó anterior",
    "Viene de PERDER": "Perdió anterior",
}
OPCIONES_CONTEXTO = ["Primer partido", "Ganó anterior", "Perdió anterior"]

# Inyección de CSS: fondo negro obsidiana, barra anclada, tarjetas cuadradas, footer y ajustes móviles
st.markdown(
    """
    <style>
    /* Fondo principal negro obsidiana con textura de puntos sutiles */
    .stApp {
        background-color: #0B0E14;
        background-image: radial-gradient(#1E293B 1.2px, transparent 1.2px);
        background-size: 22px 22px;
        color: #F1F5F9;
    }

    /* Tipografía blanca / gris clara de alto contraste en toda la interfaz */
    label, .stMarkdown p, .stSelectbox label, .stSlider label, h1, h2, h3, h4 {
        color: #F1F5F9 !important;
    }

    /* Oculta por completo la barra de herramientas flotante de Plotly en PC y móvil */
    .modebar, .modebar-container {
        display: none !important;
    }

    /* Barra lateral oscura con borde divisor sobrio (PC) */
    section[data-testid="stSidebar"] {
        background-color: #0F141F;
        border-right: 1px solid #1E293B;
    }
    section[data-testid="stSidebar"] * {
        color: #E2E8F0 !important;
    }

    /* Botones de navegación superior (st.pills) en azul/celeste sobrio */
    button[kind="pillsActive"] {
        background-color: #0284C7 !important;
        border-color: #38BDF8 !important;
        color: #FFFFFF !important;
        font-size: 0.95rem !important;
        font-weight: 700 !important;
        padding: 6px 13px !important;
    }
    button[kind="pills"] {
        background-color: #161E2E !important;
        border-color: #334155 !important;
        color: #CBD5E1 !important;
        font-size: 0.95rem !important;
        font-weight: 600 !important;
        padding: 6px 13px !important;
    }

    /* Botones mucho más pequeños para los filtros (Sidebar en PC y Expander en Móvil) */
    section[data-testid="stSidebar"] button[kind="pillsActive"],
    section[data-testid="stSidebar"] button[kind="pills"],
    div[data-testid="stExpanderDetails"] button[kind="pillsActive"],
    div[data-testid="stExpanderDetails"] button[kind="pills"] {
        font-size: 0.68rem !important;
        font-weight: 600 !important;
        padding: 1px 6px !important;
        min-height: 20px !important;
        height: 20px !important;
        line-height: 1.1 !important;
        border-radius: 6px !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stPills"] > div,
    div[data-testid="stExpanderDetails"] div[data-testid="stPills"] > div {
        gap: 4px !important;
    }

    /* Barra superior de navegación anclada (sticky) al hacer scroll */
    div[data-testid="stVerticalBlock"] > div:has(div[data-testid="stPills"]) {
        position: sticky;
        top: 2.9rem;
        z-index: 999;
        background-color: rgba(11, 14, 20, 0.96);
        backdrop-filter: blur(6px);
        padding: 8px 4px 6px 4px;
        border-bottom: 1px solid #26334D;
    }

    /* Estilo del desplegable superior de filtros usado en smartphone */
    div[data-testid="stExpander"] {
        background-color: #131B2B;
        border: 1px solid #26334D;
        border-radius: 10px;
        margin-bottom: 8px;
    }

    /* Tarjeta ejecutiva de encabezado en Inicio con foto a la derecha */
    .summary-card {
        background: linear-gradient(135deg, #131B2B 0%, #0F141F 100%);
        border: 1px solid #26334D;
        border-left: 4px solid #38BDF8;
        border-radius: 10px;
        padding: 16px 22px;
        margin-top: 8px;
        margin-bottom: 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 20px;
    }
    .summary-left {
        flex: 1;
    }
    .summary-title {
        font-size: 1.38rem;
        font-weight: 800;
        color: #FFFFFF;
        margin-bottom: 8px;
    }
    .summary-text {
        font-size: 0.96rem;
        color: #CBD5E1;
        line-height: 1.55;
        margin-bottom: 0;
    }
    .summary-right {
        flex-shrink: 0;
        text-align: center;
        background-color: rgba(11, 14, 20, 0.55);
        border: 1px solid #26334D;
        border-radius: 10px;
        padding: 8px 12px;
    }
    .summary-right img {
        width: 88px;
        height: 88px;
        object-fit: cover;
        border-radius: 8px;
        border: 1.5px solid #38BDF8;
        display: block;
        margin: 0 auto 6px auto;
    }
    .summary-caption {
        font-size: 0.74rem;
        color: #E2E8F0;
        line-height: 1.3;
        font-weight: 600;
    }
    .summary-subcaption {
        font-size: 0.71rem;
        color: #94A3B8;
        line-height: 1.3;
    }

    /* Tarjetas de presentación en la portada con imágenes cuadradas clicables */
    .home-card {
        background-color: #131B2B;
        border: 1px solid #26334D;
        border-radius: 12px;
        padding: 14px;
        margin-bottom: 12px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        transition: border-color 0.2s ease, transform 0.2s ease;
    }
    .home-card:hover {
        border-color: #38BDF8;
    }
    .card-img-link {
        display: block;
        text-decoration: none;
        cursor: pointer;
    }
    .square-img-box {
        width: 100%;
        aspect-ratio: 1 / 1;
        background-color: #0B0E14;
        border: 1px solid #1E293B;
        border-radius: 8px;
        overflow: hidden;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 12px;
        transition: border-color 0.2s ease;
    }
    .card-img-link:hover .square-img-box {
        border-color: #38BDF8;
    }
    .square-img-box img {
        width: 100%;
        height: 100%;
        object-fit: contain;
        transition: transform 0.2s ease;
    }
    .card-img-link:hover .square-img-box img {
        transform: scale(1.02);
    }
    .home-card-title {
        font-size: 1.08rem;
        font-weight: 700;
        color: #38BDF8;
        margin-bottom: 6px;
    }
    .home-card-desc {
        font-size: 0.88rem;
        color: #CBD5E1;
        line-height: 1.45;
        min-height: 58px;
    }

    /* Estilos de la 5ta pestaña: Más… */
    .about-main-card {
        background: linear-gradient(135deg, #131B2B 0%, #0F141F 100%);
        border: 1px solid #26334D;
        border-left: 4px solid #38BDF8;
        border-radius: 12px;
        padding: 22px 26px;
        margin-top: 10px;
        margin-bottom: 18px;
    }
    .about-welcome {
        font-size: 1.35rem;
        font-weight: 800;
        color: #FFFFFF;
        margin-bottom: 10px;
    }
    .about-body {
        font-size: 1.02rem;
        color: #E2E8F0;
        line-height: 1.6;
        margin-bottom: 18px;
    }
    .about-cta {
        font-size: 1.05rem;
        font-weight: 700;
        color: #FFFFFF;
        margin-bottom: 12px;
    }
    .contact-links-row {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        margin-top: 8px;
    }
    .contact-pill-btn {
        display: inline-block;
        background-color: #162238;
        border: 1.5px solid #38BDF8;
        color: #F8FAFC !important;
        text-decoration: none !important;
        font-size: 1.05rem;
        font-weight: 700;
        padding: 10px 18px;
        border-radius: 10px;
        transition: background-color 0.2s ease, transform 0.15s ease;
    }
    .contact-pill-btn:hover {
        background-color: #0284C7;
        color: #FFFFFF !important;
    }
    .about-details-card {
        background-color: rgba(19, 27, 43, 0.72);
        border: 1px solid #1E293B;
        border-radius: 10px;
        padding: 14px 18px;
        font-size: 0.83rem;
        color: #94A3B8;
        line-height: 1.5;
    }
    .about-details-card b {
        color: #CBD5E1;
    }

    /* Tarjetas de KPIs compactas en PC */
    div[data-testid="stMetric"] {
        background-color: #131B2B;
        border: 1px solid #26334D;
        padding: 10px 14px;
        border-radius: 8px;
    }
    div[data-testid="stMetricLabel"] p {
        color: #94A3B8 !important;
        font-size: 0.85rem !important;
    }
    div[data-testid="stMetricValue"] div {
        color: #F8FAFC !important;
        font-size: 1.65rem !important;
    }

    /* Grilla ultracompacta 2x2 de KPIs para celular */
    .mobile-kpi-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 6px;
        margin-bottom: 10px;
    }
    .mobile-kpi-item {
        background-color: #131B2B;
        border: 1px solid #26334D;
        border-radius: 7px;
        padding: 5px 9px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .mobile-kpi-label {
        font-size: 0.72rem;
        color: #94A3B8;
        line-height: 1.15;
    }
    .mobile-kpi-val {
        font-size: 0.95rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-left: 6px;
        white-space: nowrap;
    }

    /* Pie de página alineado abajo a la derecha */
    .footer-box {
        margin-top: 24px;
        padding-top: 12px;
        border-top: 1px solid #1E293B;
        text-align: right;
        font-size: 0.85rem;
        color: #94A3B8;
    }
    .footer-box a {
        color: #38BDF8;
        text-decoration: none;
        font-weight: 600;
    }
    .footer-box a:hover {
        text-decoration: underline;
    }

    /* Ajustes responsivos específicos para pantallas de celular */
    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-top: 3.6rem !important;
            padding-bottom: 11rem !important;
        }
        div[data-testid="stVerticalBlock"] > div:has(div[data-testid="stPills"]) {
            top: 3.1rem !important;
            padding: 6px 2px 5px 2px !important;
        }
        h2, h3 {
            font-size: 1.08rem !important;
            line-height: 1.25 !important;
            margin-top: 0.25rem !important;
            margin-bottom: 0.3rem !important;
        }
        button[kind="pillsActive"], button[kind="pills"] {
            font-size: 0.76rem !important;
            padding: 4px 8px !important;
        }
        .summary-card {
            padding: 12px 14px;
            gap: 12px;
        }
        .summary-title {
            font-size: 1.12rem;
        }
        .summary-text {
            font-size: 0.86rem;
        }
        .summary-right {
            padding: 6px 8px;
        }
        .summary-right img {
            width: 70px;
            height: 70px;
        }
        .summary-caption {
            font-size: 0.66rem;
        }
        .summary-subcaption {
            font-size: 0.64rem;
        }
        /* Compacta el panel desplegable de filtros en celular */
        div[data-testid="stExpander"] summary {
            padding-top: 6px !important;
            padding-bottom: 6px !important;
            font-size: 0.86rem !important;
        }
        div[data-testid="stExpanderDetails"] {
            padding: 6px 10px 8px 10px !important;
        }
        div[data-testid="stExpanderDetails"] label p {
            font-size: 0.74rem !important;
            margin-bottom: 2px !important;
        }
        div[data-testid="stExpanderDetails"] [data-testid="stVerticalBlock"] {
            gap: 0.3rem !important;
        }
        /* Compacta controles (selectboxes y sliders) en celular */
        div[data-testid="stSelectbox"] label p,
        div[data-testid="stSlider"] label p {
            font-size: 0.76rem !important;
            margin-bottom: 1px !important;
        }
        div[data-baseweb="select"] > div {
            min-height: 32px !important;
            font-size: 0.82rem !important;
        }
        /* Limita el alto del menú desplegable para que abra hacia abajo sin tapar los gráficos superiores */
        div[data-baseweb="popover"] ul {
            max-height: 155px !important;
        }
        /* Mantiene en paralelo las columnas internas del simulador en celular */
        div[data-testid="stHorizontalBlock"] {
            flex-wrap: nowrap !important;
            gap: 0.45rem !important;
        }
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            min-width: 0 !important;
            flex: 1 1 0% !important;
        }
        /* Permite deslizar la página verticalmente sobre los gráficos Plotly sin que se trabe el scroll */
        div[data-testid="stPlotlyChart"],
        .js-plotly-plot,
        .plot-container,
        .svg-container,
        .nsewdrag {
            touch-action: pan-y !important;
        }
        .home-card-desc {
            min-height: auto;
        }
        .contact-pill-btn {
            font-size: 0.92rem;
            padding: 8px 14px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# Convierte una imagen local (de 'caras/' o 'screenshots/') a base64 para incrustarla en HTML
@st.cache_data
def cargar_imagen_base64(carpeta, nombre_base):
    for ext in [".png", ".jpg", ".jpeg"]:
        ruta = Path(carpeta) / f"{nombre_base}{ext}"
        if ruta.exists():
            datos = ruta.read_bytes()
            mime = "image/png" if ext == ".png" else "image/jpeg"
            b64 = base64.b64encode(datos).decode("utf-8")
            return f"data:{mime};base64,{b64}"
    return None


# Carga el dataset procesado con caché y normaliza etiquetas de fecha, fase y contexto de serie
@st.cache_data
def cargar_datos():
    df = pd.read_csv("data/processed/sebas_tournament_clean.csv")
    df["fecha_dt"] = pd.to_datetime(df["started_at"])
    bins = [0, 25, 40, 60, 999]
    labels = ["1. Early (<25m)", "2. Mid / Castillos (25-40m)", "3. Late / Imperial (40-60m)", "4. Post-Imp (>60m)"]
    df["fase_partida"] = pd.cut(df["min_juego"], bins=bins, labels=labels)
    df["contexto_serie"] = df["contexto_serie"].replace(MAPA_CONTEXTO_SERIE)
    return df


# Entrena el modelo Random Forest en caché para alimentar el simulador en vivo
@st.cache_resource
def entrenar_simulador(df):
    top_sebas = df["civ_sebas"].value_counts()[lambda x: x >= 10].index
    top_rival = df["civ_rival"].value_counts()[lambda x: x >= 10].index
    df_ml = df.copy()
    df_ml["civ_sebas_clean"] = df_ml["civ_sebas"].where(df_ml["civ_sebas"].isin(top_sebas), "Otras")
    df_ml["civ_rival_clean"] = df_ml["civ_rival"].where(df_ml["civ_rival"].isin(top_rival), "Otras")

    features = ["arquetipo_mapa", "min_juego", "contexto_serie", "civ_sebas_clean", "civ_rival_clean"]
    X = pd.get_dummies(df_ml[features], drop_first=False)
    y = df_ml["gano_sebas"].astype(int)

    modelo = RandomForestClassifier(n_estimators=200, max_depth=6, random_state=42)
    modelo.fit(X, y)
    return modelo, X.columns, sorted(top_sebas), sorted(top_rival)


df = cargar_datos()
modelo_rf, columnas_modelo, lista_civs_sebas, lista_civs_rival = entrenar_simulador(df)

# Inicializa los filtros persistentes para que empiecen TODOS seleccionados y no se pierdan al cambiar de pestaña
arquetipos_disponibles = list(sorted(df["arquetipo_mapa"].unique()))
torneos_disponibles = list(sorted(df["torneo"].unique()))

if "saved_filtro_arq" not in st.session_state:
    st.session_state["saved_filtro_arq"] = list(arquetipos_disponibles)
if "saved_filtro_torneo" not in st.session_state:
    st.session_state["saved_filtro_torneo"] = list(torneos_disponibles)
if "saved_filtro_min_civ" not in st.session_state:
    st.session_state["saved_filtro_min_civ"] = 5

if "filtro_arq" not in st.session_state:
    st.session_state["filtro_arq"] = list(st.session_state["saved_filtro_arq"])
if "filtro_torneo" not in st.session_state:
    st.session_state["filtro_torneo"] = list(st.session_state["saved_filtro_torneo"])
if "filtro_min_civ" not in st.session_state:
    st.session_state["filtro_min_civ"] = st.session_state["saved_filtro_min_civ"]


def guardar_estado_filtros():
    if "filtro_arq" in st.session_state:
        st.session_state["saved_filtro_arq"] = list(st.session_state["filtro_arq"])
    if "filtro_torneo" in st.session_state:
        st.session_state["saved_filtro_torneo"] = list(st.session_state["filtro_torneo"])
    if "filtro_min_civ" in st.session_state:
        st.session_state["saved_filtro_min_civ"] = st.session_state["filtro_min_civ"]


# Barra de navegación superior vinculada directamente al estado
st.pills(
    "Navegación principal",
    options=SECCIONES,
    key="vista_activa",
    selection_mode="single",
    label_visibility="collapsed",
)

# Si el usuario vuelve a hacer clic sobre la pestaña ya activa y se desmarca, la mantiene activa
if not st.session_state["vista_activa"]:
    st.session_state["vista_activa"] = "Inicio"
vista_actual = st.session_state["vista_activa"]


# Renderiza los controles de filtro dentro del contenedor indicado (sidebar en PC o expander en móvil)
def dibujar_controles_filtro(contenedor, compacto=False):
    if not compacto:
        contenedor.caption("Activá o desactivá categorías con un clic:")
    contenedor.pills(
        "Arquetipo de Mapa:",
        options=arquetipos_disponibles,
        default=st.session_state["saved_filtro_arq"],
        key="filtro_arq",
        selection_mode="multi",
        on_change=guardar_estado_filtros,
    )
    contenedor.pills(
        "Torneo / Circuito:",
        options=torneos_disponibles,
        default=st.session_state["saved_filtro_torneo"],
        key="filtro_torneo",
        selection_mode="multi",
        on_change=guardar_estado_filtros,
    )
    if not compacto:
        contenedor.divider()
    contenedor.slider(
        "Mín. partidas por civ:" if compacto else "Mínimo de partidas por civilización:",
        min_value=1,
        max_value=15,
        key="filtro_min_civ",
        on_change=guardar_estado_filtros,
    )


# Gestión de filtros según dispositivo y pestaña activa (solo en las dos pestañas exploratorias)
vistas_con_filtros = ["Civilización propia y rival", "Etapa de la partida y efecto bola de nieve"]

if es_celular:
    # Oculta completamente la barra lateral y su botón desplegable en celulares
    st.markdown(
        """
        <style>
        section[data-testid="stSidebar"], div[data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    if vista_actual in vistas_con_filtros:
        with st.expander("Filtros", expanded=True):
            dibujar_controles_filtro(st, compacto=True)
else:
    # En PC muestra la barra lateral únicamente en las pestañas exploratorias
    if vista_actual in vistas_con_filtros:
        st.sidebar.markdown("### Filtros")
        dibujar_controles_filtro(st.sidebar, compacto=False)
    else:
        st.markdown(
            """
            <style>
            section[data-testid="stSidebar"], div[data-testid="stSidebarCollapsedControl"] {
                display: none !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

# Aplica los filtros activos al DataFrame usando los valores sincronizados
arquetipos_sel = st.session_state["saved_filtro_arq"]
torneos_sel = st.session_state["saved_filtro_torneo"]
min_partidas_civ = st.session_state["saved_filtro_min_civ"]
df_filtrado = df[(df["arquetipo_mapa"].isin(arquetipos_sel)) & (df["torneo"].isin(torneos_sel))]


# Renderiza los 4 KPIs (grilla ultracompacta 2x2 en celular, tarjetas estándar en PC)
def render_kpis():
    total_p = len(df_filtrado)
    wr_actual = (df_filtrado["gano_sebas"].mean() * 100) if total_p > 0 else 0.0
    duracion_med = df_filtrado["min_juego"].median() if total_p > 0 else 0.0
    rivales_unicos = df_filtrado["rival"].nunique()

    if es_celular:
        st.markdown(
            f"""
            <div class="mobile-kpi-grid">
                <div class="mobile-kpi-item">
                    <span class="mobile-kpi-label">Partidas</span>
                    <span class="mobile-kpi-val">{total_p}</span>
                </div>
                <div class="mobile-kpi-item">
                    <span class="mobile-kpi-label">Win Rate</span>
                    <span class="mobile-kpi-val">{wr_actual:.1f}%</span>
                </div>
                <div class="mobile-kpi-item">
                    <span class="mobile-kpi-label">Duración Med.</span>
                    <span class="mobile-kpi-val">{duracion_med:.1f}m</span>
                </div>
                <div class="mobile-kpi-item">
                    <span class="mobile-kpi-label">Rivales Pro</span>
                    <span class="mobile-kpi-val">{rivales_unicos}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Partidas Seleccionadas", f"{total_p}")
        c2.metric("Win Rate en Selección", f"{wr_actual:.1f}%")
        c3.metric("Duración Mediana (In-Game)", f"{duracion_med:.1f} min")
        c4.metric("Rivales Pro Enfrentados", f"{rivales_unicos}")
    return wr_actual


# Paleta de colores diferenciados para las 4 curvas de arquetipos
PALETA_ARQUETIPOS = {
    "Abierto": "#FF6B6B",   # Rojo coral
    "Agua": "#38BDF8",      # Celeste vibrante
    "Cerrado": "#FFD166",   # Amarillo dorado
    "Caótico": "#A78BFA",   # Violeta claro
}

# Configuración global de Plotly: oculta barra de íconos en PC y móvil y evita bloqueo de scroll táctil
plotly_config = {
    "displayModeBar": False,
    "scrollZoom": False,
    "doubleClick": False if es_celular else "reset",
}

# ==============================================================================
# VISTA 0: PORTADA DE INICIO ESTÁTICA Y ACCESO VISUAL A CADA SECCIÓN
# ==============================================================================
if vista_actual == "Inicio":
    with st.container(key="vista_inicio"):
        foto_perfil_uri = cargar_imagen_base64("caras", "sebas_perfil0.png")
        foto_perfil_html = (
            f"""
            <div class="summary-right">
                <img src="{foto_perfil_uri}" alt="Sebas">
                <div class="summary-caption">Sebas (Sebastian- ID: 2783660)</div>
                <div class="summary-subcaption">País: Uruguay</div>
            </div>
            """
            if foto_perfil_uri
            else """
            <div class="summary-right">
                <div class="summary-caption">Sebas (Sebastian- ID: 2783660)</div>
                <div class="summary-subcaption">País: Uruguay</div>
            </div>
            """
        )

        st.markdown(
            f"""
            <div class="summary-card">
                <div class="summary-left">
                    <div class="summary-title">Age of Empires II - Competitive Analytics</div>
                    <p class="summary-text">
                        ¿Cuánto afecta la civilización elegida? ¿Y la del rival? Después de ganar un partido, 
                        ¿hay más chances de ganar el siguiente? ¿Se puede ser mejor en un mapa al principio y en otro 
                        en el mid-game? ¡Explorá y descubrilo!
                    </p>
                </div>
                {foto_perfil_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

        tarjetas_inicio = [
            {
                "img": "pest1",
                "titulo": "Civilización propia y rival",
                "desc": "¿Cómo afecta la civilización elegida? ¿Cuáles conviene elegir? ¿Cuáles traen más derrotas que victorias?",
                "destino": "Civilización propia y rival",
            },
            {
                "img": "pest2",
                "titulo": "Etapa de la partida y efecto bola de nieve",
                "desc": "Cómo afecta la probabilidad de ganar cada etapa del juego y mapa",
                "destino": "Etapa de la partida y efecto bola de nieve",
            },
            {
                "img": "pest3",
                "titulo": "Simulador de victoria",
                "desc": "Armá tu combo: elegí civilizaciones, arquetipo de mapa, minuto de juego y contexto de serie para calcular la probabilidad de victoria.",
                "destino": "Simulador de victoria",
            },
        ]

        # En celular se apilan una debajo de la otra; en PC se muestran en 3 columnas
        contenedores_cards = [st.container() for _ in tarjetas_inicio] if es_celular else st.columns(3)

        for cont, card in zip(contenedores_cards, tarjetas_inicio):
            with cont:
                img_uri = cargar_imagen_base64("screenshots", card["img"])
                destino_url = f"?vista={quote(card['destino'])}"
                img_tag = (
                    f'<img src="{img_uri}" alt="{card["titulo"]}">'
                    if img_uri
                    else f'<span style="color:#64748B;">Vista previa ({card["img"]}.png)</span>'
                )
                st.markdown(
                    f"""
                    <div class="home-card">
                        <a href="{destino_url}" target="_self" class="card-img-link" title="Ir a {card['titulo']}">
                            <div class="square-img-box">{img_tag}</div>
                            <div class="home-card-title">{card["titulo"]}</div>
                        </a>
                        <div class="home-card-desc">{card["desc"]}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

# ==============================================================================
# VISTA 1: CIVILIZACIÓN PROPIA Y RIVAL
# ==============================================================================
elif vista_actual == "Civilización propia y rival":
    with st.container(key="vista_draft"):
        wr_actual = render_kpis()

        if df_filtrado.empty:
            st.info("No hay partidas seleccionadas. Activá al menos un Arquetipo de Mapa y un Torneo en los filtros.")
        else:
            st.subheader("Rendimiento de Civilizaciones según Contexto Seleccionado")

            civ_stats = (
                df_filtrado.groupby("civ_sebas")
                .agg(partidas=("match_id", "count"), victorias=("gano_sebas", "sum"), winrate=("gano_sebas", lambda x: x.mean() * 100))
                .reset_index()
            )
            civ_stats = civ_stats[civ_stats["partidas"] >= min_partidas_civ].sort_values(["partidas", "winrate"]).reset_index(drop=True)

            if not civ_stats.empty:
                # Calcula desplazamiento horizontal (jitter) cuando varias civis coinciden en coordenadas
                civ_stats["x_jitter"] = civ_stats["partidas"].astype(float)
                dup_idx = civ_stats.groupby(["partidas", "winrate"]).cumcount()
                dup_tot = civ_stats.groupby(["partidas", "winrate"])["civ_sebas"].transform("count")
                civ_stats["x_jitter"] += (dup_idx - (dup_tot - 1) / 2.0) * 0.42

                fig_scatter = go.Figure()

                # Agrega las burbujas en escala Rojo -> Amarillo -> Verde (oculta colorbar en celular)
                fig_scatter.add_trace(
                    go.Scatter(
                        x=civ_stats["x_jitter"],
                        y=civ_stats["winrate"],
                        mode="markers",
                        marker=dict(
                            size=np.clip(civ_stats["partidas"] * (1.1 if es_celular else 1.4), 11, 38),
                            color=civ_stats["winrate"],
                            colorscale="RdYlGn",
                            cmin=35,
                            cmax=95,
                            showscale=not es_celular,
                            colorbar=dict(title="Win Rate (%)", tickfont=dict(color="#F1F5F9")),
                            line=dict(color="#FFFFFF", width=1.2),
                        ),
                        customdata=np.stack((civ_stats["civ_sebas"], civ_stats["partidas"], civ_stats["victorias"]), axis=-1),
                        hovertemplate="<b>%{customdata[0]}</b><br>Partidas: %{customdata[1]}<br>Victorias: %{customdata[2]}<br>Win Rate: %{y:.1f}%<extra></extra>",
                        showlegend=False,
                    )
                )

                # En PC muestra todas las etiquetas; en celular prioriza extremos y alto volumen para evitar superposiciones
                for idx, row in civ_stats.iterrows():
                    mostrar_etiqueta = (
                        not es_celular
                        or row["winrate"] >= 85
                        or row["winrate"] <= 50
                        or row["partidas"] >= 15
                    )
                    if mostrar_etiqueta:
                        es_par = (dup_idx.iloc[idx] % 2 == 0)
                        ay_offset = -22 if (es_par and row["winrate"] < 92) else 22
                        ax_offset = -10 if (dup_tot.iloc[idx] > 1 and es_par) else (10 if dup_tot.iloc[idx] > 1 else 0)

                        fig_scatter.add_annotation(
                            x=row["x_jitter"],
                            y=row["winrate"],
                            text=f"{row['civ_sebas']} ({int(row['partidas'])})",
                            showarrow=True,
                            arrowhead=0,
                            arrowcolor="#94A3B8",
                            arrowwidth=1,
                            ax=ax_offset,
                            ay=ay_offset,
                            font=dict(color="#F8FAFC", size=9.5 if es_celular else 11),
                            bgcolor="rgba(11, 14, 20, 0.72)",
                        )

                # Línea horizontal de referencia sin texto montado sobre los datos
                fig_scatter.add_hline(y=wr_actual, line_dash="dash", line_color="#94A3B8", line_width=1.3)

                # Etiqueta de la media ubicada en la esquina superior derecha fuera de la nube de puntos
                fig_scatter.add_annotation(
                    xref="paper",
                    yref="paper",
                    x=0.99,
                    y=0.98,
                    text=f"<b>--- Media Selección: {wr_actual:.1f}%</b>",
                    showarrow=False,
                    font=dict(color="#E2E8F0", size=10 if es_celular else 11.5),
                    bgcolor="rgba(19, 27, 43, 0.92)",
                    bordercolor="#475569",
                    borderwidth=1,
                    borderpad=4,
                )

                fig_scatter.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(19, 27, 43, 0.9)",
                    plot_bgcolor="rgba(11, 14, 20, 0.95)",
                    font=dict(color="#F1F5F9"),
                    dragmode=False if es_celular else "zoom",
                    xaxis=dict(
                        title="Partidas Jugadas",
                        gridcolor="#1E293B",
                        tickfont=dict(color="#CBD5E1"),
                        fixedrange=es_celular,
                    ),
                    yaxis=dict(
                        title="Win Rate (%)",
                        range=[20, 114],
                        gridcolor="#1E293B",
                        tickfont=dict(color="#CBD5E1"),
                        fixedrange=es_celular,
                    ),
                    height=380 if es_celular else 540,
                    margin=dict(t=20, b=32, l=40 if es_celular else 50, r=10 if es_celular else 30),
                )
                st.plotly_chart(fig_scatter, use_container_width=True, key="chart_draft_scatter", config=plotly_config)
            else:
                st.warning("No hay civilizaciones que cumplan el mínimo de partidas con los filtros actuales.")

            # Gráfico de barras horizontales contra civilizaciones rivales (barras delgadas en PC y móvil)
            st.subheader("Win Rate contra Civilizaciones Rivales")
            rival_stats = (
                df_filtrado.groupby("civ_rival")
                .agg(partidas=("match_id", "count"), winrate=("gano_sebas", lambda x: x.mean() * 100))
                .reset_index()
            )
            rival_stats = rival_stats[rival_stats["partidas"] >= min_partidas_civ].sort_values("winrate", ascending=True)

            if not rival_stats.empty:
                fig_rival = px.bar(
                    rival_stats,
                    x="winrate",
                    y="civ_rival",
                    orientation="h",
                    color="winrate",
                    text=rival_stats.apply(lambda r: f"<b>{r['winrate']:.1f}% (n={int(r['partidas'])})</b>", axis=1),
                    color_continuous_scale="RdYlGn",
                    range_color=[35, 95],
                    labels={"winrate": "Win Rate de Sebastian (%)", "civ_rival": "Civilización Rival"},
                )
                fig_rival.update_traces(
                    textposition="outside",
                    textfont=dict(color="#F8FAFC", size=9.5 if es_celular else 11),
                    width=0.62,
                    cliponaxis=False,
                )
                fig_rival.update_coloraxes(showscale=not es_celular)
                fig_rival.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(19, 27, 43, 0.9)",
                    plot_bgcolor="rgba(11, 14, 20, 0.95)",
                    font=dict(color="#F1F5F9"),
                    dragmode=False if es_celular else "zoom",
                    bargap=0.35,
                    xaxis=dict(
                        range=[0, 134 if es_celular else 115],
                        gridcolor="#1E293B",
                        tickfont=dict(color="#CBD5E1"),
                        fixedrange=es_celular,
                    ),
                    yaxis=dict(
                        title="" if es_celular else "Civilización Rival",
                        tickfont=dict(color="#F1F5F9", size=10 if es_celular else 11.5),
                        fixedrange=es_celular,
                    ),
                    height=max(240, len(rival_stats) * 18) if es_celular else max(280, len(rival_stats) * 20),
                    margin=dict(t=12, b=30, l=8 if es_celular else 50, r=20 if es_celular else 80),
                    showlegend=False,
                )
                st.plotly_chart(fig_rival, use_container_width=True, key="chart_rival_bar", config=plotly_config)

# ==============================================================================
# VISTA 2: ETAPA DE LA PARTIDA Y EFECTO BOLA DE NIEVE
# ==============================================================================
elif vista_actual == "Etapa de la partida y efecto bola de nieve":
    with st.container(key="vista_fases"):
        render_kpis()

        if df_filtrado.empty:
            st.info("No hay partidas seleccionadas. Activá al menos un Arquetipo de Mapa y un Torneo en los filtros.")
        else:
            c_izq, c_der = st.columns(2)

            with c_izq:
                st.subheader("Win Rate por Fase de Partida")
                fase_stats = (
                    df_filtrado.groupby(["arquetipo_mapa", "fase_partida"], observed=False)
                    .agg(partidas=("match_id", "count"), winrate=("gano_sebas", lambda x: x.mean() * 100))
                    .reset_index()
                ).dropna(subset=["winrate"])

                if not fase_stats.empty:
                    fig_line = px.line(
                        fase_stats,
                        x="fase_partida",
                        y="winrate",
                        color="arquetipo_mapa",
                        color_discrete_map=PALETA_ARQUETIPOS,
                        markers=True,
                        hover_data={"partidas": True, "winrate": ":.1f"},
                        labels={"fase_partida": "", "winrate": "Win Rate (%)", "arquetipo_mapa": "Arquetipo"},
                    )
                    fig_line.update_traces(line=dict(width=3), marker=dict(size=8))
                    layout_line = dict(
                        template="plotly_dark",
                        paper_bgcolor="rgba(19, 27, 43, 0.9)",
                        plot_bgcolor="rgba(11, 14, 20, 0.95)",
                        font=dict(color="#F1F5F9"),
                        dragmode=False if es_celular else "zoom",
                        yaxis=dict(range=[-4, 108], gridcolor="#1E293B", tickfont=dict(color="#CBD5E1"), fixedrange=es_celular),
                        xaxis=dict(title="", tickfont=dict(color="#CBD5E1"), fixedrange=es_celular),
                        height=350 if es_celular else 430,
                    )
                    if es_celular:
                        layout_line["legend"] = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title="")
                        layout_line["margin"] = dict(t=42, b=32, l=36, r=10)
                    fig_line.update_layout(**layout_line)
                    st.plotly_chart(fig_line, use_container_width=True, key="chart_fases_line", config=plotly_config)

            with c_der:
                st.subheader("Impacto partida anterior")
                serie_stats = (
                    df_filtrado.groupby("contexto_serie")
                    .agg(partidas=("match_id", "count"), winrate=("gano_sebas", lambda x: x.mean() * 100))
                    .reset_index()
                )
                if not serie_stats.empty:
                    fig_serie = px.bar(
                        serie_stats,
                        x="contexto_serie",
                        y="winrate",
                        color="contexto_serie",
                        color_discrete_map={
                            "Primer partido": "#38BDF8",
                            "Ganó anterior": "#00D26A",
                            "Perdió anterior": "#FF6B6B",
                        },
                        text=serie_stats.apply(lambda r: f"<b>{r['winrate']:.1f}% (n={int(r['partidas'])})</b>", axis=1),
                        labels={"contexto_serie": "", "winrate": "Win Rate (%)"},
                    )
                    fig_serie.update_traces(
                        textposition="outside",
                        textfont=dict(color="#F8FAFC", size=10.5 if es_celular else 12),
                        cliponaxis=False,
                    )
                    fig_serie.update_layout(
                        template="plotly_dark",
                        paper_bgcolor="rgba(19, 27, 43, 0.9)",
                        plot_bgcolor="rgba(11, 14, 20, 0.95)",
                        font=dict(color="#F1F5F9"),
                        dragmode=False if es_celular else "zoom",
                        yaxis=dict(range=[0, 108], gridcolor="#1E293B", tickfont=dict(color="#CBD5E1"), fixedrange=es_celular),
                        xaxis=dict(title="", tickfont=dict(color="#CBD5E1"), fixedrange=es_celular),
                        height=350 if es_celular else 430,
                        margin=dict(t=22, b=32, l=36 if es_celular else 50, r=10 if es_celular else 20),
                        showlegend=False,
                    )
                    st.plotly_chart(fig_serie, use_container_width=True, key="chart_series_bar", config=plotly_config)

# ==============================================================================
# VISTA 3: SIMULADOR DE VICTORIA
# ==============================================================================
elif vista_actual == "Simulador de victoria":
    with st.container(key="vista_simulador"):
        st.subheader("Simulador de Probabilidad de Victoria")

        # Inicializa valores por defecto del simulador en session_state
        if "sim_arq" not in st.session_state:
            st.session_state["sim_arq"] = "Abierto"
        if "sim_ctx" not in st.session_state:
            st.session_state["sim_ctx"] = "Primer partido"
        if "sim_min" not in st.session_state:
            st.session_state["sim_min"] = 35
        if "sim_civ_sebas" not in st.session_state:
            st.session_state["sim_civ_sebas"] = lista_civs_sebas[0] if lista_civs_sebas else "Otras"
        if "sim_civ_rival" not in st.session_state:
            st.session_state["sim_civ_rival"] = lista_civs_rival[0] if lista_civs_rival else "Otras"

        # Calcula la probabilidad de victoria con el modelo Random Forest
        input_df = pd.DataFrame([{
            "arquetipo_mapa": st.session_state["sim_arq"],
            "min_juego": st.session_state["sim_min"],
            "contexto_serie": st.session_state["sim_ctx"],
            "civ_sebas_clean": st.session_state["sim_civ_sebas"],
            "civ_rival_clean": st.session_state["sim_civ_rival"],
        }])
        input_encoded = pd.get_dummies(input_df).reindex(columns=columnas_modelo, fill_value=0)
        prob_victoria = float(modelo_rf.predict_proba(input_encoded)[0][1] * 100)

        # Asigna color de barra, archivo PNG de cara y diagnóstico según los 3 tramos
        if prob_victoria > 60:
            color_categoria = "#00D26A"  # Verde esmeralda
            archivo_cara = "cara_feliz"
            estado_texto = "Escenario Favorable (> 60%)"
        elif prob_victoria >= 40:
            color_categoria = "#FFD166"  # Amarillo ámbar
            archivo_cara = "cara_de_nada"
            estado_texto = "Escenario Disputado (40% – 60%)"
        else:
            color_categoria = "#FF4B4B"  # Rojo coral
            archivo_cara = "cara_triste"
            estado_texto = "Escenario Crítico (< 40%)"

        # Carga la imagen PNG correspondiente desde 'caras/'
        img_data_uri = cargar_imagen_base64("caras", archivo_cara)

        def construir_grafico_barra(alto_px, ancho_barra=0.5):
            fig_g = go.Figure()
            fig_g.add_trace(
                go.Bar(
                    x=["Probabilidad"],
                    y=[100],
                    width=ancho_barra,
                    marker_color="rgba(255, 255, 255, 0.05)",
                    marker_line=dict(color="#475569", width=1.5),
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
            fig_g.add_trace(
                go.Bar(
                    x=["Probabilidad"],
                    y=[prob_victoria],
                    width=ancho_barra,
                    marker_color=color_categoria,
                    text=[f"<b>{prob_victoria:.1f}%</b>"],
                    textposition="inside",
                    insidetextanchor="middle",
                    textfont=dict(size=15 if es_celular else 17, color="#0B0E14"),
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
            fig_g.update_layout(
                barmode="overlay",
                template="plotly_dark",
                title=dict(
                    text="<b>Probabilidad de ganar</b>",
                    x=0.5,
                    xanchor="center",
                    font=dict(size=13 if es_celular else 15, color="#F8FAFC"),
                ),
                paper_bgcolor="rgba(19, 27, 43, 0.9)",
                plot_bgcolor="rgba(11, 14, 20, 0.95)",
                font=dict(color="#F1F5F9"),
                dragmode=False if es_celular else "zoom",
                height=alto_px,
                margin=dict(t=34 if es_celular else 38, b=10, l=38 if es_celular else 45, r=12 if es_celular else 20),
                xaxis=dict(showticklabels=False, fixedrange=es_celular),
                yaxis=dict(
                    range=[0, 102],
                    ticksuffix="%",
                    gridcolor="#1E293B",
                    tickfont=dict(color="#F1F5F9", size=10 if es_celular else 11.5),
                    fixedrange=es_celular,
                ),
            )
            return fig_g

        if es_celular:
            # --- DISEÑO MÓVIL: VISUALES ARRIBA LADO A LADO + CONTROLES COMPACTOS ABAJO ---
            visual_cara_html = (
                f'<img src="{img_data_uri}" style="width:82px; height:82px; object-fit:contain; filter: drop-shadow(0 4px 10px rgba(0,0,0,0.6));">'
                if img_data_uri
                else ""
            )
            v_bar, v_face = st.columns([1.15, 1])

            with v_bar:
                st.plotly_chart(
                    construir_grafico_barra(alto_px=210, ancho_barra=0.5),
                    use_container_width=True,
                    key="chart_simulador_bar_mob",
                    config=plotly_config,
                )

            with v_face:
                st.markdown(
                    f"""
                    <div style="background-color:#131B2B; border:2px solid {color_categoria}; border-radius:12px; 
                                padding:10px 8px; text-align:center; height:210px;
                                display:flex; flex-direction:column; align-items:center; justify-content:center;">
                        {visual_cara_html}
                        <div style="font-size:1.45rem; font-weight:800; color:{color_categoria}; margin-top:6px; line-height:1.1;">
                            {prob_victoria:.1f}%
                        </div>
                        <div style="font-size:0.78rem; color:#E2E8F0; margin-top:4px; font-weight:600; line-height:1.2;">
                            {estado_texto}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            c_row1_a, c_row1_b = st.columns(2)
            c_row1_a.selectbox("Arquetipo:", ["Abierto", "Agua", "Cerrado", "Caótico"], key="sim_arq")
            c_row1_b.selectbox("Contexto:", OPCIONES_CONTEXTO, key="sim_ctx")

            c_row2_a, c_row2_b = st.columns(2)
            c_row2_a.selectbox("Civilización Sebas:", lista_civs_sebas + ["Otras"], key="sim_civ_sebas")
            c_row2_b.selectbox("Civilización rival:", lista_civs_rival + ["Otras"], key="sim_civ_rival")

            st.slider("Minuto estimado de partida:", min_value=15, max_value=80, key="sim_min")

            # Evita que se abra el teclado táctil del celular al tocar los selectboxes
            components.html(
                """
                <script>
                function bloquearTecladoSelects() {
                    const inputs = window.parent.document.querySelectorAll('div[data-baseweb="select"] input');
                    inputs.forEach(inp => {
                        inp.setAttribute('inputmode', 'none');
                        inp.setAttribute('readonly', 'readonly');
                    });
                }
                bloquearTecladoSelects();
                const obs = new MutationObserver(bloquearTecladoSelects);
                obs.observe(window.parent.document.body, { childList: true, subtree: true });
                </script>
                """,
                height=0,
                width=0,
            )

        else:
            # --- DISEÑO PC: 5 VARIABLES APILADAS A LA IZQUIERDA + 2 VISUALES APILADOS A LA DERECHA ---
            col_izq_vars, col_der_vis = st.columns([1.15, 1], gap="large")

            with col_izq_vars:
                st.selectbox("Arquetipo de Mapa:", ["Abierto", "Agua", "Cerrado", "Caótico"], key="sim_arq")
                st.selectbox("Contexto en la Serie:", OPCIONES_CONTEXTO, key="sim_ctx")
                st.selectbox("Civilización de Sebastian:", lista_civs_sebas + ["Otras"], key="sim_civ_sebas")
                st.selectbox("Civilización del Rival:", lista_civs_rival + ["Otras"], key="sim_civ_rival")
                st.slider("Minuto estimado de partida (In-Game):", min_value=15, max_value=80, key="sim_min")

            with col_der_vis:
                visual_cara_html = (
                    f'<img src="{img_data_uri}" style="width:105px; height:105px; object-fit:contain; filter: drop-shadow(0 4px 10px rgba(0,0,0,0.6));">'
                    if img_data_uri
                    else ""
                )
                # Arriba a la derecha: tarjeta con cara de Sebas
                st.markdown(
                    f"""
                    <div style="background-color:#131B2B; border:2px solid {color_categoria}; border-radius:12px; 
                                padding:14px 18px; height:205px; margin-bottom:14px;
                                display:flex; align-items:center; justify-content:center; gap:20px;">
                        {visual_cara_html}
                        <div style="text-align:left;">
                            <div style="font-size:2.15rem; font-weight:800; color:{color_categoria}; line-height:1.1;">
                                {prob_victoria:.1f}%
                            </div>
                            <div style="font-size:0.98rem; color:#E2E8F0; margin-top:6px; font-weight:600;">
                                {estado_texto}
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Abajo a la derecha: gráfico de barra Probabilidad de ganar
                st.plotly_chart(
                    construir_grafico_barra(alto_px=210, ancho_barra=0.38),
                    use_container_width=True,
                    key="chart_simulador_bar_pc",
                    config=plotly_config,
                )

# ==============================================================================
# VISTA 4: MÁS… (INFORMACIÓN DEL PROYECTO, CONTACTO Y DETALLES TÉCNICOS)
# ==============================================================================
elif vista_actual == "Más…":
    with st.container(key="vista_mas"):
        st.markdown(
            """
            <div class="about-main-card">
                <div class="about-welcome">¡Bienvenido/a!</div>
                <p class="about-body">
                    Este proyecto fue diseñado para obtener datos objetivos y visualizaciones interactivas que permitan 
                    identificar patrones, fortalezas y debilidades estratégicas, y maximizar el impacto de los entrenamientos 
                    y el rendimiento en series competitivas de <b style="color:#FFFFFF;">Sebas</b>, uno de los top 10 del Mundo.
                </p>
                <div class="about-cta">
                    ¿Te gustó? ¿Tenés comentarios, ideas, pedidos?<br>
                    ¡Mandame un mail!
                </div>
                <div class="contact-links-row">
                    <a href="mailto:00felipeporta@gmail.com" class="contact-pill-btn">✉️ 00felipeporta@gmail.com</a>
                    <a href="https://github.com/00felipeporta" target="_blank" class="contact-pill-btn">GitHub</a>
                    <a href="https://www.linkedin.com/in/felipe-porta/" target="_blank" class="contact-pill-btn">LinkedIn</a>
                </div>
            </div>

            <div class="about-details-card">
                <p style="margin-bottom:8px;">
                    <b>Detalles del proyecto:</b><br>
                    Scouting táctico sobre <b>490 partidas competitivas 1v1</b> del jugador <b>Sebastian (Sebas)</b> —torneos oficiales 
                    y scrims frente a jugadores registrados en Liquipedia— disputadas entre el <b>22/10/2025</b> y el <b>18/11/2026</b>.
                </p>
                <p style="margin-bottom:8px;">
                    Se analizan variables clave como la civilización propia y del rival, el arquetipo de mapa (Abierto, Agua, Cerrado y Caótico), 
                    la duración in-game e impacto tras ganar o perder el game anterior, y un simulador predictivo basado en Machine Learning (Random Forest).
                </p>
                <p style="margin-bottom:0;">
                    <b>Arquitectura Técnica:</b><br>
                    Extracción automatizada desde la API de <i>AoE2 Companion</i> con <b>Python</b>, modelado relacional y cálculo estadístico en 
                    <b>PostgreSQL</b>, entrenamiento predictivo con <b>Scikit-Learn</b> y visualización interactiva con <b>Plotly</b> y <b>Streamlit</b>.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

# Pie de página alineado abajo a la derecha
st.markdown(
    """
    <div class="footer-box">
        Creado por <b style="color:#F1F5F9;">Felipe Porta</b> · 
        Contacto: <a href="mailto:00felipeporta@gmail.com">00felipeporta@gmail.com</a> · 
        <a href="https://github.com/00felipeporta" target="_blank">GitHub</a> · 
        <a href="https://www.linkedin.com/in/felipe-porta/" target="_blank">LinkedIn</a>
    </div>
    """,
    unsafe_allow_html=True,
)