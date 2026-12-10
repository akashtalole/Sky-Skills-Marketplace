FROM mcr.microsoft.com/azurelinux/base/python:3.12
RUN pip install --no-cache-dir uv \
    && useradd --create-home --shell /bin/bash appuser
ENV UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml ./
RUN uv sync --offline --no-dev
COPY main.py contract.json ./
USER appuser
CMD ["uv", "run", "--offline", "--no-sync", "main.py"]
