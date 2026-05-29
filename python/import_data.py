import json
import polars as pl

def load_iot_data(filepath: str) -> pl.DataFrame:
    with open(filepath, 'r') as f:
        records = [json.loads(line) for line in f if line.strip()]
    df = pl.DataFrame(records)
    return df

if __name__ == '__main__':
    import glob
    json_dir = '../data/raw'
    json_files = glob.glob(f'{json_dir}/*.json')
    if not json_files:
        print(f'No JSON files found in {json_dir}')
        exit(1)

    latest = max(json_files, key=lambda f: f)
    print(f'Loading: {latest}')
    df = load_iot_data(latest)

    print('\nFirst 5 rows:')
    print(df.head(5))

    print('\nDataFrame info:')
    print(f'Rows: {df.height}')
    print(f'Columns: {df.width}')
    print(f'Schema:')
    for col in df.schema:
        print(f'  {col}: {df.schema[col]}')
    print(f'\nNull counts:')
    print(df.null_count())
