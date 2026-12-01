import json  # Permite leer archivos en formato JSON

# Abre y carga en memoria el archivo de partidas descargado en el paso anterior
with open("data/raw/sebas_matches_p1.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# Muestra cuántas partidas totales existen en el historial y cuántas trae por página
print(f"Total de partidas registradas: {data['total']}")
print(f"Partidas por página: {data['perPage']}")
print("-" * 40)

# Extrae la primera partida de la lista para inspeccionar su estructura interna
primera_partida = data["matches"][0]

# Imprime las claves disponibles dentro de una partida (ej. mapa, fechas, equipos)
print("Claves de una partida:", list(primera_partida.keys()))
print("-" * 40)

# Muestra valores clave para identificar si es 1v1, torneo/lobby, mapa y duración
print("Mapa:", primera_partida.get("mapName"))
print("Tipo de partida / Leaderboard:", primera_partida.get("leaderboardName"))
print("Nombre del lobby (útil para torneos):", primera_partida.get("name"))
print("Inicio:", primera_partida.get("started"))
print("Fin:", primera_partida.get("finished"))

# Muestra la estructura de los equipos y jugadores dentro de esa partida
print("Estructura de 'teams':", json.dumps(primera_partida.get("teams"), indent=2))