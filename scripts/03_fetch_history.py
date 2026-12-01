"""
from pathlib import Path
Path.cwd()

import os
os.chdir("c:/users/juan/desktop/aoe_analytics")

import json  # Permite leer y guardar archivos en formato JSON
import time  # Permite pausar la ejecución para no saturar el servidor de la API
import requests  # Permite hacer peticiones HTTP a la API

# Configuración inicial de la búsqueda ampliada
PROFILE_ID = 2783660
TOTAL_PAGINAS = 80  # 80 páginas x 20 partidas = hasta 1.600 partidas a revisar
url_matches = "https://data.aoe2companion.com/api/matches"
headers = {"User-Agent": "AoE2-DataScience-Portfolio-Project/1.0"}

partidas_1v1 = []  # Lista donde acumularemos las partidas válidas en formato 1v1
ids_vistos = set()  # Conjunto para evitar guardar partidas duplicadas

# Bucle que recorre página por página desde la 1 hasta TOTAL_PAGINAS
for pagina in range(1, TOTAL_PAGINAS + 1):
    params = {"profile_ids": PROFILE_ID, "page": pagina}
    resp = requests.get(url_matches, params=params, headers=headers)

    # Verifica que la petición haya sido exitosa
    if resp.status_code != 200:
        print(f"Error en página {pagina}: código {resp.status_code}")
        break

    matches = resp.json().get("matches", [])

    # Si la página viene vacía, significa que llegamos al final del historial
    if not matches:
        print("No hay más partidas disponibles en el historial.")
        break

    # Recorre cada partida de la página actual y filtra solo las 1v1 no repetidas
    for m in matches:
        match_id = m.get("matchId")
        teams = m.get("teams", [])
        if (
            match_id not in ids_vistos
            and len(teams) == 2
            and len(teams[0]["players"]) == 1
            and len(teams[1]["players"]) == 1
        ):
            ids_vistos.add(match_id)
            partidas_1v1.append(m)

    # Muestra el progreso cada 10 páginas para mantener la consola limpia
    if pagina % 10 == 0 or pagina == TOTAL_PAGINAS:
        print(f"Página {pagina}/{TOTAL_PAGINAS} -> Acumuladas 1v1 únicas: {len(partidas_1v1)}")

    # Pausa de medio segundo entre peticiones por buenas prácticas
    time.sleep(0.5)

# Sobrescribe el archivo JSON crudo con el historial ampliado
ruta_salida = "data/raw/sebas_1v1_raw.json"
with open(ruta_salida, "w", encoding="utf-8") as f:
    json.dump(partidas_1v1, f, indent=4, ensure_ascii=False)

print("-" * 40)
print(f"¡Listo! Se guardaron {len(partidas_1v1)} partidas 1v1 únicas en {ruta_salida}")

"""

import json  # Permite guardar datos en formato JSON
import os  # Permite cambiar de carpeta y verificar rutas

# Cambia el directorio de trabajo a la raíz de tu proyecto
os.chdir("c:/users/juan/desktop/aoe_analytics")

# Crea la carpeta 'data/raw' por seguridad si no llegara a existir
os.makedirs("data/raw", exist_ok=True)

# Guarda las 1.464 partidas que ya quedaron cargadas en la variable 'partidas_1v1'
with open("data/raw/sebas_1v1_raw.json", "w", encoding="utf-8") as f:
    json.dump(partidas_1v1, f, indent=4, ensure_ascii=False)

print(f"¡Recuperadas! Se guardaron {len(partidas_1v1)} partidas en disco.")