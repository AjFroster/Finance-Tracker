FROM python:3.12-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
ENV UV_SYSTEM_PYTHON=1

COPY pyproject.toml .
COPY app/ app/
COPY alembic/ alembic/
COPY alembic.ini .

RUN uv pip install --no-cache .

CMD ["sh", "-c", "alembic upgrade head && streamlit run app/dashboard.py --server.port 8501 --server.address 0.0.0.0"]
