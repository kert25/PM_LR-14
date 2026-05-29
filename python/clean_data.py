import json
import polars as pl


def load_iot_data(filepath: str) -> pl.DataFrame:
    with open(filepath, 'r') as f:
        records = [json.loads(line) for line in f if line.strip()]
    return pl.DataFrame(records)


def clean_data(df: pl.DataFrame) -> pl.DataFrame:
    print('=== Step 1: Initial state ===')
    print(f'Rows before: {df.height}')
    print()

    print('=== Step 2: Remove exact duplicates ===')
    df = df.unique()
    print(f'Rows after dedup: {df.height}')
    print()

    print('=== Step 3: Convert timestamp to datetime ===')
    if df['timestamp'].dtype == pl.Utf8:
        df = df.with_columns(
            pl.col('timestamp').str.to_datetime(time_zone='UTC')
        )
    print('timestamp column converted to Datetime type')
    print()

    print('=== Step 4: Handle nulls ===')
    nulls_before = df.null_count().sum_horizontal().item()
    df = df.drop_nulls()
    nulls_after = df.null_count().sum_horizontal().item()
    print(f'Null cells before: {nulls_before}, after: {nulls_after}')
    print()

    print('=== Step 5: Validate value ranges ===')
    range_rules = {
        'temperature': (15.0, 35.0),
        'humidity': (30.0, 90.0),
        'pressure': (980.0, 1040.0),
        'co2': (350.0, 2000.0),
    }
    for sensor_type, (lo, hi) in range_rules.items():
        mask = (df['sensor_type'] == sensor_type) & (
            (df['value'] < lo) | (df['value'] > hi)
        )
        n_invalid = mask.sum()
        if n_invalid > 0:
            print(f'  {sensor_type}: {n_invalid} out-of-range values removed')
            df = df.filter(~mask)
    print()

    print('=== Step 6: Final state ===')
    print(f'Rows after cleaning: {df.height}')
    print(df.schema)
    print()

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
    df_clean = clean_data(df)
