# syntax=docker/dockerfile:1.7

FROM node:18-alpine AS build

WORKDIR /app

ARG VITE_API_BASE_URL=/api
ARG VITE_ENABLE_MOCK=false
ARG VITE_APP_TITLE=瑜悦练

ENV VITE_API_BASE_URL=${VITE_API_BASE_URL} \
    VITE_ENABLE_MOCK=${VITE_ENABLE_MOCK} \
    VITE_APP_TITLE=${VITE_APP_TITLE}

COPY package.json package-lock.json ./
RUN npm ci --legacy-peer-deps \
    && npm install --legacy-peer-deps --no-save --no-package-lock \
      vite@6.4.1 \
      @vitejs/plugin-vue@5.2.4

COPY index.html vite.config.ts tsconfig.json tsconfig.app.json tsconfig.node.json ./
COPY public ./public
COPY scripts ./scripts
COPY src ./src

# package-lock currently resolves Vite 8, whose runtime requires Node 20.19+.
# The delivery requirement fixes this build stage at Node 18, so pin only the
# container build toolchain to the final Node-18-compatible major versions.
RUN npm run build:verified

FROM nginx:alpine AS runtime

COPY <<'EOF' /etc/nginx/conf.d/default.conf
server {
  listen 80;
  server_name _;
  server_tokens off;

  root /usr/share/nginx/html;
  index index.html;
  client_max_body_size 12m;

  add_header X-Content-Type-Options "nosniff" always;
  add_header X-Frame-Options "SAMEORIGIN" always;
  add_header Referrer-Policy "strict-origin-when-cross-origin" always;
  add_header Permissions-Policy "camera=(self), microphone=(), geolocation=()" always;

  location = /healthz {
    access_log off;
    default_type text/plain;
    return 200 "ok\n";
  }

  location /api/ {
    proxy_pass http://backend:8000;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    # TLS is terminated by the deployment ingress/load balancer.
    proxy_set_header X-Forwarded-Proto https;
    proxy_connect_timeout 5s;
    proxy_read_timeout 65s;
  }

  location /media/ {
    alias /srv/media/;
    autoindex off;
    expires 1h;
    add_header Cache-Control "private, max-age=3600";
    add_header X-Content-Type-Options "nosniff" always;
  }

  location /static/ {
    alias /srv/static/;
    autoindex off;
    expires 1y;
    add_header Cache-Control "public, immutable";
  }

  location /assets/ {
    try_files $uri =404;
    expires 1y;
    add_header Cache-Control "public, immutable";
  }

  location / {
    try_files $uri $uri/ /index.html;
    add_header Cache-Control "no-cache";
  }
}
EOF

COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD wget -qO- http://127.0.0.1/healthz || exit 1
