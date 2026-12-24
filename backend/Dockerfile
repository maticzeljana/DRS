# Gradi se iz korena repozitorijuma:  docker build -f backend/Dockerfile -t drs-engine .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# DejaVu font: PDF izveštaj mora da prikaže š, č i ć.
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# Zavisnosti se kopiraju prve, da se ne instaliraju pri svakoj izmeni koda.
COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt

COPY backend/ backend/
COPY db/ db/

RUN useradd --create-home app
USER app

EXPOSE 5000

CMD ["sh", "backend/start.sh"]
