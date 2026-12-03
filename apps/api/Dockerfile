FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
COPY apps/api/requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt
COPY apps/api/ .
RUN groupadd --gid 10001 veyora && useradd --uid 10001 --gid 10001 --no-create-home veyora && mkdir /data && chown veyora:veyora /data
USER veyora
ENV VEYORA_DATA=/data
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
