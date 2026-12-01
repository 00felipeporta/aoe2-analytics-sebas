select * from match_players mp ;
select * from matches;

select m.*, round(m.duration_seconds::numeric/60.0, 2) as duracion_minutos from matches m
order by m.duration_seconds;

-- Objetivo:
-- Caluclar media, variancia y z de cada uno
-- Ver outsiders
-- Quiero graficar también los outsiders para ver como es la distribucion de los tiempos
with tabla as(
select m.match_id
	, m.leaderboard_name
	, m.lobby_name
	, m.map_name
	, ROUND(m.duration_seconds::numeric/60.0, 2) as min
	, ROUND(AVG(m.duration_seconds::numeric/60.0) over (), 2) as media
from matches m
order by min
) select t.*
	--, round((t.min - t.media)^2, 2) as diferencia_cuadrada
	, round(stddev(t.min) over (), 2) as sd
	, round((t.min-t.media)/stddev(t.min) over (), 2) as z
	--, percentile_cont(0.25) WITHIN GROUP (ORDER BY t.min) as q1
from tabla t
;



select m.match_id
	, m.leaderboard_name
	, p2.player_name AS rival
	, p2.civ_name AS civ_rival
	, p1.civ_name AS civ_sebas
	, p1.won AS gano_sebas
	, m.lobby_name
	, m.map_name
	, ROUND(m.duration_seconds::numeric/60.0, 2) as min
	, ROUND(AVG(m.duration_seconds::numeric/60.0) over (), 2) as media
from matches m
join match_players p1 ON m.match_id = p1.match_id AND p1.profile_id = 2783660
join match_players p2 ON m.match_id = p2.match_id AND p2.profile_id != 2783660
WHERE m.leaderboard_name = 'Unranked'
AND p2.has_liquipedia = TRUE
ORDER BY m.started_at 
;
SELECT 
	map_name 
	, COUNT (*) frec
	FROM
(
-- Inspecciona las 78 partidas Unranked contra rivales con Liquipedia para detectar torneos vs. scrims
SELECT 
    m.match_id,                                -- ID de la partida
    m.started_at::DATE AS fecha,               -- Fecha en formato YYYY-MM-DD
    m.map_name,                                -- Nombre del mapa (ej. prefijos de torneo como GXPL_)
    m.lobby_name,                              -- Nombre de la sala creada
    ROUND(m.duration_seconds::numeric / 60.0, 1) AS min,-- Duración en minutos (útil para detectar restarts < 2 min)
    p2.player_name AS rival,                   -- Nombre del oponente profesional
    p1.civ_name AS civ_sebas,                  -- Civilización usada por Sebastian
    p2.civ_name AS civ_rival,                  -- Civilización usada por el rival
    p1.won AS gano_sebas                       -- Resultado para Sebastian (TRUE/FALSE)
FROM matches m
-- Une con los datos de Sebastian
JOIN match_players p1 ON m.match_id = p1.match_id AND p1.profile_id = 2783660
-- Une con los datos del rival asegurando que también sea un jugador registrado en Liquipedia
JOIN match_players p2 ON m.match_id = p2.match_id AND p2.profile_id != 2783660
WHERE m.leaderboard_name = 'Unranked'          -- Filtra solo partidas de sala privada
  AND p2.has_liquipedia = TRUE                 -- Filtra solo rivales con perfil en Liquipedia
--ORDER BY m.started_at DESC                    -- Ordena de la más reciente a la más antigua
ORDER BY m.duration_seconds 
)
GROUP BY map_name
ORDER BY frec DESC
;

-- Crea o reemplaza una vista limpia con las partidas competitivas 1v1 válidas de Sebastian
CREATE OR REPLACE VIEW vw_sebas_tournament_matches AS
SELECT 
    m.match_id,                                      -- ID único de la partida
    m.started_at,                                    -- Fecha y hora de inicio
    ROUND(m.duration_seconds::numeric / 60.0, 1) AS min_reales, -- Duración en minutos reales
    ROUND((m.duration_seconds * 1.7)::numeric / 60.0, 1) AS min_juego, -- Duración estimada dentro del juego (1.7x)
    -- Extrae la sigla del torneo según el prefijo del mapa
    CASE 
        WHEN m.map_name LIKE 'TG2%'  THEN 'The Garrison 2'
        WHEN m.map_name LIKE 'SD3%'  THEN 'SD3 Tournament'
        WHEN m.map_name LIKE 'GXPL%' THEN 'GXPL'
        ELSE 'Otro / Lobby'
    END AS torneo,
    -- Normaliza el nombre del mapa quitando prefijos, versiones (v0a, v2) y '(Custom)'
    TRIM(
        REGEXP_REPLACE(
            REGEXP_REPLACE(m.map_name, '^(TG2 - |SD3 |GXPL_)', ''), -- Quita el prefijo del torneo
            '\s*(v[0-9]+[a-z]?|\(Custom\))', '', 'g'               -- Quita versiones y '(Custom)'
        )
    ) AS mapa_normalizado,
    m.map_name AS mapa_original,                     -- Conserva el nombre original por auditoría
    p1.civ_name AS civ_sebas,                        -- Civilización jugada por Sebastian
    p2.player_name AS rival,                         -- Nombre del oponente
    p2.civ_name AS civ_rival,                        -- Civilización jugada por el oponente
    p1.won AS gano_sebas                             -- Resultado (TRUE = Victoria, FALSE = Derrota)
