import polars as pl
from clean_data import load_iot_data, clean_data


def aggregate_by_sensor(df: pl.DataFrame) -> pl.DataFrame:
    summary = df.group_by('sensor_type').agg([
        pl.col('value').mean().alias('avg_value').round(2),
        pl.col('value').min().alias('min_value').round(2),
        pl.col('value').max().alias('max_value').round(2),
        pl.len().alias('count'),
    ]).sort('sensor_type')

    return summary


if __name__ == '__main__':
    import glob
    json_dir = '../data/raw'
    json_files = glob.glob(f'{json_dir}/*.json')
    if not json_files:
        print(f'No JSON files found in {json_dir}')
        exit(1)

    latest = max(json_files, key=lambda f: f)
    print(f'Loading: {latest}\n')
    df_raw = load_iot_data(latest)
    df_clean = clean_data(df_raw)

    summary = aggregate_by_sensor(df_clean)
    print('=== Aggregation by sensor type ===')
    print(summary)
