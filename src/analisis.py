"""Fase 2, grupo 02: preparación, exploración y predicción territorial.

Ejecución desde la raíz del proyecto: python src/analisis.py
Los resultados usan observaciones oficiales; no se generan datos simulados.
"""
from __future__ import annotations

import hashlib
import json
import platform
import unicodedata
import urllib.request
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
import pandas as pd
import scipy
import sklearn
from scipy.stats import pearsonr, spearmanr
from sklearn.base import clone
from sklearn.cluster import KMeans
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, silhouette_score
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor
from sklearn.utils import Bunch

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
SEED = 42
for folder in [RAW, PROCESSED, RESULTS, FIGURES, ROOT / "models"]:
    folder.mkdir(parents=True, exist_ok=True)

AGE_COLS = [f"edad_{start}_{start+4}" for start in range(0, 100, 5)] + ["edad_100_mas"]
KEYS = ["codigo_departamento", "departamento", "codigo_municipio", "municipio"]
TABLE_COLS = {
    "A1": ["poblacion", "hombres", "mujeres"] + AGE_COLS + ["urbana", "rural"],
    "A9": ["poblacion_4_mas", "sin_nivel", "preprimaria", "primaria_1_3", "primaria_4_5", "primaria_6", "basico", "diversificado", "licenciatura", "posgrado"],
    "A10": ["inasistentes_4_29", "causa_dinero", "causa_trabajo", "causa_sin_centro", "causa_padres_pareja", "causa_hogar", "causa_no_quiere", "causa_termino", "causa_otra", "causa_no_declarada"],
    "A11": ["poblacion_7_mas", "hombres_7_mas", "mujeres_7_mas", "alfabetos_hombres", "alfabetas_mujeres", "asiste_7_mas", "no_asiste_7_mas", "estudia_mismo_mun", "estudia_otro_mun", "estudia_otro_pais", "estudia_no_declarado"],
    "A12": ["poblacion_7_mas_A12", "celular_usa", "celular_no_usa", "celular_no_declarado", "computadora_usa", "computadora_no_usa", "computadora_no_declarado", "internet_usa", "internet_no_usa", "internet_no_declarado", "usa_las_tres", "usa_cel_comp", "usa_cel_internet", "usa_comp_internet"],
    "B4": ["hogares", "hogares_red_electrica", "hogares_panel", "hogares_gas_luz", "hogares_candela", "hogares_otro_luz", "cocina_propano", "cocina_lena", "cocina_electricidad", "cocina_carbon", "cocina_gas", "cocina_otra", "no_cocina", "cuarto_cocina_si", "cuarto_cocina_no"],
    "B5": ["hogares_B5", "hogares_radio", "hogares_tv", "hogares_computadora", "hogares_cable", "hogares_internet", "hogares_estufa", "hogares_refrigerador", "hogares_lavadora", "hogares_tanque", "hogares_agua_caliente", "hogares_temazcal", "hogares_moto", "hogares_carro"],
}
FEATURES = ["rural_pct", "edad_0_14_pct", "edad_65_mas_pct", "mujeres_pct", "sin_red_electrica_pct", "hogares_sin_internet_pct", "cocina_lena_pct", "personas_por_hogar"]
TARGET = "analfabetismo_7_mas_pct"
PLOT_LABELS = {
    "rural_pct": "Población rural (%)",
    "edad_0_14_pct": "Población de 0 a 14 años (%)",
    "edad_65_mas_pct": "Población de 65 años o más (%)",
    "mujeres_pct": "Mujeres en la población (%)",
    "sin_red_electrica_pct": "Hogares sin red eléctrica (%)",
    "hogares_sin_internet_pct": "Hogares sin internet (%)",
    "cocina_lena_pct": "Hogares que cocinan con leña (%)",
    "personas_por_hogar": "Población / hogares",
    TARGET: "Analfabetismo, 7 años o más (%)",
    "sin_nivel_4_mas_pct": "Sin nivel educativo, 4 años o más (%)",
    "inasistencia_4_29_pct": "Inasistencia, 4 a 29 años (%)",
}