FROM matches m
-- Une con el registro de Sebastian
JOIN match_players p1 ON m.match_id = p1.match_id AND p1.profile_id = 2783660
-- Une con el registro del rival
JOIN match_players p2 ON m.match_id = p2.match_id AND p2.profile_id != 2783660
WHERE m.leaderboard_name = 'Unranked'                -- Solo salas privadas (torneos / scrims)
  AND p2.has_liquipedia = TRUE                       -- Solo contra rivales profesionales registrados
  AND m.map_name LIKE '%(Custom)%'                   -- Asegura que sea un mapa oficial de torneo
  AND m.duration_seconds >= 120                      -- Descarta restarts administrativos (< 2 min reales)
;

select * from vw_sebas_tournament_matches;
select DISTINCT mapa_normalizado from vw_sebas_tournament_matches;

-- Verifica cuántas partidas limpias quedaron y muestra el top de mapas normalizados
SELECT 
    mapa_normalizado,
    COUNT(*) AS partidas,
    SUM(CASE WHEN gano_sebas THEN 1 ELSE 0 END) AS victorias,
    ROUND(100.0 * AVG(CASE WHEN gano_sebas THEN 1.0 ELSE 0.0 END), 1) AS winrate_pct
FROM vw_sebas_tournament_matches
GROUP BY mapa_normalizado
ORDER BY partidas DESC, winrate_pct ASC;

SELECT 
	tm.gano_sebas
    , ROUND(AVG(tm.min_juego::numeric), 2) AS media_min_juego
    , PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY tm.min_juego) AS mediana
    , PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY tm.min_juego) AS q1
    , PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY tm.min_juego) AS q3
FROM vw_sebas_tournament_matches tm
GROUP BY tm.gano_sebas

SELECT * FROM vw_sebas_tournament_matches
ORDER BY started_at ASC;


-- Lista los mapas normalizados ordenados por frecuencia para definir los arquetipos
SELECT 
    mapa_normalizado,
    COUNT(*) AS partidas,
    SUM(CASE WHEN gano_sebas THEN 1 ELSE 0 END) AS victorias,
    ROUND(100.0 * AVG(CASE WHEN gano_sebas THEN 1.0 ELSE 0.0 END)::numeric, 1) AS winrate_pct
FROM vw_sebas_tournament_matches
GROUP BY mapa_normalizado
ORDER BY partidas DESC, winrate_pct ASC;

