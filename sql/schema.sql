-- Elimina las tablas si ya existen para poder reiniciar el esquema limpiamente
DROP TABLE IF EXISTS match_players;
DROP TABLE IF EXISTS matches;

-- Tabla padre: almacena los datos generales de cada partida 1v1
CREATE TABLE matches (
    match_id BIGINT PRIMARY KEY,               -- ID único de la partida provisto por la API
    started_at TIMESTAMPTZ,                    -- Fecha y hora exacta de inicio
    finished_at TIMESTAMPTZ,                   -- Fecha y hora exacta de finalización
    duration_seconds INT,                      -- Duración total calculada en segundos
    leaderboard_name VARCHAR(50),              -- Tipo de cola (ej. Unranked, 1v1 Random Map)
    lobby_name VARCHAR(255),                   -- Nombre de la sala (clave para identificar torneos)
    map_name VARCHAR(150),                     -- Nombre del mapa jugado
    patch INT                                  -- Número de parche/versión del juego
);
select * from matches limit 3;
-- Tabla hija: almacena el rendimiento individual de cada uno de los 2 jugadores por partida
CREATE TABLE match_players (
    id SERIAL PRIMARY KEY,                     -- Identificador autoincremental del registro
    match_id BIGINT REFERENCES matches(match_id) ON DELETE CASCADE, -- Clave foránea vinculada a matches
    profile_id BIGINT NOT NULL,                -- ID único del jugador (2783660 para Sebastian)
    player_name VARCHAR(100),                  -- Nick usado en esa partida
    civ_name VARCHAR(50),                      -- Civilización elegida
    rating INT,                                -- ELO del jugador al momento de la partida
    rating_diff INT,                           -- Puntos ganados o perdidos (NULL en Unranked)
    won BOOLEAN,                               -- TRUE si ganó la partida, FALSE si perdió
    has_liquipedia BOOLEAN                     -- TRUE si el jugador tiene página en Liquipedia (filtro pro)
);

