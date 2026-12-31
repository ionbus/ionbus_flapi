ARG BUILDPLATFORM
FROM --platform=$BUILDPLATFORM ghcr.io/prefix-dev/pixi:0.86.0 AS builder
WORKDIR /opt/flapi
COPY pixi.toml pixi.lock ./
RUN pixi install --locked --platform linux-64

FROM docker.io/library/debian:trixie-slim
COPY --from=builder /opt/flapi /opt/flapi
ENV PATH="/opt/flapi/.pixi/envs/default/bin:$PATH" \
    PYTHONUNBUFFERED=1
WORKDIR /srv
RUN useradd --create-home --uid 10001 --user-group flapi \
    && python -m ionbus_flapi.setup_project demo --example --local-assets \
    && install -d -o flapi -g flapi -m 0700 /srv/demo/.flapi-cache
WORKDIR /srv/demo
RUN set -e; for backend in robyn flask fastapi; do \
        sed -e "s/^app_type:.*/app_type: $backend/" \
            -e 's/^host:.*/host: 0.0.0.0/' \
            -e 's/^port:.*/port: 5050/' \
            -e 's/^asset_source:.*/asset_source: local/' \
            config/local.yaml > "config/$backend.yaml"; \
    done
USER flapi
EXPOSE 5050
CMD ["python", "app.py", "config/robyn.yaml"]
