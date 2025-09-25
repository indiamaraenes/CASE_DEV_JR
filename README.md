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
Veja `.env.example`. Ajuste usuário/senha/DB do Postgres conforme necessário.

### Comandos úteis (local sem Docker)
```
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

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


