# Grupo 02 - Fase 3: brecha educativa en Guatemala

Este proyecto integra datos oficiales del INE, calcula indicadores educativos municipales, explora relaciones territoriales y evalúa un modelo de regresión. Los resultados corresponden al **Censo 2018**. La pobreza departamental de **ENCOVI 2023** se utiliza únicamente en una comparación exploratoria.

## Contenido

- `src/analisis.py`: código íntegro de adquisición, limpieza, integración, análisis, agrupación y modelado.
- `src/predecir.py`: aplicación del modelo guardado a una tabla de predictores.
- `notebooks/01_revision_resultados.ipynb`: notebook ejecutado con tablas y gráficas de revisión.
- `data/raw/`: siete Excel originales del INE, catálogo y transcripciones documentadas.
- `data/processed/`: matrices municipal y departamental e indicadores nacionales por edad.
- `results/`: controles, correlaciones, perfiles, métricas, particiones y predicciones.
- `results/figures/`: seis gráficas PNG listas para reutilizar.
- `models/modelo_evaluado.joblib`: bosque aleatorio de la evaluación, entrenado con 239 municipios.
- `MODEL_CARD.md`: alcance, evaluación y límites del modelo.
- `GUIA_EXPOSICION.md`: guion de exposición y respuestas a preguntas del docente.
- `FUENTES.md`: fuentes y descripción de las transcripciones.

## Reproducir el análisis

Se utilizó Python 3.12. Las versiones precisas de la ejecución constan en `results/versiones_entorno.json`.

Desde la carpeta raíz del proyecto:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/analisis.py
```

En Windows, sustituir la activación por `.venv\Scripts\activate`.

Los siete Excel se incluyen para permitir la ejecución sin red. Si falta alguno, el programa lo descarga desde la URL del catálogo original conservado. Los CSV transcritos son entradas documentadas y se incluyen; no requieren una descarga adicional. El programa regenera resultados con la semilla 42 y verifica claves, rangos y totales. Los archivos originales no se modifican.

Para ver el notebook:

```bash
jupyter notebook notebooks/01_revision_resultados.ipynb
```

El notebook muestra la ejecución de `src/analisis.py` y sus resultados. Si las salidas ya están disponibles, las lee sin volver a entrenar. Se puede reproducir todo ejecutando previamente el comando del análisis.

## Datos y unidades

La matriz contiene una fila por municipio y 340 observaciones, no una fila por persona. Los agregados nacionales y departamentales usan **sumas de numeradores y denominadores**. Los promedios de perfiles y las estadísticas municipales asignan el mismo peso a cada municipio, salvo que el nombre indique ponderación.

Los códigos oficiales numéricos se conservan como claves. `codigo_municipio_ine` ofrece la representación con cuatro dígitos. Para preservar ceros iniciales en pandas:

```python
municipios = pd.read_csv(
    "data/processed/municipios_con_perfiles.csv",
    dtype={"codigo_municipio_ine": "string"}
)
```

La categoría sin red eléctrica significa alumbrado distinto de red eléctrica e incluye fuentes como paneles. La razón población/hogares incluye población fuera de hogares particulares y no es el tamaño medio exacto de los hogares. La inasistencia de 4 a 29 años incluye personas que terminaron estudios y no es una tasa de deserción.

## Modelo y selección

La variable objetivo es la tasa municipal de analfabetismo en población de 7 años o más, medida en puntos porcentuales. Se usan ocho predictores del mismo censo. No se incorporan los componentes de la respuesta, el nivel educativo ni la pobreza de 2023.

La partición reserva **departamentos completos**: 239 municipios de 16 departamentos para entrenamiento y 101 municipios de otros seis para prueba. La validación cruzada del entrenamiento agrupa por departamento en cinco pliegues. El ganador se elige exclusivamente por MAE medio de esa validación.

El bosque obtuvo MAE de prueba de 4.1524 pp, RMSE de 5.7536 pp y R² de 0.7411. El MAE de la media de entrenamiento fue 9.7958 pp. Las cifras redondeadas del informe proceden de `results/evaluacion_modelo.json`.

La diferencia de validación entre bosque y Ridge es pequeña. La prueba muestra subestimación en Alta Verapaz y Quiché. La separación geográfica reduce la transferencia de patrones dentro del mismo departamento, pero no elimina toda dependencia espacial entre territorios vecinos.

## Aplicar el modelo conservado

```bash
python src/predecir.py \
  --entrada data/processed/municipios_con_perfiles.csv \
  --salida results/estimaciones_con_modelo_guardado.csv
```

Esto genera estimaciones del patrón transversal de 2018. Aplicar el modelo a sus datos de entrenamiento produce valores ajustados, no una evaluación independiente. La evaluación válida y separada está en `results/predicciones_prueba.csv`. El archivo `estimaciones_cruzadas_340.csv` constituye un producto exploratorio adicional con hiperparámetros ya seleccionados y no sustituye esa prueba final.

## Cómo utilizar el repositorio

Este repositorio contiene el código y los datos necesarios para reproducir el análisis de la brecha educativa en Guatemala.

**Descarga con Git:**

```bash
git clone URL_DEL_REPOSITORIO proyecto-brecha-educativa
cd proyecto-brecha-educativa
```

Se debe reemplazar `URL_DEL_REPOSITORIO` por la dirección HTTPS o SSH del repositorio publicado.

**Descarga sin Git:** desde la página del repositorio en GitHub o GitLab, seleccionar la opción para descargar el código como archivo ZIP, descomprimirlo y abrir la carpeta del proyecto.

**Uso:** con Python 3.12, seguir los pasos de [Reproducir el análisis](#reproducir-el-análisis) para instalar las dependencias y generar los resultados. Para consultar las tablas y gráficas, abrir el notebook indicado en esa sección. Para generar estimaciones a partir del modelo guardado, consultar [Aplicar el modelo conservado](#aplicar-el-modelo-conservado).

## Uso de inteligencia artificial

Se utilizó ChatGPT como apoyo en la construcción y revisión de scripts de Python para preparar datos, calcular indicadores y evaluar modelos, así como en la organización de fuentes, visualizaciones y documentación. Los datos proceden del INE y las métricas se obtienen del procesamiento reproducible incluido en el repositorio. La verificación, interpretación y presentación de los resultados corresponden al equipo.
