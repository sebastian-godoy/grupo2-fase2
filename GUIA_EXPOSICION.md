# Guía para la exposición de la fase 2

Presentación: 14 diapositivas. Duración objetivo: 13 a 15 minutos. Una persona debe poder explicar tanto el diagnóstico como las decisiones del modelo. La presentación editable acompaña esta entrega.

## Guion por diapositiva

1. **Brecha educativa en Guatemala.** Explicar que esta fase transforma la definición del problema en resultados calculados y un modelo evaluado. Presentar al grupo y el alcance territorial.

2. **Datos y alcance.** La unidad es el municipio: 340 observaciones de 22 departamentos. El diagnóstico educativo corresponde a 2018; la pobreza de 2023 se usa en una relación exploratoria separada. No presentar las cifras como mediciones de 2026.

3. **Preparación de los datos.** Se integraron siete cuadros oficiales. Los códigos geográficos evitaron perder municipios por diferencias en las mayúsculas de sus nombres. Se normalizaron 996 guiones de conteos a cero y se conservaron todas las observaciones. Doce controles verificaron la consistencia.

4. **Departamentos con mayor analfabetismo.** Quiché, Alta Verapaz y Huehuetenango encabezan el ranking. El indicador usa población de 7 años o más. La tasa nacional es 18.47%; los tres departamentos concentran 36.09% de las personas analfabetas.

5. **Municipios prioritarios por tasa.** San Mateo Ixtatán tiene 48.05% de analfabetismo. Para dimensionar recursos hay que considerar el volumen: San Pedro Carchá reúne 58,916 personas. El municipio con la mayor tasa no necesariamente reúne la mayor cantidad de personas.

6. **Brechas por sexo e inasistencia.** El analfabetismo afecta al 21.72% de las mujeres y al 14.96% de los hombres de 7+. La diferencia es de 6.76 puntos porcentuales. Entre quienes no asisten de 4 a 29 años, la falta de dinero y la necesidad de trabajar reúnen 40.43% de las causas declaradas.

7. **Asistencia escolar por edad.** La asistencia es 92.9% entre 7 y 12 años, 72.2% entre 13 y 15, y 42.6% entre 16 y 19. Esto permite reconocer una caída durante la adolescencia. En edades adultas también existe finalización de estudios, por lo que toda inasistencia no representa automáticamente abandono.

8. **Pobreza y brecha educativa.** La correlación entre pobreza departamental 2023 y analfabetismo 2018 es 0.805. Es positiva y fuerte, con 22 departamentos. La diferencia de años y la agregación territorial impiden atribuir causalidad o trasladarla a personas individuales.

9. **Tres perfiles municipales.** K-means sobre cinco indicadores estandarizados produjo tres perfiles, con 68, 190 y 82 municipios. El perfil de mayor rezago combina más analfabetismo y ruralidad. La separación es moderada: silhouette de 0.361. Los promedios del cuadro asignan el mismo peso a cada municipio.

10. **Diseño del modelo predictivo.** El objetivo es estimar analfabetismo municipal. Se usaron ocho características demográficas y del hogar. Se reservaron departamentos completos: 239 municipios para entrenamiento y 101 para prueba. Ningún departamento aparece en ambos conjuntos.

11. **Comparación de modelos.** Se compararon una media, Ridge, un árbol y un bosque. La selección usó exclusivamente validación por departamentos dentro del entrenamiento. El bosque obtuvo 4.08 pp de MAE frente a 4.11 de Ridge. La diferencia es pequeña y no demuestra superioridad estadística.

12. **Evaluación en departamentos reservados.** El bosque obtuvo MAE de 4.15 pp, RMSE de 5.75 pp y R² de 0.741. La media de entrenamiento obtuvo MAE de 9.80 pp. El bosque reduce el MAE en 57.61%. R² no es una medida de exactitud porcentual.

13. **Límites y uso de los resultados.** El modelo subestima el rezago de Alta Verapaz y Quiché. Es una estimación transversal de 2018. Pronosticar deserción de futuros ciclos exige matrículas y retiros de varios años, variables anteriores al ciclo y prueba temporal.

14. **Hallazgos y continuidad.** Cerrar con las brechas territoriales, por sexo y edad, y la utilidad limitada del modelo para el ejercicio académico. Para la fase 3, comunicar tasas y conteos con sus universos y fechas. Declarar el apoyo de IA en código, análisis y redacción.

## Preguntas probables del docente

**¿Por qué no se predice directamente deserción?**

