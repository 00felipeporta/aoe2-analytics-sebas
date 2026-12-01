import os  # Permite gestionar rutas y carpetas del sistema
import matplotlib.pyplot as plt  # Permite construir y personalizar gráficos
import pandas as pd  # Permite manipular los datos extraídos de PostgreSQL
from sqlalchemy import create_engine  # Permite conectar Python con PostgreSQL

# Fija el directorio raíz del proyecto y asegura la carpeta de salida
os.chdir("c:/users/juan/desktop/aoe_analytics")
os.makedirs("data/figures", exist_ok=True)

# Configura la conexión a PostgreSQL (reemplazá usuario y contraseña)
DB_URL = "postgresql+psycopg2://postgres:12554312aA@localhost:5432/aoe2_sebas"
engine = create_engine(DB_URL)

# Extrae las partidas competitivas desde la vista limpia
df = pd.read_sql("SELECT * FROM vw_sebas_tournament_matches;", engine)
wr_global = df["gano_sebas"].mean() * 100  # Win Rate global de referencia

# Clasifica la duración in-game en las 4 etapas tácticas
bins = [0, 25, 40, 60, 999]
labels = ["Early\n(<25 min)", "Mid / Castillos\n(25-40 min)", "Late / Imperial\n(40-60 min)", "Post-Imperial\n(>60 min)"]
df["fase_partida"] = pd.cut(df["min_juego"], bins=bins, labels=labels)

# Agrupa por arquetipo y fase calculando Win Rate y cantidad de partidas (n)
resumen = (
    df.groupby(["arquetipo_mapa", "fase_partida"], observed=False)
    .agg(
        partidas=("match_id", "count"),
        winrate=("gano_sebas", lambda x: x.mean() * 100),
    )
    .reset_index()
)

# Configura el lienzo en Dark Mode
fig, ax = plt.subplots(figsize=(13, 7.5), facecolor="#0E1117")
ax.set_facecolor("#151922")

# Paleta de alto contraste consistente con el Gráfico 1
estilos = {
    "Abierto": {"color": "#FF6B6B", "marker": "o", "lw": 2.8},
    "Agua": {"color": "#4ECDC4", "marker": "s", "lw": 2.8},
    "Cerrado": {"color": "#FFD166", "marker": "^", "lw": 2.5},
    "Caótico": {"color": "#A78BFA", "marker": "D", "lw": 2.5},
}

# Dibuja las curvas de rendimiento para cada arquetipo
for arquetipo, cfg in estilos.items():
    sub = resumen[resumen["arquetipo_mapa"] == arquetipo]
    ax.plot(
        sub["fase_partida"],
        sub["winrate"],
        label=arquetipo,
        color=cfg["color"],
        marker=cfg["marker"],
        markersize=9,
        linewidth=cfg["lw"],
        zorder=3,
    )
    # Agrega el porcentaje y tamaño de muestra (n) sobre cada nodo
    for _, row in sub.iterrows():
        offset_y = 2.6 if row["winrate"] < 95 else -4.2
        ax.text(
            row["fase_partida"],
            row["winrate"] + offset_y,
            f"{row['winrate']:.1f}%\n(n={int(row['partidas'])})",
            color=cfg["color"],
            fontsize=8.2,
            ha="center",
            fontweight="bold",
            zorder=4,
        )

# Línea horizontal de referencia (Win Rate global)
ax.axhline(wr_global, color="#8B949E", linestyle="--", linewidth=1.1, zorder=2)
ax.text(0.02, wr_global + 1.3, f"Win Rate Global ({wr_global:.1f}%)", color="#8B949E", fontsize=9)

# Anotaciones destacadas señalando las dos anomalías tácticas principales
ax.annotate(
    "Dominio en agua temprana (39/39)\npero caída abrupta tras min 40",
    xy=(2, 45.9),
    xytext=(1.35, 34),
    color="#4ECDC4",
    fontsize=9,
    fontweight="bold",
    bbox=dict(boxstyle="round,pad=0.4", facecolor="#0E1117", edgecolor="#4ECDC4", lw=1),
    arrowprops=dict(arrowstyle="->", color="#4ECDC4", lw=1.2),
    zorder=5,
)

ax.annotate(
    "Desgaste en Trash War\nen mapas abiertos (41.2%)",
    xy=(3, 41.2),
    xytext=(2.15, 29),
    color="#FF6B6B",
    fontsize=9,
    fontweight="bold",
    bbox=dict(boxstyle="round,pad=0.4", facecolor="#0E1117", edgecolor="#FF6B6B", lw=1),
    arrowprops=dict(arrowstyle="->", color="#FF6B6B", lw=1.2),
    zorder=5,
)

# Títulos anclados a los ejes
ax.text(0.0, 1.07, "Evolución del Win Rate según Duración de Partida y Arquetipo", transform=ax.transAxes, color="#FFFFFF", fontsize=15, fontweight="bold")
ax.text(0.0, 1.025, "Rendimiento en minutos in-game (velocidad 1.7x) | Detección de puntos de quiebre táctico", transform=ax.transAxes, color="#8B949E", fontsize=10)

# Configuración estética de ejes, grilla y leyenda
ax.set_ylim(24, 108)
ax.grid(True, color="#262C3A", linestyle=":", linewidth=0.8, zorder=1)
ax.tick_params(colors="#C9D1D9", labelsize=10.5)
for spine in ax.spines.values():
    spine.set_color("#30363D")

ax.set_ylabel("Win Rate (%)", color="#C9D1D9", fontsize=11, labelpad=10)

leg = ax.legend(loc="upper right", frameon=True, facecolor="#0E1117", edgecolor="#30363D", fontsize=10, title="Arquetipo de Mapa")
leg.get_title().set_color("#8B949E")
for text in leg.get_texts():
    text.set_color("#E6EDF3")

plt.savefig("data/figures/curvas_rendimiento_fase.png", dpi=300, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.show()