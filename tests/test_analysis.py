import sys
import json
import os
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'python'))

import polars as pl
from clean_data import load_iot_data, clean_data
from aggregate import aggregate_by_sensor


def test_load_iot_data():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        f.write(json.dumps({
            'sensor_id': 'temp_01', 'sensor_type': 'temperature',
            'value': 22.5, 'unit': 'celsius', 'timestamp': '2026-05-29T10:00:00Z'
        }) + '\n')
        f.write(json.dumps({
            'sensor_id': 'hum_01', 'sensor_type': 'humidity',
            'value': 55.0, 'unit': 'percent', 'timestamp': '2026-05-29T10:00:01Z'
        }) + '\n')
        tmpfile = f.name

    try:
        df = load_iot_data(tmpfile)
        assert df.height == 2
        assert df.columns == ['sensor_id', 'sensor_type', 'value', 'unit', 'timestamp']
    finally:
        os.unlink(tmpfile)


def test_clean_data_deduplicates():
    data = [
        {'sensor_id': 'temp_01', 'sensor_type': 'temperature', 'value': 22.5,
         'unit': 'celsius', 'timestamp': '2026-05-29T10:00:00Z'},
        {'sensor_id': 'temp_01', 'sensor_type': 'temperature', 'value': 22.5,
         'unit': 'celsius', 'timestamp': '2026-05-29T10:00:00Z'},
        {'sensor_id': 'hum_01', 'sensor_type': 'humidity', 'value': 55.0,
         'unit': 'percent', 'timestamp': '2026-05-29T10:00:01Z'},
    ]
    df = pl.DataFrame(data)
    df_clean = clean_data(df)
    assert df_clean.height == 2, f"Expected 2 after dedup, got {df_clean.height}"


def test_clean_data_handles_nulls():
    data = [
        {'sensor_id': 'temp_01', 'sensor_type': 'temperature', 'value': None,
         'unit': 'celsius', 'timestamp': '2026-05-29T10:00:00Z'},
        {'sensor_id': 'hum_01', 'sensor_type': 'humidity', 'value': 55.0,
         'unit': 'percent', 'timestamp': '2026-05-29T10:00:01Z'},
    ]
    df = pl.DataFrame(data)
    df_clean = clean_data(df)
    assert df_clean.height == 1, f"Expected 1 after null drop, got {df_clean.height}"


def test_clean_data_converts_timestamp():
    df = pl.DataFrame({
        'sensor_id': ['temp_01'],
        'sensor_type': ['temperature'],
        'value': [22.5],
        'unit': ['celsius'],
        'timestamp': ['2026-05-29T10:00:00Z'],
    })
    df_clean = clean_data(df)
    assert df_clean.schema['timestamp'] == pl.Datetime(time_unit='us', time_zone='UTC')


def test_aggregate_by_sensor():
    data = [
        {'sensor_id': 'temp_01', 'sensor_type': 'temperature', 'value': 20.0,
         'unit': 'celsius', 'timestamp': '2026-05-29T10:00:00Z'},
        {'sensor_id': 'temp_01', 'sensor_type': 'temperature', 'value': 30.0,
         'unit': 'celsius', 'timestamp': '2026-05-29T10:00:01Z'},
        {'sensor_id': 'hum_01', 'sensor_type': 'humidity', 'value': 50.0,
         'unit': 'percent', 'timestamp': '2026-05-29T10:00:02Z'},
    ]
    df = pl.DataFrame(data)
    result = aggregate_by_sensor(df)

    assert result.height == 2
    temp_row = result.filter(pl.col('sensor_type') == 'temperature')
    assert temp_row['avg_value'][0] == 25.0
    assert temp_row['min_value'][0] == 20.0
    assert temp_row['max_value'][0] == 30.0
    assert temp_row['count'][0] == 2


def test_save_and_read_parquet():
    df = pl.DataFrame({
        'sensor_id': ['temp_01'],
        'sensor_type': ['temperature'],
        'value': [22.5],
        'unit': ['celsius'],
        'timestamp': ['2026-05-29T10:00:00Z'],
    })

    with tempfile.NamedTemporaryFile(suffix='.parquet', delete=False) as f:
        parquet_path = f.name

    try:
        df.write_parquet(parquet_path)
        df_read = pl.read_parquet(parquet_path)
        assert df_read.height == 1
        assert df_read['value'][0] == 22.5
    finally:
        os.unlink(parquet_path)


def test_value_ranges():
    sensors = [
        ('temperature', 15, 35),
        ('humidity', 30, 90),
        ('pressure', 980, 1040),
        ('co2', 350, 2000),
    ]
    for sensor_type, lo, hi in sensors:
        assert lo < hi, f"{sensor_type}: lo must be < hi"
        assert lo >= 0, f"{sensor_type}: min must be >= 0"
