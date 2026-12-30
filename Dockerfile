FROM python:3.12

WORKDIR /app

RUN pip install poetry

COPY poetry.lock poetry.lock

COPY pyproject.toml pyproject.toml

COPY scripts /scripts

COPY resonite_communities resonite_communities

RUN poetry install

ARG GIT_COMMIT=""
ENV GIT_COMMIT=$GIT_COMMIT

COPY . .