# Лабораторная работа №14 — Конвейеры обработки данных (Go + Python)

**Студент:** Лаукерт Кирилл Максимович  
**Группа:** 220032-11  
**Вариант:** 10 — Сбор метрик с IoT-устройств  
**Сложность:** средняя

## Выполненные задания (средняя сложность)

| № | Задание | Файл |
|---|---------|------|
| 1 | Разработка сборщика данных на Go (горутины) | `go/main.go` |
| 2 | Буферизация и пакетная запись | `go/main.go` |
| 3 | Graceful shutdown (SIGINT/SIGTERM) | `go/main.go` |
| 4 | Импорт данных в Polars | `python/import_data.py` |
| 5 | Очистка и валидация данных | `python/clean_data.py` |
| 6 | Агрегационный анализ (GROUP BY) | `python/aggregate.py` |
| 7 | Сохранение в Parquet | `python/save_parquet.py` |
| 8 | Анализ через DuckDB (SQL + сравнение) | `python/duckdb_analysis.py` |
| 9 | Визуализация результатов (Plotly) | `python/visualize.py` |
| 10 | Документирование конвейера | `README.md` |

## Архитектура конвейера

```
┌─────────────────┐     JSON Lines     ┌──────────────────┐
│  Go-сборщик      │ ──────────────────>│  Polars (Python)  │
│  (4 горутины,    │    data/raw/       │  - импорт         │
│   буфер 100,     │                    │  - очистка        │
│   batch=10/5s)   │                    │  - агрегация      │
└─────────────────┘                    └────────┬─────────┘
                                                │
                                           Parquet
                                                │
                                                v
                                   ┌────────────────────┐
                                   │    DuckDB (SQL)     │
                                   │  - фильтрация       │
                                   │  - группировка      │
                                   │  - медиана, stddev  │
                                   └─────────┬──────────┘
                                             │
                                    ┌────────v────────┐
                                    │  Plotly         │
                                    │  - time_series  │
                                    │  - box plot     │
                                    │  - bar chart    │
                                    └─────────────────┘
```

### Эмулируемые датчики

| Датчик | Тип | Диапазон | Ед. изм. |
|--------|-----|----------|----------|
| temp_01 | Температура | 15–35 | °C |
| hum_01 | Влажность | 30–90 | % |
| pres_01 | Давление | 980–1040 | гПа |
| co2_01 | CO2 | 350–2000 | ppm |

## Структура проекта

```
├── README.md
├── PROMPT_LOG.md
├── .gitignore
├── go/
│   ├── go.mod
│   └── main.go                  # Сборщик (задания 1-3)
├── python/
│   ├── requirements.txt
│   ├── import_data.py           # Задание 4
│   ├── clean_data.py            # Задание 5
│   ├── aggregate.py             # Задание 6
│   ├── save_parquet.py          # Задание 7
│   ├── duckdb_analysis.py       # Задание 8
│   └── visualize.py             # Задание 9
├── data/
│   ├── raw/                     # JSON-файлы от Go
│   └── processed/               # Parquet-файлы
├── plots/                       # HTML-графики
└── tests/
    ├── go_collector_test.go
    └── test_analysis.py
```

## Запуск

### 1. Go-сборщик

```bash
cd go
go build -o collector .
./collector
# Нажмите Ctrl+C для graceful shutdown
```

### 2. Python-анализ

```bash
cd python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Пошаговый запуск:
python3 import_data.py           # Импорт
python3 clean_data.py            # Очистка
python3 aggregate.py             # Агрегация
python3 save_parquet.py          # Сохранение в Parquet
python3 duckdb_analysis.py       # SQL-анализ + сравнение
python3 visualize.py             # Визуализация
```

### 3. Тесты

```bash
# Go-тесты
cd go && go test ./... -v

# Python-тесты
cd python && source .venv/bin/activate && python3 -m pytest ../tests/test_analysis.py -v
```

## Примеры результатов

### Агрегация по типу датчика (Polars)

```
sensor_type   avg_value   min_value   max_value   count
co2           1100.56     496.7       1855.8      7
humidity      58.41       30.9        85.5        7
pressure      1009.95     992.5       1021.9      6
temperature   23.52       15.6        32.5        9
```

### DuckDB SQL-запрос (с фильтрацией, группировкой, медианой)

```sql
SELECT sensor_type, AVG(value), STDDEV(value),
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY value) AS median
FROM 'data/processed/iot_metrics.parquet'
WHERE value > 0
GROUP BY sensor_type HAVING COUNT(*) > 1
ORDER BY avg_value DESC;
```

### Визуализации (сохранены в `plots/`)

- `time_series.html` — временной ряд показаний всех датчиков
- `value_distribution.html` — распределение значений по типу датчика
- `aggregated_summary.html` — агрегированные метрики (среднее, мин, макс)

## Производительность

| Инструмент | Время выполнения | Примечание |
|------------|-----------------|------------|
| Polars     | ~3–5 ms         | Быстрее на малых данных |
| DuckDB     | ~200–300 ms     | Медленнее из-за накладных расходов; эффективнее на больших объёмах |
