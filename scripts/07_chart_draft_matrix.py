import os  # Permite gestionar rutas y carpetas del sistema
import matplotlib.pyplot as plt  # Permite construir y personalizar gráficos
import numpy as np  # Permite calcular desplazamientos para evitar solapamientos
import pandas as pd  # Permite manipular los datos extraídos de PostgreSQL
from sqlalchemy import create_engine  # Permite conectar Python con PostgreSQL

# Fija el directorio raíz del proyecto y asegura la carpeta de salida
os.chdir("c:/users/juan/desktop/aoe_analytics")
os.makedirs("data/figures", exist_ok=True)

# Configura la conexión a PostgreSQL
DB_URL = "postgresql+psycopg2://USUARIO:CONTRASEÑA@localhost:5432/aoe2_sebas"
engine = create_engine(DB_URL)

# Extrae las partidas competitivas desde la vista limpia
df = pd.read_sql("SELECT * FROM vw_sebas_tournament_matches;", engine)
wr_global = df["gano_sebas"].mean() * 100  # Win Rate global de referencia

# Agrupa por civilización calculando volumen, Win Rate y arquetipo predominante
stats = (
    df.groupby("civ_sebas")
    .agg(
        partidas=("match_id", "count"),
        winrate=("gano_sebas", lambda x: x.mean() * 100),
        arquetipo_dom=("arquetipo_mapa", lambda x: x.mode()[0]),
    )
    .reset_index()
)

# Filtra civilizaciones con muestra mínima de 8 partidas
stats = stats[stats["partidas"] >= 8].sort_values(["partidas", "winrate"]).reset_index(drop=True)
mediana_partidas = stats["partidas"].median()

# Aplica un leve desplazamiento horizontal (jitter) cuando dos civis tienen iguales coordenadas
stats["x_plot"] = stats["partidas"].astype(float)
duplicados = stats.groupby(["partidas", "winrate"]).cumcount()
total_dup = stats.groupby(["partidas", "winrate"])["civ_sebas"].transform("count")
stats["x_plot"] += (duplicados - (total_dup - 1) / 2.0) * 0.45

# Configura lienzo en Dark Mode
fig, ax = plt.subplots(figsize=(14, 8.5), facecolor="#0E1117")
ax.set_facecolor("#151922")

colores_arquetipo = {
    "Abierto": "#FF6B6B",   # Rojo coral
    "Agua": "#4ECDC4",      # Turquesa
    "Cerrado": "#FFD166",   # Ámbar dorado
    "Caótico": "#A78BFA",   # Violeta claro
}

# Dibuja las burbujas por arquetipo predominante
for arquetipo, grupo in stats.groupby("arquetipo_dom"):
    ax.scatter(
        grupo["x_plot"],
        grupo["winrate"],
        s=grupo["partidas"] * 22,
        color=colores_arquetipo[arquetipo],
        alpha=0.9,
        edgecolors="#FFFFFF",
        linewidth=1.2,
        label=f"Predomina en: {arquetipo}",
        zorder=3,
    )

# Líneas divisorias de cuadrantes
ax.axhline(wr_global, color="#8B949E", linestyle="--", linewidth=1.2, zorder=2)
ax.axvline(mediana_partidas, color="#8B949E", linestyle="--", linewidth=1.2, zorder=2)

# Ajustes manuales finos de posición de etiqueta (dx, dy) para zonas densas
ajustes_etiquetas = {
    "Shu": (-0.6, -3.5),
    "Sicilians": (0.8, 2.5),
    "Burgundians": (-0.9, 2.5),
    "Wei": (0.9, -3.2),
    "Bohemians": (-0.6, 2.6),
    "Wu": (0.7, -3.2),
    "Armenians": (-0.7, 2.6),
    "Japanese": (0.8, 2.6),
    "Spanish": (-0.4, 2.5),
    "Malay": (-0.8, -3.2),
    "Koreans": (0.7, 2.4),
    "Hindustanis": (0.0, -3.4),
    "Bengalis": (-0.6, 2.8),
}

# Dibuja cada etiqueta con una línea guía sutil hacia su burbuja
for _, row in stats.iterrows():
    civ = row["civ_sebas"]
    dx, dy = ajustes_etiquetas.get(civ, (0.0, 2.4 if row["winrate"] < 96 else -3.2))
    ax.annotate(
        f"{civ} ({int(row['partidas'])})",
        xy=(row["x_plot"], row["winrate"]),
        xytext=(row["x_plot"] + dx, row["winrate"] + dy),
        color="#E6EDF3",
        fontsize=8.5,
        ha="center",
        va="center",
        arrowprops=dict(arrowstyle="-", color="#6E7681", lw=0.7, shrinkA=0, shrinkB=4),
        zorder=4,
    )

# Etiquetas limpias en los 4 cuadrantes
estilo_cuadrante = dict(fontsize=9.5, fontweight="bold", alpha=0.8)
ax.text(7.2, 104.5, "SUBUTILIZADAS + ALTO WIN RATE", color="#4ECDC4", ha="left", **estilo_cuadrante)
ax.text(37.2, 104.5, "FRECUENTES + ALTO WIN RATE", color="#4ECDC4", ha="right", **estilo_cuadrante)
ax.text(37.2, 27.5, "MUY UTILIZADAS + WIN RATE PROMEDIO", color="#FFD166", ha="right", **estilo_cuadrante)
ax.text(7.2, 27.5, "BAJO RENDIMIENTO", color="#FF6B6B", ha="left", **estilo_cuadrante)

# Títulos anclados a los ejes para evitar superposición
ax.text(0.0, 1.07, "Matriz de Decisión de Draft: Rendimiento vs. Frecuencia de Uso (n ≥ 8)", transform=ax.transAxes, color="#FFFFFF", fontsize=15, fontweight="bold")
ax.text(0.0, 1.025, f"Sebastian (ID: 2783660) | 490 partidas competitivas | Línea horizontal: Win Rate global ({wr_global:.1f}%)", transform=ax.transAxes, color="#8B949E", fontsize=10)

# Configuración de ejes, grilla y leyenda
ax.set_xlim(6.5, 38)
ax.set_ylim(25, 108)
ax.grid(True, color="#262C3A", linestyle=":", linewidth=0.8, zorder=1)
ax.tick_params(colors="#8B949E", labelsize=10)
for spine in ax.spines.values():
    spine.set_color("#30363D")

ax.set_xlabel("Cantidad de Partidas Jugadas", color="#C9D1D9", fontsize=11, labelpad=10)
ax.set_ylabel("Win Rate (%)", color="#C9D1D9", fontsize=11, labelpad=10)

leg = ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.15), ncol=4, frameon=True, facecolor="#151922", edgecolor="#30363D", fontsize=9.5)
for text in leg.get_texts():
    text.set_color("#E6EDF3")

plt.savefig("data/figures/matriz_draft_sebas.png", dpi=300, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.show()