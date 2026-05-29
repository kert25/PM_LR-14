import time
import duckdb
import polars as pl


def polars_analysis(parquet_path: str):
    start = time.time()
    df = pl.read_parquet(parquet_path)

    result = df.group_by('sensor_type').agg([
        pl.col('value').mean().alias('avg_value'),
        pl.col('value').min().alias('min_value'),
        pl.col('value').max().alias('max_value'),
        pl.len().alias('count'),
    ]).sort('sensor_type')

    elapsed = time.time() - start
    return result, elapsed


def duckdb_analysis(parquet_path: str):
    conn = duckdb.connect()
    conn.execute(f"SELECT COUNT(*) FROM '{parquet_path}'").fetchone()

    start = time.time()
    query = f"""
        SELECT
            sensor_type,
            ROUND(AVG(value), 2) AS avg_value,
            ROUND(MIN(value), 2) AS min_value,
            ROUND(MAX(value), 2) AS max_value,
            COUNT(*) AS count
        FROM '{parquet_path}'
        GROUP BY sensor_type
        ORDER BY sensor_type
    """
    result = conn.execute(query).fetchdf()
    elapsed = time.time() - start
    conn.close()
    return result, elapsed


def duckdb_advanced_query(parquet_path: str):
    conn = duckdb.connect()
    query = f"""
        SELECT
            sensor_type,
            ROUND(AVG(value), 2) AS avg_value,
            ROUND(STDDEV(value), 2) AS stddev_value,
            ROUND(MIN(value), 2) AS min_value,
            ROUND(MAX(value), 2) AS max_value,
            COUNT(*) AS count,
            ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY value), 2) AS median_value
        FROM '{parquet_path}'
        WHERE value > 0
        GROUP BY sensor_type
        HAVING COUNT(*) > 1
        ORDER BY avg_value DESC
    """
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


if __name__ == '__main__':
    parquet_path = '../data/processed/iot_metrics.parquet'

    print('=== Polars Analysis ===')
    polars_result, polars_time = polars_analysis(parquet_path)
    print(polars_result)
    print(f'Time: {polars_time*1000:.2f} ms\n')

    print('=== DuckDB Analysis ===')
    duckdb_result, duckdb_time = duckdb_analysis(parquet_path)
    print(duckdb_result)
    print(f'Time: {duckdb_time*1000:.2f} ms\n')

    print('=== Performance Comparison ===')
    ratio = polars_time / duckdb_time if duckdb_time > 0 else float('inf')
    print(f'Polars: {polars_time*1000:.2f} ms')
    print(f'DuckDB: {duckdb_time*1000:.2f} ms')
    print(f'Ratio (Polars/DuckDB): {ratio:.2f}x\n')

    print('=== DuckDB Advanced SQL Query ===')
    print('(filtering, grouping, sorting, median)')
    result = duckdb_advanced_query(parquet_path)
    print(result)
