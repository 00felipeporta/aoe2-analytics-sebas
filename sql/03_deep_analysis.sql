-- Consulta 1: ¿En qué fase de la partida pierde más Sebas? (Análisis por duración y arquetipo)
-- Analiza el Win Rate según la duración de la partida (fases del juego) dentro de cada arquetipo
WITH partidas_fases AS (
    SELECT 
        arquetipo_mapa,
        gano_sebas,
        min_juego,
        -- Clasifica la duración in-game en 4 etapas tácticas de AoE2
        CASE 
            WHEN min_juego < 25 THEN '1. Early / Feudal (<25m)'
            WHEN min_juego >= 25 AND min_juego < 40 THEN '2. Mid / Castillos (25-40m)'
            WHEN min_juego >= 40 AND min_juego < 60 THEN '3. Late / Imperial (40-60m)'
            ELSE '4. Post-Imp / Trash War (>60m)'
        END AS fase_partida
    FROM vw_sebas_tournament_matches
)
SELECT 
    arquetipo_mapa,
    fase_partida,
    COUNT(*) AS partidas,
    SUM(CASE WHEN gano_sebas THEN 1 ELSE 0 END) AS victorias,
    ROUND(100.0 * AVG(CASE WHEN gano_sebas THEN 1.0 ELSE 0.0 END)::numeric, 1) AS winrate_pct
FROM partidas_fases
GROUP BY arquetipo_mapa, fase_partida
ORDER BY arquetipo_mapa, fase_partida;

--------------------------------------------------------------------------------------------------------------------------------
-- Consulta 2: Efecto "Tilt" o Momentum en Series (Window Function LAG)
--------------------------------------------------------------------------------------------------------------------------------
-- Evalúa el impacto de la partida anterior dentro de una misma serie contra el mismo rival
WITH historial_series AS (
    SELECT 
        match_id,
        started_at::TIMESTAMPTZ AS fecha_hora, -- Convierte el texto a marca de tiempo real
        rival,
        arquetipo_mapa,
        gano_sebas,
        -- Obtiene el resultado de la partida anterior contra ese mismo rival en el mismo día
        LAG(gano_sebas) OVER (
            PARTITION BY rival, started_at::TIMESTAMPTZ::DATE 
            ORDER BY started_at::TIMESTAMPTZ
        ) AS resultado_anterior,
        -- Calcula los minutos transcurridos desde el inicio de la partida anterior en esa serie
        EXTRACT(EPOCH FROM (
            started_at::TIMESTAMPTZ - LAG(started_at::TIMESTAMPTZ) OVER (
                PARTITION BY rival, started_at::TIMESTAMPTZ::DATE 
                ORDER BY started_at::TIMESTAMPTZ
            )
        )) / 60.0 AS min_desde_anterior
    FROM vw_sebas_tournament_matches
)
SELECT 
    -- Clasifica el contexto previo de la partida dentro de la serie del día
    CASE 
        WHEN resultado_anterior IS NULL OR min_desde_anterior > 180 THEN '1. Game 1 (Inicio de serie)'
        WHEN resultado_anterior = TRUE THEN '2. Viene de GANAR en la serie'
        WHEN resultado_anterior = FALSE THEN '3. Viene de PERDER en la serie'
    END AS contexto_serie,
    COUNT(*) AS partidas,
    SUM(CASE WHEN gano_sebas THEN 1 ELSE 0 END) AS victorias,
    ROUND(100.0 * AVG(CASE WHEN gano_sebas THEN 1.0 ELSE 0.0 END)::numeric, 1) AS winrate_pct
FROM historial_series
GROUP BY contexto_serie
ORDER BY contexto_serie;

/*Este efecto combina dos cosas: 
 1) impacto anímico/de adaptación en el draft tras perder su mapa elegido (home map)
 2) el efecto de las series barridas (sweeps 3-0 / 0-3), ya que contra rivales de menor nivel gana varias seguidas 
 (inflando el 85.5%) y contra el Top 3 mundial suele perder varias seguidas (inflando el 35.9%).
*/

--------------------------------------------------------------------------------------------------------------------------------
-- Consulta 3: Rendimiento por Civilización propia y Z-Score (Outliers estadísticos)
-- Z-Score mayor a +1.0 indica una civilización donde rinde muy por encima de su promedio habitual.
-- Z-Score menor a -1.0 señala un punto débil marcado.
--------------------------------------------------------------------------------------------------------------------------------
-- Calcula el Win Rate de Sebastian por civilización propia y su Z-Score respecto a su media
WITH stats_civ AS (
    SELECT 
        civ_sebas,
        COUNT(*) AS partidas,
        SUM(CASE WHEN gano_sebas THEN 1 ELSE 0 END) AS victorias,
        -- Calcula el porcentaje de victorias casteando previamente a numeric
        ROUND((100.0 * SUM(CASE WHEN gano_sebas THEN 1 ELSE 0 END))::numeric / COUNT(*), 1) AS winrate_pct
    FROM vw_sebas_tournament_matches
    GROUP BY civ_sebas
    -- Filtra civilizaciones con al menos 8 partidas para evitar muestras poco representativas
    HAVING COUNT(*) >= 8
)
SELECT 
    civ_sebas,
    partidas,
    victorias,
    winrate_pct,
    -- Calcula el promedio general de Win Rate entre todas sus civilizaciones frecuentes usando Window Function
    ROUND(AVG(winrate_pct) OVER ()::numeric, 1) AS promedio_general_pct,
    -- Calcula el Z-Score: cuántas desviaciones estándar se aleja cada civilización de su media
    ROUND(
        (winrate_pct - AVG(winrate_pct) OVER ())::numeric / 
        NULLIF(STDDEV_SAMP(winrate_pct) OVER ()::numeric, 0), 
        2
    ) AS z_score,
    -- Asigna un ranking de mejor a peor civilización según su Win Rate
    RANK() OVER (ORDER BY winrate_pct DESC, partidas DESC) AS ranking_civ
FROM stats_civ
ORDER BY z_score DESC;

--------------------------------------------------------------------------------------------------------------------------------
-- Consulta 4: ¿Contra qué civilizaciones rivales sufre más Sebas? (Counters del meta)
-- Identifica qué civilizaciones elegidas por el oponente le generan mayores problemas
--------------------------------------------------------------------------------------------------------------------------------
-- Analiza el rendimiento de Sebastian según la civilización elegida por su rival (mínimo 8 partidas)
SELECT 
    civ_rival,
    COUNT(*) AS partidas_enfrentadas,
    SUM(CASE WHEN gano_sebas THEN 1 ELSE 0 END) AS victorias_sebas,
    ROUND((100.0 * SUM(CASE WHEN gano_sebas THEN 1 ELSE 0 END))::numeric / COUNT(*), 1) AS winrate_sebas_pct,
    ROUND(AVG(min_juego)::numeric, 1) AS duracion_media_min
FROM vw_sebas_tournament_matches
GROUP BY civ_rival
HAVING COUNT(*) >= 8
ORDER BY winrate_sebas_pct ASC, partidas_enfrentadas DESC;