def save_json(obj, path):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=lambda x: x.item() if hasattr(x, "item") else str(x)), encoding="utf-8")


def download_missing():
    catalog = RAW / "censo_catalogo.json"
    if not catalog.exists():
        with urllib.request.urlopen("https://datos.ine.gob.gt/api/3/action/package_show?id=censo-2018-lugares-poblados", timeout=60) as response:
            package = json.load(response)["result"]
        save_json(package, catalog)
    package = json.loads(catalog.read_text(encoding="utf-8"))
    manifest = []
    for code in TABLE_COLS:
        resource = next(r for r in package["resources"] if r["name"].startswith(f"Cuadro {code} -"))
        path = RAW / f"censo2018_{code}.xlsx"
        if not path.exists():
            with urllib.request.urlopen(resource["url"], timeout=120) as response:
                path.write_bytes(response.read())
        manifest.append({"archivo": str(path.relative_to(ROOT)), "titulo": resource["name"], "url": resource["url"], "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size, "hoja": f"{code}_2", "anio_observacion": 2018})
    save_json(manifest, RESULTS / "fuentes_y_huellas.json")


def read_table(code):
    wb = openpyxl.load_workbook(RAW / f"censo2018_{code}.xlsx", read_only=True, data_only=True)
    names = KEYS + TABLE_COLS[code]
    rows = []
    zero_symbols = 0
    for row in wb[f"{code}_2"].values:
        if not isinstance(row[0], (int, float)) or not isinstance(row[2], (int, float)):
            continue
        values = list(row[:len(names)])
        values[1] = unicodedata.normalize("NFC", str(values[1]).strip())
        values[3] = unicodedata.normalize("NFC", str(values[3]).strip())
        for j in range(4, len(values)):
            # En estos cuadros el guion representa ausencia de casos.
            # Una celda vacía, en cambio, provoca un error y nunca se vuelve cero.
            # Una variable local permite comprobar el tipo antes de usar strip.
            # El analizador no puede conservar esa garantía sobre values[j].
            value = values[j]
            if isinstance(value, str) and value.strip() == "-":
                values[j] = 0
                zero_symbols += 1
            if value is None:
                raise ValueError(f"Celda vacía en {code}, municipio {values[2]}, {names[j]}")
        rows.append(values)
    wb.close()
    data = pd.DataFrame(rows, columns=names)
    for col in ["codigo_departamento", "codigo_municipio"] + TABLE_COLS[code]:
        data[col] = pd.to_numeric(data[col], errors="raise").astype("int64")
    assert len(data) == 340
    assert data.codigo_municipio.is_unique
    assert data["codigo_departamento"].nunique() == 22
    assert (data[TABLE_COLS[code]] >= 0).all().all()
    return data, {"tabla": code, "filas_municipales": len(data), "duplicados_clave": int(data.codigo_municipio.duplicated().sum()), "nulos": int(data.isna().sum().sum()), "guiones_convertidos_a_cero": zero_symbols}


def indicators(df):
    d = df.copy()
    d["analfabetas_hombres"] = d.hombres_7_mas - d.alfabetos_hombres
    d["analfabetas_mujeres"] = d.mujeres_7_mas - d.alfabetas_mujeres
    d["analfabetas"] = d.analfabetas_hombres + d.analfabetas_mujeres
    d[TARGET] = 100 * d.analfabetas / d.poblacion_7_mas
    d["analfabetismo_hombres_pct"] = 100 * d.analfabetas_hombres / d.hombres_7_mas
    d["analfabetismo_mujeres_pct"] = 100 * d.analfabetas_mujeres / d.mujeres_7_mas
    d["brecha_mujeres_hombres_pp"] = d.analfabetismo_mujeres_pct - d.analfabetismo_hombres_pct
    # A9 proporciona población 4+. Restar la población de 30+ de A1 obtiene 4-29.
    d["poblacion_4_29"] = d.poblacion_4_mas - d[AGE_COLS[6:]].sum(axis=1)
    d["inasistencia_4_29_pct"] = 100 * d.inasistentes_4_29 / d.poblacion_4_29
    d["sin_nivel_4_mas_pct"] = 100 * d.sin_nivel / d.poblacion_4_mas
    d["rural_pct"] = 100 * d.rural / d.poblacion
    d["edad_0_14_pct"] = 100 * d[AGE_COLS[:3]].sum(axis=1) / d.poblacion
    d["edad_65_mas_pct"] = 100 * d[AGE_COLS[13:]].sum(axis=1) / d.poblacion
    d["mujeres_pct"] = 100 * d.mujeres / d.poblacion
    d["sin_red_electrica_pct"] = 100 * (d.hogares - d.hogares_red_electrica) / d.hogares
    d["hogares_sin_internet_pct"] = 100 * (d.hogares - d.hogares_internet) / d.hogares
    d["cocina_lena_pct"] = 100 * d.cocina_lena / d.hogares
    # Es una razón agregada. No equivale al tamaño medio de hogares particulares.
    d["personas_por_hogar"] = d.poblacion / d.hogares
    for col in [TARGET, "inasistencia_4_29_pct", "sin_nivel_4_mas_pct"] + FEATURES[:-1]:
        assert d[col].between(0, 100).all(), col
    return d


def prepare():
    download_missing()
    frames, audit = {}, []
    for code in TABLE_COLS:
        frames[code], record = read_table(code)
        audit.append(record)
    joined = frames["A1"]
    aliases = []
    for code in list(TABLE_COLS)[1:]:
        assert set(joined.codigo_municipio) == set(frames[code].codigo_municipio)
        names = joined[KEYS].merge(frames[code][KEYS], on=["codigo_departamento", "codigo_municipio"], validate="one_to_one", suffixes=("_A1", "_fuente"))
        for row in names.to_dict("records"):
            for label in ["departamento", "municipio"]:
                original, other = row[f"{label}_A1"], row[f"{label}_fuente"]
                assert original.casefold() == other.casefold(), (code, row)
                if original != other:
                    aliases.append({"tabla": code, "codigo_municipio": row["codigo_municipio"], "campo": label, "nombre_A1": original, "nombre_fuente": other})
        # La llave es el código oficial. A1 fija el nombre canónico.
        joined = joined.merge(frames[code].drop(columns=["departamento", "municipio"]), on=["codigo_departamento", "codigo_municipio"], how="inner", validate="one_to_one")
        assert len(joined) == 340, f"Pérdida por códigos en {code}"
    controls = {
        "sexo_total": joined.hombres + joined.mujeres == joined.poblacion,
        "edades_total": joined[AGE_COLS].sum(axis=1) == joined.poblacion,
        "area_total": joined.urbana + joined.rural == joined.poblacion,
        "sexo_7_mas": joined.hombres_7_mas + joined.mujeres_7_mas == joined.poblacion_7_mas,
        "asistencia_total": joined.asiste_7_mas + joined.no_asiste_7_mas == joined.poblacion_7_mas,
        "causas_total": joined[[c for c in TABLE_COLS["A10"] if c.startswith("causa_")]].sum(axis=1) == joined.inasistentes_4_29,
        "niveles_total": joined[TABLE_COLS["A9"][1:]].sum(axis=1) == joined.poblacion_4_mas,
        "hogares_consistentes": joined.hogares == joined.hogares_B5,
        "poblacion_7_consistente": joined.poblacion_7_mas == joined.poblacion_7_mas_A12,
        "alumbrado_total": joined[TABLE_COLS["B4"][1:6]].sum(axis=1) == joined.hogares,
        "alfabetos_en_rango_h": joined.alfabetos_hombres <= joined.hombres_7_mas,
        "alfabetos_en_rango_m": joined.alfabetas_mujeres <= joined.mujeres_7_mas,
    }
    check_results = {k: int((~v).sum()) for k, v in controls.items()}
    assert not any(check_results.values()), check_results
    data = indicators(joined)
    count_cols = [c for c in joined if c not in KEYS]
    dep = joined.groupby(["codigo_departamento", "departamento"], as_index=False)[count_cols].sum()
    dep = indicators(dep)
    nat = indicators(pd.DataFrame([joined[count_cols].sum()])).iloc[0].to_dict()
    # Comprobación independiente frente al total nacional publicado en A11_1.
    wb = openpyxl.load_workbook(RAW / "censo2018_A11.xlsx", read_only=True, data_only=True)
    national_row = next(r for r in wb["A11_1"].values if len(r) > 1 and r[1] == "Total nacional")
    for col, index in [("poblacion_7_mas", 2), ("alfabetos_hombres", 5), ("alfabetas_mujeres", 6), ("asiste_7_mas", 7), ("no_asiste_7_mas", 8)]:
        national_value = national_row[index]
        if isinstance(national_value, bool) or not isinstance(national_value, (int, float)):
            raise ValueError(f"Total nacional no numérico en A11: {col} = {national_value!r}")
        assert int(nat[col]) == int(national_value), (col, nat[col], national_value)
    wb.close()
    data["codigo_municipio_ine"] = data.codigo_municipio.map(lambda x: f"{x:04d}")
    data.to_csv(PROCESSED / "municipios_2018.csv", index=False, encoding="utf-8-sig")
    dep.to_csv(PROCESSED / "departamentos_2018.csv", index=False, encoding="utf-8-sig")
    save_json({"tablas": audit, "variaciones_mayusculas": aliases, "controles_incidencias": check_results, "municipios_finales": len(data), "departamentos_finales": len(dep), "filas_excluidas": 0, "imputaciones": 0, "fuera_de_rango_excluidos": 0, "comprobacion_total_nacional_A11": "coincide"}, RESULTS / "calidad_datos.json")
    save_json(nat, RESULTS / "indicadores_nacionales.json")
    return data, dep, nat


def metrics(y, pred):
    return {"MAE_pp": mean_absolute_error(y, pred), "RMSE_pp": np.sqrt(mean_squared_error(y, pred)), "R2": r2_score(y, pred)}


def modelling(data):
    x, y, groups = data[FEATURES], data[TARGET], data.codigo_departamento
    split = GroupShuffleSplit(n_splits=1, test_size=0.23, random_state=SEED)
    train, test = next(split.split(x, y, groups))
    assert set(groups.iloc[train]).isdisjoint(set(groups.iloc[test]))
    cv = GroupKFold(n_splits=5)
    candidates = {
        "Media de entrenamiento": (DummyRegressor(strategy="mean"), {}),
        "Regresión Ridge": (Pipeline([("escala", StandardScaler()), ("modelo", Ridge())]), {"modelo__alpha": [0.1, 1, 10, 100]}),
        "Árbol de regresión": (DecisionTreeRegressor(random_state=SEED), {"max_depth": [3, 5, None], "min_samples_leaf": [8, 15]}),
        "Bosque aleatorio": (RandomForestRegressor(n_estimators=300, random_state=SEED, n_jobs=1), {"max_depth": [6, None], "min_samples_leaf": [3, 8], "max_features": [0.7, 1.0]}),
    }
    fitted = {}
    cv_rows = []
    for name, (estimator, grid) in candidates.items():
        search = GridSearchCV(estimator, grid, scoring="neg_mean_absolute_error", cv=cv, n_jobs=1, refit=True, return_train_score=True)
        search.fit(x.iloc[train], y.iloc[train], groups=groups.iloc[train])
        best = search.best_index_
        row = {"modelo": name, "MAE_CV_pp": -search.best_score_, "desv_CV_pp": search.cv_results_["std_test_score"][best], "parametros": search.best_params_}
        cv_rows.append(row)
        fitted[name] = search.best_estimator_
        print(name, row, flush=True)
    winner = min(cv_rows, key=lambda row: row["MAE_CV_pp"])["modelo"]
    # Selección solo con CV del entrenamiento. El conjunto final no participa.
    model = fitted[winner]
    pred = model.predict(x.iloc[test])
    baseline_pred = fitted["Media de entrenamiento"].predict(x.iloc[test])
    selected_metrics = metrics(y.iloc[test], pred)
    selected_metrics["MAE_ponderado_poblacion_pp"] = float(np.average(np.abs(y.iloc[test] - pred), weights=data.poblacion_7_mas.iloc[test]))
    pred_df = data.iloc[test][KEYS + [TARGET, "poblacion_7_mas", "rural_pct"]].copy()
    pred_df["prediccion_pct"] = pred
    pred_df["error_pp"] = pred_df.prediccion_pct - pred_df[TARGET]
    pred_df["error_absoluto_pp"] = pred_df.error_pp.abs()
    pred_df.to_csv(RESULTS / "predicciones_prueba.csv", index=False, encoding="utf-8-sig")
    department_errors = pred_df.groupby("departamento").agg(municipios=(TARGET, "size"), MAE_pp=("error_absoluto_pp", "mean"), sesgo_pp=("error_pp", "mean"))
    department_errors.to_csv(RESULTS / "errores_departamentos_prueba.csv", encoding="utf-8-sig")
    rural_errors = pred_df.assign(grupo_ruralidad=np.where(pred_df.rural_pct >= 50, "Rural >= 50%", "Rural < 50%")).groupby("grupo_ruralidad").agg(municipios=(TARGET, "size"), MAE_pp=("error_absoluto_pp", "mean"), sesgo_pp=("error_pp", "mean"))
    rural_errors.to_csv(RESULTS / "errores_ruralidad_prueba.csv", encoding="utf-8-sig")
    importance = permutation_importance(model, x.iloc[test], y.iloc[test], scoring="neg_mean_absolute_error", n_repeats=20, random_state=SEED, n_jobs=1)
    # Una única métrica devuelve Bunch. Varias métricas devolverían un dict.
    if not isinstance(importance, Bunch):
        raise TypeError("Se esperaba una única métrica en permutation_importance.")
    pd.DataFrame({"variable": FEATURES, "incremento_MAE_pp": importance["importances_mean"], "desv_pp": importance["importances_std"]}).sort_values("incremento_MAE_pp", ascending=False).to_csv(RESULTS / "importancia_permutacion.csv", index=False)
    # Bootstrap por departamento: intervalo descriptivo y sensible a solo 6 grupos.
    rng = np.random.default_rng(SEED)
    held_groups = pred_df.codigo_departamento.unique()
    boot = []
    for _ in range(2000):
        sampled = rng.choice(held_groups, size=len(held_groups), replace=True)
        errors = np.concatenate([pred_df.loc[pred_df.codigo_departamento == g, "error_absoluto_pp"].to_numpy() for g in sampled])
        boot.append(errors.mean())
    evaluation = {
        "seleccionado": winner,
        "criterio_seleccion": "menor MAE medio en validación cruzada de 5 grupos departamentales del entrenamiento",
        "variables": FEATURES,
        "variable_objetivo": TARGET,
        "semilla": SEED,
        "municipios_entrenamiento": len(train), "municipios_prueba": len(test),
        "departamentos_entrenamiento": sorted(data.departamento.iloc[train].unique().tolist()),
        "departamentos_prueba": sorted(data.departamento.iloc[test].unique().tolist()),
        "parametros_ganador": next(r["parametros"] for r in cv_rows if r["modelo"] == winner),
        "validacion_cruzada": cv_rows,
        "prueba_modelo": selected_metrics,
        "prueba_media": metrics(y.iloc[test], baseline_pred),
        "entrenamiento_modelo": metrics(y.iloc[train], model.predict(x.iloc[train])),
        "reduccion_MAE_frente_media_pct": 100 * (1 - selected_metrics["MAE_pp"] / mean_absolute_error(y.iloc[test], baseline_pred)),
        "bootstrap_MAE_95_pp": np.quantile(boot, [0.025, 0.975]).tolist(),
        "bootstrap_grupos": len(held_groups),
    }
    save_json(evaluation, RESULTS / "evaluacion_modelo.json")
    pd.DataFrame(cv_rows).to_csv(RESULTS / "comparacion_modelos_CV.csv", index=False)
    memberships = data[KEYS].copy()
    memberships["conjunto"] = np.where(np.isin(np.arange(len(data)), test), "prueba", "entrenamiento")
    memberships.to_csv(RESULTS / "particion_geografica.csv", index=False, encoding="utf-8-sig")
    # Se conserva el modelo de evaluación sin reajustarlo con el conjunto de prueba.
    joblib.dump({"modelo": model, "variables": FEATURES, "objetivo": TARGET, "semilla": SEED, "alcance": "estimación transversal municipal, Censo 2018"}, ROOT / "models/modelo_evaluado.joblib")
    # Estimaciones fuera de muestra para cada municipio, sin entrenar en su departamento.
    oof = np.full(len(data), np.nan)
    for tr, va in GroupKFold(n_splits=5).split(x, y, groups):
        fitted_oof = clone(model).fit(x.iloc[tr], y.iloc[tr])
        oof[va] = fitted_oof.predict(x.iloc[va])
    data[KEYS + [TARGET]].assign(estimacion_cruzada_pct=oof).to_csv(RESULTS / "estimaciones_cruzadas_340.csv", index=False, encoding="utf-8-sig")
    evaluation["nota_estimaciones_340"] = "Producto exploratorio con hiperparámetros ya seleccionados. No sustituye la evaluación final independiente."
    save_json(evaluation, RESULTS / "evaluacion_modelo.json")
    return evaluation, pred_df


def exploration(data, dep):
    attendance_age = pd.read_csv(RAW / "censo2018_asistencia_edad_nacional.csv")
    attendance_age["inasistencia_pct"] = (100 - attendance_age.asistencia_pct).round(1)
    assert int(attendance_age.asistentes.sum()) == 3916856
    attendance_age.to_csv(PROCESSED / "asistencia_edad_nacional_2018.csv", index=False, encoding="utf-8-sig")
    literacy_age = pd.read_csv(RAW / "censo2018_alfabetismo_edad_nacional.csv")
    literacy_age["analfabetismo_pct"] = (100 - literacy_age.alfabetismo_pct).round(1)
    literacy_age.to_csv(PROCESSED / "alfabetismo_edad_nacional_2018.csv", index=False, encoding="utf-8-sig")
    poverty = pd.read_csv(RAW / "encovi2023_pobreza_departamental.csv")
    joined = dep.merge(poverty, on=["codigo_departamento", "departamento"], validate="one_to_one")
    assert len(joined) == 22
    joined.to_csv(PROCESSED / "departamentos_censo2018_encovi2023.csv", index=False, encoding="utf-8-sig")
    correlations = []
    for name, frame, a, b in [
        ("Pobreza 2023 y analfabetismo 2018", joined, "pobreza_total_2023_pct", TARGET),
        ("Ruralidad y analfabetismo 2018", data, "rural_pct", TARGET),
        ("Hogares sin internet y analfabetismo 2018", data, "hogares_sin_internet_pct", TARGET),
        ("Sin red eléctrica y analfabetismo 2018", data, "sin_red_electrica_pct", TARGET),
        ("Sin nivel educativo e inasistencia 2018", data, "sin_nivel_4_mas_pct", "inasistencia_4_29_pct"),
    ]:
        # Ambos resultados pueden desempaquetarse como (estadístico, valor p).
        # Así se evita depender del tipado de sus atributos dinámicos.
        pearson_r, pearson_p = pearsonr(frame[a].to_numpy(dtype=float), frame[b].to_numpy(dtype=float))
        spearman_rho, spearman_p = spearmanr(frame[a].to_numpy(dtype=float), frame[b].to_numpy(dtype=float))
        correlations.append({"relacion": name, "n": len(frame), "Pearson_r": pearson_r, "p_Pearson_convencional": pearson_p, "Spearman_rho": spearman_rho, "p_Spearman_convencional": spearman_p})
    pd.DataFrame(correlations).to_csv(RESULTS / "correlaciones.csv", index=False, encoding="utf-8-sig")
    # Los p convencionales se conservan como diagnóstico, sin inferencia causal o espacial.
    profile_vars = [TARGET, "inasistencia_4_29_pct", "rural_pct", "sin_red_electrica_pct", "hogares_sin_internet_pct"]
    scaled = StandardScaler().fit_transform(data[profile_vars])
    models, silhouette = {}, []
    for k in range(2, 6):
        # n_init admite enteros; set_params evita que el analizador lo infiera
        # solo como str a partir del valor predeterminado "auto".
        model = KMeans(n_clusters=k, random_state=SEED).set_params(n_init=30).fit(scaled)
        models[k] = model
        silhouette.append({"k": k, "silhouette": silhouette_score(scaled, model.labels_)})
    k = max(silhouette, key=lambda row: row["silhouette"])["k"]
    data["grupo_original"] = models[k].labels_
    order = data.groupby("grupo_original")[TARGET].mean().sort_values().index
    remap = {old: new + 1 for new, old in enumerate(order)}
    data["perfil"] = data.grupo_original.map(remap)
    profiles = data.groupby("perfil")[profile_vars].mean()
    profiles["municipios"] = data.groupby("perfil").size()
    profiles["poblacion"] = data.groupby("perfil").poblacion.sum()
    profiles["analfabetismo_ponderado_pct"] = 100 * data.groupby("perfil").analfabetas.sum() / data.groupby("perfil").poblacion_7_mas.sum()
    data.to_csv(PROCESSED / "municipios_con_perfiles.csv", index=False, encoding="utf-8-sig")
    profiles.to_csv(RESULTS / "perfiles_municipales.csv", encoding="utf-8-sig")
    pd.DataFrame(silhouette).to_csv(RESULTS / "seleccion_grupos.csv", index=False)
    data.sort_values(TARGET, ascending=False).to_csv(RESULTS / "ranking_municipal_analfabetismo.csv", index=False, encoding="utf-8-sig")
    data.sort_values("analfabetas", ascending=False).to_csv(RESULTS / "ranking_municipal_volumen.csv", index=False, encoding="utf-8-sig")
    cols = [TARGET, "inasistencia_4_29_pct", "sin_nivel_4_mas_pct", "rural_pct", "hogares_sin_internet_pct"]
    data[cols].describe(percentiles=[.25,.5,.75]).T.to_csv(RESULTS / "estadisticas_municipales.csv", encoding="utf-8-sig")
    return joined, profiles, correlations


def charts(data, dep, nat, joined, profiles, pred):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "axes.titleweight": "bold", "savefig.dpi": 190, "figure.facecolor": "white"})
    teal, orange, navy = "#168787", "#d87b3d", "#18354d"
    def finish(fig, name):
        fig.tight_layout()
        fig.savefig(FIGURES / f"{name}.png", bbox_inches="tight")
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.2,4.7))
    d = dep.sort_values(TARGET)
    ax.barh(d.departamento, d[TARGET], color=teal)
    ax.axvline(nat[TARGET], color=orange, linestyle="--", label=f"Nacional: {nat[TARGET]:.2f}%")
    ax.set(xlabel="Analfabetismo en población de 7 años o más (%)", xlim=(0,float(d[TARGET].max())+6))
    for i, value in enumerate(d[TARGET]): ax.text(value+.4, i, f"{value:.1f}", va="center", fontsize=8)
    ax.tick_params(axis="y", length=0, labelsize=8)
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    finish(fig,"01_departamentos")
    fig, ax = plt.subplots(figsize=(7.2,3.1))
    top=data.nlargest(10,TARGET).sort_values(TARGET)
    labels = top.municipio + " (" + top.departamento + ")"
    ax.barh(labels, top[TARGET], color=teal)
    for i, value in enumerate(top[TARGET]):ax.text(value+.3,i,f"{value:.1f}%",va="center",fontsize=9)
    ax.set(xlabel="Analfabetismo, 7 años o más (%)", xlim=(0,float(top[TARGET].max())+7))
    ax.tick_params(axis="y",length=0,labelsize=8)
    finish(fig,"02_municipios")
    fig,ax=plt.subplots(figsize=(7.2,3.0))
    causes=[c for c in TABLE_COLS["A10"] if c.startswith("causa_")]
    labels=["Falta de dinero","Tiene que trabajar","Sin establecimiento","Padres o pareja","Quehaceres del hogar","No quiere asistir","Terminó estudios","Otra causa","No declarada"]
    values=pd.Series({label:nat[col]/nat["inasistentes_4_29"]*100 for label,col in zip(labels,causes)}).sort_values()
    cause_labels = values.index.astype(str).tolist()
    cause_values = values.to_numpy(dtype=float)
    ax.barh(cause_labels,cause_values,color=[orange if label=="No declarada" else teal for label in cause_labels])
    for i,v in enumerate(cause_values):ax.text(float(v)+.2,i,f"{v:.1f}%",va="center",fontsize=9)
    ax.set(xlabel="Porcentaje entre quienes no asisten, de 4 a 29 años",xlim=(0,float(cause_values.max())+5))
    ax.tick_params(axis="y",length=0)
    finish(fig,"03_causas")
    fig,ax=plt.subplots(figsize=(7.2,3.3))
    ax.scatter(joined.pobreza_total_2023_pct,joined[TARGET],s=48,c=teal,alpha=.85)
    for name in ["Alta Verapaz","Quiché","Huehuetenango","Guatemala","Sacatepéquez","Chiquimula"]:
        row=joined.loc[joined.departamento==name].iloc[0]
        ax.annotate(name,(row.pobreza_total_2023_pct,row[TARGET]),xytext=(4,5),textcoords="offset points",fontsize=8)
    fit=np.polyfit(joined.pobreza_total_2023_pct,joined[TARGET],1)
    xx=np.linspace(joined.pobreza_total_2023_pct.min(),joined.pobreza_total_2023_pct.max(),100)
    ax.plot(xx,np.polyval(fit,xx),color=orange,linewidth=1,linestyle="--")
    ax.set(xlabel="Pobreza total departamental, ENCOVI 2023 (%)",ylabel="Analfabetismo, Censo 2018 (%)")
    ax.grid(alpha=.15)
    finish(fig,"04_pobreza")
    fig,ax=plt.subplots(figsize=(7.2,3.1))
    ax.scatter(data.rural_pct,data[TARGET],c=data.perfil,cmap="viridis",s=22,alpha=.8)
    ax.set(xlabel="Población rural del municipio (%)",ylabel="Analfabetismo, 7 años o más (%)")
    ax.grid(alpha=.15)
    from matplotlib.lines import Line2D
    cmap=plt.get_cmap("viridis")
    ax.legend(handles=[Line2D([0],[0], marker="o",color="w",markerfacecolor=cmap((i-1)/max(1,len(profiles)-1)), label=f"Perfil {i}",markersize=6) for i in profiles.index],loc="upper left",frameon=False,fontsize=9)
    finish(fig,"05_perfiles")
    fig,axes=plt.subplots(1,2,figsize=(7.2,3.0))
    axes[0].scatter(pred[TARGET],pred.prediccion_pct,c=teal,s=24,alpha=.8)
    limits=[0,max(pred[TARGET].max(),pred.prediccion_pct.max())+3]
    axes[0].plot(limits,limits,c=orange,linestyle="--",linewidth=1)
    axes[0].set(xlabel="Observado (%)",ylabel="Estimado (%)",xlim=limits,ylim=limits)
    axes[1].scatter(pred.prediccion_pct,pred.error_pp,c=teal,s=24,alpha=.8)
    axes[1].axhline(0,c=orange,linestyle="--",linewidth=1)
    axes[1].set(xlabel="Estimado (%)",ylabel="Estimado - observado (pp)")
    finish(fig,"06_evaluacion")


def main():
    data, dep, nat = prepare()
    print("Preparación completada:", len(data), "municipios", flush=True)
    joined, profiles, correlations = exploration(data, dep)
    evaluation, predictions = modelling(data)
    charts(data, dep, nat, joined, profiles, predictions)
    save_json({"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__, "scipy": scipy.__version__, "scikit_learn": sklearn.__version__, "matplotlib": matplotlib.__version__, "openpyxl": openpyxl.__version__}, RESULTS / "versiones_entorno.json")
    print(json.dumps({"nacional_analfabetismo":nat[TARGET], "modelo":evaluation["seleccionado"], "prueba":evaluation["prueba_modelo"]},ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
