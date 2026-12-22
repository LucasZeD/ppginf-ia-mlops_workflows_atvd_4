# Usar a mesma versão do servidor para manter o contrato da API.
FROM prefecthq/prefect:3.7.6-python3.12
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ src/
COPY tests/ tests/
ENV PYTHONPATH=/app PYTHONUNBUFFERED=1
CMD ["python", "-m", "src.flow"]
