
-- Perfilado general: agrupa las partidas por tipo de cola y verifica si ambos jugadores tienen Liquipedia
SELECT 
    m.leaderboard_name,
    p1.has_liquipedia AS sebas_liquipedia,
    p2.has_liquipedia AS rival_liquipedia,
    COUNT(*) AS cantidad_partidas,
    ROUND(AVG(m.duration_seconds::numeric) / 60.0, 1) AS duracion_promedio_min,
    ROUND(100.0 * SUM(CASE WHEN p1.won THEN 1 ELSE 0 END) / COUNT(*), 1) AS winrate_sebas_pct
FROM matches m
JOIN match_players p1 ON m.match_id = p1.match_id AND p1.profile_id = 2783660
JOIN match_players p2 ON m.match_id = p2.match_id AND p2.profile_id != 2783660
GROUP BY m.leaderboard_name, p1.has_liquipedia, p2.has_liquipedia
ORDER BY cantidad_partidas DESC;