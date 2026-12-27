FROM python:3.12-slim
ARG FLAPI_VERSION
RUN python -m pip install --no-cache-dir "ionbus-flapi[all]==${FLAPI_VERSION}"
WORKDIR /srv
RUN python -m ionbus_flapi.setup_project demo --example && mkdir /srv/demo/.flapi-cache
WORKDIR /srv/demo
CMD ["python", "app.py", "config/proxy.yaml"]
