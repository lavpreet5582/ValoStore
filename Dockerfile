FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ .
ENV NEXT_PUBLIC_BUNDLED=1 NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM python:3.12-slim-bookworm
COPY --from=web /usr/local/bin/node /usr/local/bin/node
RUN apt-get update && apt-get install -y --no-install-recommends libstdc++6 ca-certificates && rm -rf /var/lib/apt/lists/* && node --version
WORKDIR /srv
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=web --chown=10001:10001 /web/.next/standalone ./web
COPY --from=web --chown=10001:10001 /web/.next/static ./web/.next/static
COPY --from=web --chown=10001:10001 /web/public ./web/public
COPY launch.sh .
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
CMD ["bash", "launch.sh"]
