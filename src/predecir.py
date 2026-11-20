"""Aplica el modelo territorial conservado a una matriz de predictores.

El resultado estima el patrón transversal de analfabetismo de 2018, sin
interpretarlo como probabilidad individual ni pronóstico de deserción.
"""
import argparse
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--entrada', required=True, type=Path)
    parser.add_argument('--salida', required=True, type=Path)
    args = parser.parse_args()
    bundle = joblib.load(ROOT / 'models/modelo_evaluado.joblib')
    data = pd.read_csv(args.entrada, dtype={'codigo_municipio_ine': 'string'})
    missing = set(bundle['variables']) - set(data.columns)
    if missing:
        parser.error(f'Faltan predictores: {sorted(missing)}')
    x = data[bundle['variables']].apply(pd.to_numeric, errors='raise')
    if x.isna().any().any() or not np.isfinite(x.to_numpy()).all():
        parser.error('Los predictores deben ser valores numéricos finitos sin nulos.')
    for name in bundle['variables']:
        if name.endswith('_pct') and not x[name].between(0, 100).all():
            parser.error(f'Porcentaje fuera de [0, 100]: {name}')
    if not (x.personas_por_hogar > 0).all():
        parser.error('La razón población/hogares debe ser positiva.')
    identifiers = [c for c in ['codigo_departamento', 'departamento', 'codigo_municipio_ine', 'codigo_municipio', 'municipio'] if c in data]
    result = data[identifiers].copy()
    result['estimacion_analfabetismo_7_mas_pct'] = bundle['modelo'].predict(x)
    result['alcance'] = 'Estimación transversal municipal según patrón del Censo 2018'
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.salida, index=False, encoding='utf-8-sig')
    print(f'{len(result)} estimaciones guardadas en {args.salida}')


if __name__ == '__main__':
    main()
