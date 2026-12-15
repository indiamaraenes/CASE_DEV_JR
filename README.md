## Case – Dev Júnior (Python) • Trading Algorítmico e Backtests

### Visão Geral
Monolito em Python 3.11 com FastAPI, Backtrader e Postgres para rodar backtests de estratégias de trend following, integrar dados do Yahoo Finance e expor uma API REST.

### Stack
- Python 3.11
- FastAPI + Pydantic v2
- Backtrader, yfinance, pandas/numpy, pandas_ta (opcional)
- SQLAlchemy 2 + Alembic
- Postgres 16 (Docker)
- Pytest (+cov)
- Docker Compose

### Como rodar (Docker)
1. Copie variáveis de ambiente:
```
cp .env.example .env
```
2. Suba os serviços:
```
docker compose up --build
```
3. API: http://localhost:8000
4. Documentação OpenAPI: http://localhost:8000/docs

### Variáveis (.env)
Copie `env.example` para `.env` e ajuste conforme necessário:

```
APP_NAME=trend-backtester
APP_ENV=dev
LOG_LEVEL=INFO

# API
API_PREFIX=/api/v1

# Postgres (Docker)
POSTGRES_HOST=db
POSTGRES_PORT=5432
POSTGRES_DB=trend
POSTGRES_USER=trend
POSTGRES_PASSWORD=trendpwd

# Scheduler / Cron
CRON_TZ=UTC
DAILY_INDICATORS_CRON=0 30 * * *
HEALTH_CHECK_INTERVAL_MIN=30
```

### Comandos úteis (local sem Docker)
```
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Testes
```
pytest
```

### Visualização (notebooks)
Abra `notebooks/visualizacao_exemplo.ipynb` no Jupyter/VSCode. Para popular a pasta `.cache`, rode o endpoint de indicadores ou a API de dados.

### Estrutura Simplificada
```
app/
  api/
    v1/
      __init__.py
      health.py
    __init__.py
    router.py
  core/
    __init__.py
    config.py
    logging.py
  db/
    __init__.py
    session.py
  main.py
alembic/ (a ser adicionado)
requirements.txt
Dockerfile
docker-compose.yml
.env.example
```

### Próximos Passos
- Adicionar modelos e migrações (Alembic)
- Implementar endpoints de backtests e integração Backtrader
- Rotinas de atualização de indicadores e armazenamento no Postgres
- Testes e notebooks de visualização


### Endpoints
- `GET /api/v1/health` — Saúde do serviço e conexão com Postgres.
- `POST /api/v1/symbols` — Cadastra um ticker.
- `POST /api/v1/data/indicators/update` — Atualiza OHLCV e recalcula indicadores para um ticker.
- `POST /api/v1/backtests/run` — Executa um backtest parametrizável.
- `GET /api/v1/backtests/{id}/results` — Retorna métricas, trades e posições diárias de um backtest.
- `GET /api/v1/backtests` — Lista backtests com paginação e filtros.
- `POST /api/v1/ml/train` — Treina modelo simples (Logistic Regression) para prever direção.

### Exemplos de uso (curl)
```bash
# 1) Health
curl -s http://localhost:8000/api/v1/health

# 2) Criar símbolo
curl -s -X POST http://localhost:8000/api/v1/symbols \
  -H "Content-Type: application/json" \
  -d '{
        "ticker": "PETR4.SA",
        "name": "Petrobras PN",
        "exchange": "B3",
        "currency": "BRL"
      }'

# 3) Atualizar indicadores do ticker
curl -s -X POST http://localhost:8000/api/v1/data/indicators/update \
  -H "Content-Type: application/json" \
  -d '{
        "ticker": "PETR4.SA",
        "start_date": "2021-01-01",
        "end_date": "2024-12-31",
        "interval": "1d",
        "indicators": [
          {"name": "sma", "params": {"window": 50}},
          {"name": "sma", "params": {"window": 200}},
          {"name": "donchian_high", "params": {"window": 20}},
          {"name": "donchian_low", "params": {"window": 10}},
          {"name": "momentum", "params": {"window": 60}}
        ]
      }'

# 4) Rodar backtest (ex.: SMA 50/200)
curl -s -X POST http://localhost:8000/api/v1/backtests/run \
  -H "Content-Type: application/json" \
  -d '{
        "ticker": "PETR4.SA",
        "start_date": "2021-01-01",
        "end_date": "2024-12-31",
        "strategy_type": "sma_cross",
        "strategy_params": {"fast": 50, "slow": 200},
        "initial_cash": 100000,
        "commission": 0.001,
        "timeframe": "1d"
      }'

# 5) Resultados do backtest (substitua {id})
curl -s http://localhost:8000/api/v1/backtests/{id}/results

# 6) Listar backtests (paginado)
curl -s "http://localhost:8000/api/v1/backtests?page=1&page_size=20&ticker=PETR4.SA&strategy_type=sma_cross"

# 7) Treinar modelo de ML
curl -s -X POST http://localhost:8000/api/v1/ml/train \
  -H "Content-Type: application/json" \
  -d '{
        "ticker": "PETR4.SA",
        "start_date": "2021-01-01",
        "end_date": "2024-12-31",
        "lookback": 10
      }'
```


## Scripts, testes e ferramentas de apoio

- **Estratégias** (`app/strategies/`): `sma_cross` (cruzamento de médias móveis), `momentum` e `donchian`, além da classe base em `base.py`.
- **Scripts** (`scripts/`): `seed_symbols.py` e `e2e_run.py`.
- **Testes** (`tests/`): `test_backtest_service.py` e `test_data_service.py`, executados com pytest (configurado em `pytest.ini`).
- **Notebook** (`notebooks/visualizacao_exemplo.ipynb`): exemplo de visualização dos dados.
- **Coleção do Postman** (`postman_collection.json`): requisições prontas para testar os endpoints da API.
