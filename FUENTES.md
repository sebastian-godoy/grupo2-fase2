# Fuentes y procedencia

Fecha de consulta: 19 de noviembre de 2026, hora de Guatemala.

## Tabulados originales

Instituto Nacional de Estadística de Guatemala. Censo 2018, datos por lugar poblado con hojas nacionales, departamentales y municipales.

Catálogo: https://datos.ine.gob.gt/dataset/censo-2018-lugares-poblados

Se conservaron los Excel A1, A9, A10, A11, A12, B4 y B5. Para el análisis municipal se usaron las hojas terminadas en `_2`. El catálogo original, con nombres, licencias y enlaces, se conserva en `data/raw/censo_catalogo.json`. Las URLs exactas, tamaños y SHA-256 de los siete archivos se registran en `results/fuentes_y_huellas.json`. La licencia del conjunto de datos se identifica en el catálogo como Creative Commons Attribution.

## Transcripción nacional por edad

INE. (2019). *Principales resultados del Censo 2018*, septiembre de 2019.

URL: https://censo2018.ine.gob.gt/archivos/Principales_resultados_Censo2018.pdf

- `data/raw/censo2018_asistencia_edad_nacional.csv`: gráfico 15, página impresa 18, página 28 del PDF. Se transcribieron las etiquetas de edad, los asistentes y el porcentaje de asistencia de seis grupos mutuamente excluyentes. La suma de los asistentes coincide con el total nacional publicado, 3,916,856. Las tasas se publican con una cifra decimal; no se deducen denominadores exactos a partir de tasas redondeadas.
- `data/raw/censo2018_alfabetismo_edad_nacional.csv`: texto de educación, página impresa 13, página 23 del PDF. Se utilizan solo las categorías 15-24 y 65 y más, con alfabetismo de 94.6% y 49.1%. El analfabetismo se calcula como complemento a 100.

Los CSV son transcripciones realizadas para este proyecto y no archivos CSV publicados por el INE. El PDF oficial se inspeccionó tanto en texto como visualmente. Las cifras por edad solo se incorporan al análisis nacional, no a los predictores municipales.

## Pobreza departamental

INE. (2024). *Principales resultados de pobreza y desigualdad, ENCOVI 2023*.

URL utilizada: https://www.ine.gob.gt/sistema/uploads/2024/08/21/20240821100052iZwkJLBrcyCmachhwmugKt4pf6cK8kRg.pdf

`data/raw/encovi2023_pobreza_departamental.csv` es una transcripción de:

- Pobreza total: página impresa 31, página 41 del PDF.
- Pobreza extrema: página impresa 34, página 44 del PDF.

Se tomaron los valores de ese documento concreto, que pueden diferir en décimas de comunicados u otras versiones. No se combinaron cifras de publicaciones distintas. La tasa es departamental y no se asigna como si fuera una estimación individual de cada municipio. La pobreza se utiliza solo en una correlación exploratoria de 22 departamentos, conservando los años 2018 y 2023. No se usa para estimar una respuesta de 2018 con información posterior.

## Documentación del método

- Scikit-learn: validación por grupos y separación del conjunto de prueba. https://scikit-learn.org/stable/modules/cross_validation.html
- Scikit-learn: RandomForestRegressor. https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html
- Scikit-learn: K-means y silhouette. https://scikit-learn.org/stable/modules/clustering.html

## Material académico del grupo

- Enunciado del proyecto: requisitos para la fase 2, informe de 5 a 10 páginas sin contar apéndices, código en repositorio y exposición con 10 a 15 diapositivas.
- Fase 1 del Grupo 02: definición del problema, preguntas y fuentes del diagnóstico educativo.
