import os
import glob
import polars as pl
import plotly.express as px
import plotly.graph_objects as go
from clean_data import load_iot_data, clean_data

output_dir = '../plots'
os.makedirs(output_dir, exist_ok=True)


def plot_time_series(df):
    fig = px.line(
        df.to_pandas(),
        x='timestamp',
        y='value',
        color='sensor_type',
        line_group='sensor_id',
        title='IoT Sensor Readings Over Time',
        labels={'timestamp': 'Time', 'value': 'Value', 'sensor_type': 'Sensor Type'},
        markers=True,
    )
    fig.write_html(f'{output_dir}/time_series.html')
    print(f'Saved: {output_dir}/time_series.html')


def plot_value_distribution(df):
    fig = px.box(
        df.to_pandas(),
        x='sensor_type',
        y='value',
        color='sensor_type',
        title='Value Distribution by Sensor Type',
        labels={'sensor_type': 'Sensor Type', 'value': 'Value'},
        points='all',
    )
    fig.write_html(f'{output_dir}/value_distribution.html')
    print(f'Saved: {output_dir}/value_distribution.html')


def plot_aggregated_summary(df):
    summary = df.group_by('sensor_type').agg([
        pl.col('value').mean().alias('mean'),
        pl.col('value').min().alias('min'),
        pl.col('value').max().alias('max'),
    ]).sort('sensor_type')

    pdf = summary.to_pandas()
    fig = go.Figure()
    fig.add_trace(go.Bar(name='Mean', x=pdf['sensor_type'], y=pdf['mean'], marker_color='blue'))
    fig.add_trace(go.Bar(name='Min', x=pdf['sensor_type'], y=pdf['min'], marker_color='green'))
    fig.add_trace(go.Bar(name='Max', x=pdf['sensor_type'], y=pdf['max'], marker_color='red'))

    fig.update_layout(
        title='Aggregated Metrics by Sensor Type',
        xaxis_title='Sensor Type',
        yaxis_title='Value',
        barmode='group',
    )
    fig.write_html(f'{output_dir}/aggregated_summary.html')
    print(f'Saved: {output_dir}/aggregated_summary.html')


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

    print('\nGenerating plots...\n')
    plot_time_series(df_clean)
    plot_value_distribution(df_clean)
    plot_aggregated_summary(df_clean)
    print(f'\nAll plots saved to {output_dir}/')
