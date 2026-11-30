FROM node:26-alpine AS build
WORKDIR /web
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginxinc/nginx-unprivileged:1.30-alpine
USER root
# Security patches. Unused modules and curl are removed (healthcheck uses wget).
RUN apk del --no-cache curl nginx-module-geoip nginx-module-image-filter nginx-module-njs nginx-module-xslt \
    && apk upgrade --no-cache && apk add --no-cache 'nginx>=1.30.7' \
    && nginx -t && rm -f /tmp/nginx.pid
USER 101
COPY --from=build /web/dist /usr/share/nginx/html