-- Actualiza la vista de partidas competitivas incluyendo nuevos torneos y arquetipos de mapa
CREATE OR REPLACE VIEW vw_sebas_tournament_matches AS
WITH mapas_limpios AS (
    SELECT 
        m.match_id,                                             -- ID único de la partida
        m.started_at,                                           -- Fecha y hora de inicio
        ROUND(m.duration_seconds::numeric / 60.0, 1) AS min_reales, -- Duración en minutos reales
        ROUND((m.duration_seconds * 1.7)::numeric / 60.0, 1) AS min_juego, -- Duración estimada en el juego (1.7x)
        -- Clasifica el torneo según el prefijo del nombre del mapa
        CASE 
            WHEN m.map_name ILIKE 'TG2%' THEN 'The Garrison 2'
            WHEN m.map_name ILIKE 'SD3%' THEN 'SD3 Tournament'
            WHEN m.map_name ILIKE 'KotD%' THEN 'King of the Desert'
            WHEN m.map_name ILIKE 'RBW%' THEN 'Red Bull Wololo'
            WHEN m.map_name ILIKE 'TTL%' THEN 'T90 Titans League'
            WHEN m.map_name ILIKE 'W5%' OR m.map_name ILIKE 'MTW5%' THEN 'Warlords'
            WHEN m.map_name ILIKE 'GXPL%' THEN 'GXPL'
            WHEN m.map_name ILIKE 'BD %' OR m.map_name ILIKE '% BD%' THEN 'Torneo Brasil (BD)'
            WHEN m.map_name ILIKE 'LYC%' THEN 'LYC'
            ELSE 'Otro Torneo'
        END AS torneo,
        -- Limpia prefijos de torneo, sufijos BD, versiones, guiones bajos y '(Custom)'
        TRIM(
            REGEXP_REPLACE(
                REGEXP_REPLACE(
                    REGEXP_REPLACE(
                        REPLACE(m.map_name, '_', ' '),          -- Reemplaza guiones bajos por espacios
                        '^(TG2 - |SD3 |KotD6, |KotD, |RBW[0-9], |TTL[0-9][A-Z]? |MTW5 |W5 - |GXPL |BD |LYC - |TC 2 )', '', 'i' -- Quita prefijos
                    ),
                    '\s*(v[0-9]+[a-z]?|\(Custom\)|\(Regicide\)| BD)$', '', 'gi' -- Quita versiones y etiquetas finales
                ),
                'FernandoDeNoronha', 'Fernando de Noronha', 'g' -- Unifica nombre compuesto sin espacios
            )
        ) AS mapa_normalizado,
        m.map_name AS mapa_original,                            -- Conserva nombre crudo para auditoría
        p1.civ_name AS civ_sebas,                               -- Civilización jugada por Sebastian
        p2.player_name AS rival,                                -- Nombre del oponente
        p2.civ_name AS civ_rival,                               -- Civilización jugada por el oponente
        p1.won AS gano_sebas                                    -- Resultado (TRUE = Victoria, FALSE = Derrota)
    FROM matches m
    -- Une con el registro de Sebastian
    JOIN match_players p1 ON m.match_id = p1.match_id AND p1.profile_id = 2783660
    -- Une con el registro del rival
    JOIN match_players p2 ON m.match_id = p2.match_id AND p2.profile_id != 2783660
    WHERE m.leaderboard_name = 'Unranked'                       -- Solo salas privadas de torneo/scrim
      AND p2.has_liquipedia = TRUE                              -- Solo contra rivales profesionales
      AND m.map_name LIKE '%(Custom)%'                          -- Solo mapas con script de torneo
      AND m.duration_seconds >= 120                             -- Descarta restarts administrativos (< 2 min)
)
SELECT 
    *,
    -- Agrupa los mapas limpios en 4 arquetipos estratégicos de AoE2
    CASE 
        WHEN mapa_normalizado ILIKE ANY (ARRAY[
            '%Nomad%', '%Chaos Pit%', '%MegaRandom%', '%Bedouins%', '%African Clearing%', '%King''s Hill%', '%Stranded%'
        ]) THEN 'Caótico'
        WHEN mapa_normalizado ILIKE ANY (ARRAY[
            '%Arena%', '%Hideout%', '%Mauerfall%', '%ZeWalls%', '%Regicide Fortress%', '%Black Forest%', '%Rampart%', '%Tulou%', '%Dzong%', '%Kerak%', '%Ubari%', '%Mesa Verde%'
        ]) THEN 'Cerrado'
        WHEN mapa_normalizado ILIKE ANY (ARRAY[
            '%Tidepool%', '%Chandalar%', '%Holy Hollow%', '%Xingu%', '%Fernando de Noronha%', '%Migration%', '%High Tides%', '%Te Fiti%', '%Crossings%', '%Loch Ness%', '%Immersion%', '%Valley%', '%River%', '%Pantanal%', '%Shoals%', '%Fish%', '%Thames%', '%Shorelines%', '%Swamp%', '%Islands%', '%Evacuation%', '%Cenotes%', '%Morass%', '%Bypass%', '%Thin Ice%', '%Monkey Island%', '%Comeer%', '%Lençóis%', '%Monocle%'
        ]) THEN 'Agua'
        ELSE 'Abierto'
    END AS arquetipo_mapa
FROM mapas_limpios;

select * from vw_sebas_tournament_matches;


-- Analiza el rendimiento de Sebastian por arquetipo estratégico de mapa
SELECT 
    arquetipo_mapa,                                             -- Categoría táctica del mapa
    COUNT(*) AS total_partidas,                                 -- Cantidad de partidas jugadas
    SUM(CASE WHEN gano_sebas THEN 1 ELSE 0 END) AS victorias,   -- Total de victorias
    ROUND(100.0 * AVG(CASE WHEN gano_sebas THEN 1.0 ELSE 0.0 END)::numeric, 1) AS winrate_pct, -- Porcentaje de victoria
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY min_juego)::numeric, 1) AS mediana_min_juego -- Mediana de duración en juego
FROM vw_sebas_tournament_matches
GROUP BY arquetipo_mapa
ORDER BY total_partidas DESC;