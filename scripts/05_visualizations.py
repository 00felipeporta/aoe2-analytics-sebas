import os  # Permite gestionar rutas y crear carpetas de salida
import matplotlib.pyplot as plt  # Permite configurar y guardar gráficos
import pandas as pd  # Permite manipular los datos extraídos de SQL
import seaborn as sns  # Permite crear gráficos estadísticos avanzados
from sqlalchemy import create_engine  # Permite conectar Python con PostgreSQL

# Fija el directorio raíz del proyecto y crea la carpeta para guardar imágenes
os.chdir("c:/users/juan/desktop/aoe_analytics")
os.makedirs("data/figures", exist_ok=True)

# Configura la conexión a PostgreSQL (reemplazá usuario, contraseña y puerto)
DB_URL = "postgresql+psycopg2://USUARIO:CONTRASEÑA@localhost:5432/aoe2_sebas"
engine = create_engine(DB_URL)

# Consulta directamente la vista limpia que creamos en PostgreSQL
query = "SELECT * FROM vw_sebas_tournament_matches;"
df = pd.read_sql(query, engine)

print(f"Dataset cargado en Python: {len(df)} partidas competitivas.")

# Crea una columna categórica con las 4 fases de duración in-game
bins = [0, 25, 40, 60, 999]
labels = ["Early (<25m)", "Mid (25-40m)", "Late (40-60m)", "Post-Imp (>60m)"]
df["fase_partida"] = pd.cut(df["min_juego"], bins=bins, labels=labels)

# Calcula la tabla dinámica (Heatmap) de Win Rate cruzando Arquetipo vs. Fase
pivot_wr = df.pivot_table(
    index = "arquetipo_mapa",
    columns = "fase_partida",
    values = "gano_sebas",
    aggfunc = "mean",
    observed = False,
) * 100

# Configura el estilo visual y genera el Mapa de Calor (Heatmap)
plt.figure(figsize=(10, 6))
sns.heatmap(
    pivot_wr,
    annot=True,
    fmt=".1f",
    cmap="RdYlGn",
    vmin=35,
    vmax=100,
    cbar_kws={"label": "Win Rate (%)"},
)
plt.title("Win Rate de Sebastian (%) por Arquetipo de Mapa y Fase del Juego", fontsize=13, pad=15)
plt.xlabel("Fase de la Partida (Minutos In-Game)", fontsize=11)
plt.ylabel("Arquetipo de Mapa", fontsize=11)
plt.tight_layout()

# Guarda el gráfico en alta resolución para incluirlo luego en GitHub
plt.savefig("data/figures/heatmap_arquetipo_fase.png", dpi=300)
plt.show()
print("Gráfico guardado en data/figures/heatmap_arquetipo_fase.png")