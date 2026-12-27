FROM python:3.12-slim
ARG FLAPI_VERSION
RUN python -m pip install --no-cache-dir "ionbus-flapi[all]==${FLAPI_VERSION}"
WORKDIR /srv
RUN useradd --create-home --uid 10001 --user-group flapi \
    && python -m ionbus_flapi.setup_project demo --example \
    && install -d -o flapi -g flapi -m 0700 /srv/demo/.flapi-cache
USER flapi
WORKDIR /srv/demo
CMD ["python", "app.py", "config/proxy.yaml"]
