import os  # Permite gestionar rutas del sistema operativo
import matplotlib.pyplot as plt  # Permite configurar y guardar gráficos
import pandas as pd  # Permite manipular DataFrames y variables categóricas
import seaborn as sns  # Permite generar gráficos estadísticos
from sklearn.ensemble import RandomForestClassifier  # Modelo de clasificación basado en árboles
from sklearn.metrics import accuracy_score, classification_report  # Métricas de evaluación del modelo
from sklearn.model_selection import train_test_split  # Divide los datos en entrenamiento y prueba
from sqlalchemy import create_engine  # Permite conectar Python con PostgreSQL

# Fija el directorio raíz del proyecto y asegura la carpeta de figuras
os.chdir("c:/users/juan/desktop/aoe_analytics")
os.makedirs("data/figures", exist_ok=True)

# Configura la conexión a PostgreSQL
DB_URL = "postgresql+psycopg2://usuario:cotraseña@localhost:5432/aoe2_sebas"
engine = create_engine(DB_URL)

# Consulta la vista limpia calculando también el contexto previo en la serie mediante LAG()
query = """
WITH series AS (
    SELECT 
        v.*,
        LAG(v.gano_sebas) OVER (
            PARTITION BY v.rival, v.started_at::TIMESTAMPTZ::DATE 
            ORDER BY v.started_at::TIMESTAMPTZ
        ) AS res_anterior,
        EXTRACT(EPOCH FROM (
            v.started_at::TIMESTAMPTZ - LAG(v.started_at::TIMESTAMPTZ) OVER (
                PARTITION BY v.rival, v.started_at::TIMESTAMPTZ::DATE 
                ORDER BY v.started_at::TIMESTAMPTZ
            )
        )) / 60.0 AS min_desde_ant
    FROM vw_sebas_tournament_matches v
)
SELECT 
    arquetipo_mapa,
    min_juego,
    civ_sebas,
    civ_rival,
    CASE 
        WHEN res_anterior IS NULL OR min_desde_ant > 180 THEN 'Game_1'
        WHEN res_anterior = TRUE THEN 'Viene_de_Ganar'
        ELSE 'Viene_de_Perder'
    END AS contexto_serie,
    gano_sebas
FROM series;
"""
df = pd.read_sql(query, engine)

# Agrupa civilizaciones poco frecuentes (< 10 partidas) como 'Otras' para evitar sobreajuste
top_civs_sebas = df["civ_sebas"].value_counts()[lambda x: x >= 10].index
top_civs_rival = df["civ_rival"].value_counts()[lambda x: x >= 10].index
df["civ_sebas_clean"] = df["civ_sebas"].where(df["civ_sebas"].isin(top_civs_sebas), "Otras")
df["civ_rival_clean"] = df["civ_rival"].where(df["civ_rival"].isin(top_civs_rival), "Otras")

# Selecciona las variables predictoras (X) y la variable objetivo (y)
features = ["arquetipo_mapa", "min_juego", "contexto_serie", "civ_sebas_clean", "civ_rival_clean"]
X = pd.get_dummies(df[features], drop_first=False)  # Convierte texto a columnas binarias (One-Hot Encoding)
y = df["gano_sebas"].astype(int)  # Convierte TRUE/FALSE a 1/0

# Divide el dataset en 80% entrenamiento y 20% prueba manteniendo la proporción de victorias
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)

# Entrena el modelo Random Forest con parámetros controlados para evitar memorizar ruido
modelo_rf = RandomForestClassifier(n_estimators=200, max_depth=6, random_state=42)
modelo_rf.fit(X_train, y_train)

# Evalúa el rendimiento del modelo sobre partidas que nunca vio (conjunto de prueba)
y_pred = modelo_rf.predict(X_test)
print(f"Exactitud (Accuracy) en Test: {accuracy_score(y_test, y_pred):.1%}")
print("-" * 50)
print(classification_report(y_test, y_pred, target_names=["Derrota (0)", "Victoria (1)"]))

# Extrae las 12 variables más influyentes para las predicciones del modelo
importancias = pd.DataFrame({
    "variable": X.columns,
    "importancia": modelo_rf.feature_importances_
}).sort_values("importancia", ascending=False).head(12)

# Genera y guarda el gráfico de barras con las variables más determinantes
# Agrupa las importancias de las columnas binarias según su variable original legible
grupos_importancia = {
    "Contexto en la Serie (Racha previa)": modelo_rf.feature_importances_[
        X.columns.str.startswith("contexto_serie")
    ].sum(),
    "Civilización del Rival": modelo_rf.feature_importances_[
        X.columns.str.startswith("civ_rival_clean")
    ].sum(),
    "Civilización de Sebastian": modelo_rf.feature_importances_[
        X.columns.str.startswith("civ_sebas_clean")
    ].sum(),
    "Duración de la Partida (Minutos)": modelo_rf.feature_importances_[
        X.columns == "min_juego"
    ].sum(),
    "Arquetipo de Mapa": modelo_rf.feature_importances_[
        X.columns.str.startswith("arquetipo_mapa")
    ].sum(),
}

# Convierte el diccionario a DataFrame y ordena de mayor a menor peso en porcentaje
importancias = (
    pd.DataFrame({
        "variable": list(grupos_importancia.keys()),
        "importancia": [v * 100 for v in grupos_importancia.values()],
    })
    .sort_values("importancia", ascending=False)
)

# Genera y guarda el gráfico de barras limpio en porcentaje
plt.figure(figsize=(9, 5))
ax = sns.barplot(
    data=importancias,
    x="importancia",
    y="variable",
    palette="viridis",
    hue="variable",
    legend=False,
)

# Agrega el porcentaje exacto al final de cada barra para facilitar la lectura
for contenedor in ax.containers:
    ax.bar_label(contenedor, fmt=" %.1f%%", padding=4, fontsize=10, fontweight="bold")

plt.title("Factores que Más Influyen en el Resultado de Sebastian", fontsize=12.5, pad=12)
plt.xlabel("Peso Relativo en la Predicción (%)", fontsize=10.5)
plt.ylabel("")
plt.xlim(0, importancias["importancia"].max() * 1.15)
plt.tight_layout()
plt.savefig("data/figures/feature_importance.png", dpi=300)
plt.show()
print("Gráfico actualizado en data/figures/feature_importance.png")

##########################

# Crea la carpeta 'data/processed' si no existe
os.makedirs("data/processed", exist_ok=True)

# Guarda el reporte de métricas del modelo en un archivo de texto plano
with open("data/processed/model_metrics.txt", "w", encoding="utf-8") as f:
    f.write(f"Exactitud (Accuracy) en Test: {accuracy_score(y_test, y_pred):.1%}\n")
    f.write("-" * 50 + "\n")
    f.write(classification_report(y_test, y_pred, target_names=["Derrota (0)", "Victoria (1)"]))