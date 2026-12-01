# from pathlib import Path
# print(Path.cwd())

# import os
# os.chdir("c:/Users/juan/Desktop/aoe_analytics")

import json  # Permite leer y guardar archivos en formato JSON
import os  # Permite interactuar con el sistema operativo y crear carpetas
import requests  # Permite hacer peticiones HTTP a APIs externas

# Crea la estructura de carpetas 'data/raw' si no existe (evita FileNotFoundError)
os.makedirs("data/raw", exist_ok=True)

# Define el ID único de Sebastian en AoE2 y la cabecera de identificación para la API
PROFILE_ID = 2783660
headers = {"User-Agent": "AoE2-DataScience-Portfolio-Project/1.0"}

# --- 1. OBTENER DATOS DEL PERFIL ---
# Construye la URL del perfil y realiza la petición GET al servidor
url_profile = f"https://data.aoe2companion.com/api/profiles/{PROFILE_ID}"
resp_profile = requests.get(url_profile, headers=headers)

# Verifica si el servidor respondió correctamente (código 200) y guarda el JSON
print(f"Estado Perfil: {resp_profile.status_code}")
if resp_profile.status_code == 200:
    with open("data/raw/sebas_profile.json", "w", encoding="utf-8") as f:
        json.dump(resp_profile.json(), f, indent=4, ensure_ascii=False)
    print("-> Guardado: data/raw/sebas_profile.json")

# --- 2. OBTENER HISTORIAL DE PARTIDAS ---
# Define el endpoint de partidas y los parámetros de búsqueda (ID y página 1)
url_matches = "https://data.aoe2companion.com/api/matches"
params = {"profile_ids": PROFILE_ID, "page": 1}

# Realiza la petición GET enviando los parámetros de consulta
resp_matches = requests.get(url_matches, params=params, headers=headers)

# Si la respuesta es exitosa, guarda las partidas y muestra las claves principales del JSON
print(f"Estado Partidas: {resp_matches.status_code}")
if resp_matches.status_code == 200:
    matches_data = resp_matches.json()
    with open("data/raw/sebas_matches_p1.json", "w", encoding="utf-8") as f:
        json.dump(matches_data, f, indent=4, ensure_ascii=False)
    print("-> Guardado: data/raw/sebas_matches_p1.json")
    print("Claves principales en partidas:", list(matches_data.keys()))
else:
    print("Error en partidas:", resp_matches.text)