# Modelo de estimación territorial del rezago educativo

## Uso y objetivo

Regresión del porcentaje municipal de analfabetismo en población de 7 años o más, según el Censo 2018. Se construye como ejercicio académico de estimación transversal y diagnóstico territorial. Las tasas observadas siguen siendo la evidencia principal cuando están disponibles.

La salida no es una probabilidad individual ni una predicción de deserción futura. No identifica estudiantes ni permite decisiones individuales.

## Datos y predictores

340 municipios y 22 departamentos. Ocho predictores censales: ruralidad, composición 0-14 y 65+, proporción de mujeres, hogares sin red eléctrica, hogares sin internet, uso de leña para cocinar y razón población/hogares.

Se excluyen los componentes algebraicos del analfabetismo, indicadores de escolaridad y la pobreza de 2023. No se introducen variables individuales sensibles o identificadores personales. El porcentaje de mujeres es una característica agregada y su presencia no permite inferir causas de las diferencias educativas.

## Entrenamiento y selección

- Semilla 42.
- GroupShuffleSplit: 16 departamentos y 239 municipios para entrenamiento; seis departamentos y 101 municipios para prueba.
- Prueba: Alta Verapaz, El Progreso, Guatemala, Quetzaltenango, Quiché y Santa Rosa.
- Selección de familia y parámetros por MAE medio en GroupKFold de cinco grupos del entrenamiento.
- Comparadores: media de entrenamiento, Ridge y árbol de regresión.
- Ganador: bosque de 300 árboles, `max_features=0.7`, `min_samples_leaf=3`, `max_depth=None`.
- El modelo conservado no se reajustó usando el conjunto de prueba.

## Desempeño

| Indicador | Bosque | Media de entrenamiento |
|---|---:|---:|
| MAE de prueba (pp) | 4.1524 | 9.7958 |
| RMSE de prueba (pp) | 5.7536 | 11.4014 |
| R² de prueba | 0.7411 | -0.0168 |

MAE ponderado por población de 7+: 3.1835 pp. MAE de entrenamiento: 1.7709 pp. Reducción del MAE de prueba frente a la media: 57.61%.

El MAE de validación cruzada del bosque es 4.0764 pp y el de Ridge, 4.1124 pp. La diferencia es pequeña y no demuestra superioridad estadística.

## Límites y errores territoriales

- El modelo subestima todos los municipios reservados de Alta Verapaz, con sesgo medio de -5.00 pp. En Quiché el MAE es 6.46 pp y el sesgo es -5.26 pp.
- MAE de municipios con ruralidad de al menos 50%: 4.54 pp. Para menor ruralidad: 3.54 pp.
- La evaluación usa una sola partición final geográfica. La incertidumbre depende de los departamentos reservados.
- Un bootstrap por seis departamentos arroja un intervalo percentil descriptivo del MAE de 2.90 a 5.34 pp. El escaso número de grupos limita su estabilidad. No es un intervalo de predicción municipal.
- El control por departamento reduce, pero no elimina, la dependencia espacial entre territorios vecinos.
- Los predictores están correlacionados. La importancia por permutación no identifica causas ni efectos de intervenciones.
- Los datos observan 2018. No se validó extrapolación a 2026 ni a ciclos lectivos futuros.

## Archivos

La partición exacta se entrega en `results/particion_geografica.csv`; las 101 predicciones independientes, en `results/predicciones_prueba.csv`; y las métricas completas, en `results/evaluacion_modelo.json`.

`results/estimaciones_cruzadas_340.csv` es exploratorio: se generan predicciones fuera del departamento de cada observación, pero los hiperparámetros ya fueron seleccionados. No constituye una segunda evaluación totalmente independiente.

## Evolución hacia deserción futura

Se necesita un panel de matrículas y retiros por municipio, nivel y año, con definición consistente de abandono, denominadores válidos y distinción de traslados. Los predictores deben existir antes del ciclo que se pronostica. La evaluación debe separar años completos y compararse con una línea base temporal, además de revisar errores por territorio y grupos de interés.
