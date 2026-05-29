import os
import glob
from clean_data import load_iot_data, clean_data


def save_to_parquet(df, output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.write_parquet(output_path)
    print(f'Saved to {output_path} ({os.path.getsize(output_path)} bytes)')


if __name__ == '__main__':
    json_dir = '../data/raw'
    json_files = glob.glob(f'{json_dir}/*.json')
    if not json_files:
        print(f'No JSON files found in {json_dir}')
        exit(1)

    latest = max(json_files, key=lambda f: f)
    print(f'Loading: {latest}\n')
    df_raw = load_iot_data(latest)
    df_clean = clean_data(df_raw)

    save_to_parquet(df_clean, '../data/processed/iot_metrics.parquet')