Los tabulados del censo miden alfabetismo y asistencia en un momento. No registran si un estudiante abandonó entre dos fechas. El modelo de esta fase estima rezago territorial. Un pronóstico de deserción requiere una variable de abandono observada en registros de varios años.

**¿Por qué usar población de 7 años o más?**

Es el universo del cuadro A11, donde se encuentran tanto el denominador como los conteos de alfabetismo. No se mezcló con una tasa de adultos de 15+. Al comparar publicaciones siempre se debe verificar la edad mínima.

**¿Cómo obtuvieron la población de 4 a 29?**

Se tomó la población de 4+ de A9 y se restó la población de 30+ de A1. El total resultante es 8,051,902, que coincide con la publicación nacional.

**¿Los guiones eran datos faltantes?**

En las columnas de conteos utilizadas representan ausencia de casos y se normalizaron a cero. Las celdas vacías se verificaron separadamente y no se imputaron. Los controles aritméticos y el cotejo con totales publicados permiten detectar inconsistencias.

**¿Por qué la media municipal de analfabetismo difiere de la tasa nacional?**

La media simple asigna el mismo peso a todos los municipios. La tasa nacional divide todas las personas analfabetas entre toda la población de 7+. Un municipio pequeño y otro grande no pesan lo mismo en esa tasa.

**¿La correlación de pobreza prueba que la pobreza causa analfabetismo?**

No. El cruce es territorial, compara años diferentes y no controla factores alternativos. Describe una asociación. No demuestra causalidad ni permite afirmar que cada persona pobre tiene determinado resultado educativo.

**¿Por qué no se usa pobreza de 2023 para estimar analfabetismo de 2018?**

Es información posterior al resultado. Se conservaron los años y se limitó ese dato a una comparación exploratoria departamental. El modelo usa características del propio Censo 2018.

**¿Por qué reservar departamentos completos?**

Para evaluar el modelo en territorios distintos de aquellos usados para entrenar. Una partición aleatoria municipal podría colocar municipios muy similares del mismo departamento en ambos conjuntos y dar una impresión demasiado favorable. La separación no elimina toda dependencia entre territorios vecinos.

**¿Cómo evitaron fuga de información?**

Se excluyeron los componentes del objetivo y las variables casi equivalentes de escolaridad. La estandarización de Ridge se ajustó dentro del pipeline. La selección de hiperparámetros usó solamente el entrenamiento, con grupos por departamento. La prueba final se reservó para evaluar.

**¿Por qué ganó el bosque si Ridge fue casi igual?**

El criterio establecido fue el menor MAE medio de validación del entrenamiento. El bosque quedó ligeramente por delante y captura relaciones no lineales. La diferencia de 0.04 pp es pequeña; no se concluye superioridad estadística y Ridge sigue siendo una opción razonable.

**¿Qué significa MAE de 4.15 pp?**

En promedio, la distancia absoluta entre la tasa estimada y la observada es de 4.15 puntos porcentuales en los municipios de prueba. No significa 95.85% de exactitud. Algunos errores son mayores, especialmente en ciertos departamentos.

**¿Qué significa R² de 0.741?**

Compara la suma de errores cuadrados con la variación de las tasas respecto a su media en prueba. No mide el porcentaje de municipios correctamente clasificados, porque este es un modelo de regresión.

**¿Cómo interpretan el uso de leña como predictor importante?**

Funciona como una característica contextual asociada con el rezago. No prueba que la leña cause analfabetismo. Los predictores están correlacionados y su importancia puede repartirse entre ellos.

**¿Para qué sirve el modelo si ya están todas las tasas observadas?**

Permite practicar y evaluar estimación territorial, comparar métodos y estudiar qué errores produce. El diagnóstico utiliza primero las tasas observadas. La utilidad de un pronóstico real exigiría datos de otros años y validación temporal.

**¿El modelo permite asignar recursos automáticamente?**

Su desempeño es desigual y subestima territorios de alto rezago. La priorización debe considerar tasas observadas, número de personas y revisión local, además de actualizar las fuentes.

**¿Qué falta para la entrega del código?**

Publicar el contenido del paquete en un repositorio accesible al docente e insertar su URL real en el informe. Los datos, código, resultados y documentación ya están estructurados para ello.

## Entrega académica

El informe tiene diez páginas de cuerpo principal más cinco apéndices. La presentación tiene catorce diapositivas. Antes del envío, el grupo debe revisar su contenido, incorporar la URL real del repositorio y comprobar que puede explicar los resultados. El enunciado indica que el docente puede seleccionar a quien expone.
