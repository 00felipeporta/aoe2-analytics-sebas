# Age of Empires II - Competitive Analytics & Match Predictor — Sebastian

Análisis de rendimiento competitivo 1v1 y herramienta interactiva de scouting sobre **490 partidas oficiales y scrims** de **Sebastian** (ID: `2783660`) frente a jugadores registrados en Liquipedia.

🔗 **[Abrir App Interactiva en Vivo (Streamlit)](https://aoe2-analytics-sebas.streamlit.app/)**

---

## Principales Hallazgos (Insights)

1. **Efecto Momentum vs. Derrota en Series:** Tras ganar una partida en una serie, su tasa de victoria sube al **85.5%** ($n=283$), frente al **68.4%** en el *Game 1*. Sin embargo, cuando pierde un mapa, su rendimiento en el siguiente juego cae al **35.9%** ($n=131$).
2. **Dominio Temprano vs. Desgaste en Agua y Abierto:** En mapas de **Agua**, gana el **100%** ($39/39$) de las partidas que cierran antes del minuto 25, pero cae al **45.9%** entre los minutos 40 y 60. En mapas **Abiertos**, su pico está en Castillos (**72.9%**), cayendo al **41.2%** en *Post-Imperial* ($>60\text{ min}$).
3. **Outliers en el Draft (Z-Score):** Sus elecciones de mayor rentabilidad ($Z > +1.0$) son **Inca** ($12/12$), **Shu** ($10/10$), **Sicilians** ($10/10$) y **Poles** ($8/8$), mientras que **Vikings** ($33.3\%$, $Z = -2.20$) y **Romans** ($42.9\%$, $Z = -1.65$) representan sus principales puntos débiles.

---

## Visualizaciones Estáticas

### Matriz de Decisión de Draft
![Matriz de Draft](data/figures/heatmap_arquetipo_fase.png)

### Importancia de Variables (Machine Learning)
![Importancia de Variables](data/figures/feature_importance.png)

---

## Modelo Predictivo (Random Forest)

Se entrenó un clasificador *Random Forest* (`max_depth=6`, `n_estimators=200`) alcanzando una exactitud (**Accuracy**) del **82.7%** sobre el conjunto de prueba:
* **Variables más influyentes:** El contexto previo en la serie (`Viene_de_Perder` / `Viene_de_Ganar`) y la duración in-game (`min_juego`) concentran más del 50% del poder predictivo, por encima de la civilización elegida.
* **Nota metodológica:** Debido al desbalance de clases (~70% de victorias en el historial), el modelo detecta el 97% de las victorias (*recall* 0.97) y el 50% de las derrotas (*recall* 0.50).

---

## Arquitectura y Stack Tecnológico

* **Extracción (ETL):** Python (`requests`, `json`) consumiendo la API pública de *AoE2 Companion* con paginación y control de *rate limiting*.
* **Base de Datos y Modelado SQL:** PostgreSQL (`matches`, `match_players`), vistas normalizadas (`REGEXP_REPLACE`), *CTEs*, *Window Functions* (`LAG`, `RANK`, `AVG OVER`) y cálculo de *Z-Scores*.
* **Ciencia de Datos y Web App:** `pandas`, `scikit-learn`, `plotly`, `matplotlib`, `seaborn` y `streamlit`.
