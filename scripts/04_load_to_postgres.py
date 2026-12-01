# from pathlib import Path 
# Path.cwd()
# import os
# os.chdir("c:/users/juan/desktop/aoe_analytics")

import json  # Permite leer el archivo JSON crudo descargado
from datetime import datetime  # Permite convertir texto de fechas y calcular duraciones
import pandas as pd  # Permite estructurar los datos en tablas (DataFrames)
from sqlalchemy import create_engine, text  # Permite conectar Python con PostgreSQL y ejecutar SQL

# --- 1. CONFIGURACIÓN DE CONEXIÓN A POSTGRESQL ---
# Formato: postgresql://usuario:contraseña@localhost:5432/nombre_base_datos
DB_URL = "postgresql+psycopg2://USUARIO:CONTRASEÑA@localhost:5432/aoe2_sebas"
engine = create_engine(DB_URL)

# --- 2. LECTURA Y TRANSFORMACIÓN DEL JSON ---
# Carga las partidas 1v1 desde el archivo local ampliado
with open("data/raw/sebas_1v1_raw.json", "r", encoding="utf-8") as f:
    raw_matches = json.load(f)

lista_partidas = []  # Acumulará las filas para la tabla 'matches'
lista_jugadores = []  # Acumulará las filas para la tabla 'match_players'

# Recorre cada partida para extraer y limpiar los campos necesarios
for m in raw_matches:
    match_id = m.get("matchId")
    started = m.get("started")
    finished = m.get("finished")

    # Calcula la duración en segundos si ambas fechas están presentes
    duration_sec = None
    if started and finished:
        dt_start = datetime.fromisoformat(started.replace("Z", "+00:00"))
        dt_end = datetime.fromisoformat(finished.replace("Z", "+00:00"))
        duration_sec = int((dt_end - dt_start).total_seconds())

    # Agrega el registro limpio a la lista de partidas
    lista_partidas.append({
        "match_id": match_id,
        "started_at": started,
        "finished_at": finished,
        "duration_seconds": duration_sec,
        "leaderboard_name": m.get("leaderboardName"),
        "lobby_name": m.get("name"),
        "map_name": m.get("mapName"),
        "patch": m.get("patch"),
    })

    # Extrae los datos de los 2 jugadores (equipo 0 y equipo 1)
    for team in m.get("teams", []):
        for p in team.get("players", []):
            lista_jugadores.append({
                "match_id": match_id,
                "profile_id": p.get("profileId"),
                "player_name": p.get("name"),
                "civ_name": p.get("civName"),
                "rating": p.get("rating"),
                "rating_diff": p.get("ratingDiff"),
                "won": p.get("won"),
                "has_liquipedia": bool(p.get("socialLiquipedia")),
            })

# --- 3. LIMPIEZA PREVIA Y CARGA A SQL ---
df_matches = pd.DataFrame(lista_partidas)
df_players = pd.DataFrame(lista_jugadores)

# Vacía las tablas existentes en cascada para evitar conflictos de clave primaria duplicada
with engine.begin() as conn:
    conn.execute(text("TRUNCATE TABLE matches CASCADE;"))

# Inserta todos los registros nuevos en PostgreSQL
df_matches.to_sql("matches", engine, if_exists="append", index=False)
df_players.to_sql("match_players", engine, if_exists="append", index=False)

print(f"¡Recarga exitosa! Se insertaron {len(df_matches)} partidas y {len(df_players)} registros de jugadores.")