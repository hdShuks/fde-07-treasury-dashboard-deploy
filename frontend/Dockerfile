FROM nginxinc/nginx-unprivileged:1.27-alpine
# The image runs envsubst on templates at startup, so the API address is set per environment:
#   docker compose: http://backend:8000   ECS (same task): http://127.0.0.1:8000
ENV BACKEND_URL=http://backend:8000
COPY default.conf.template /etc/nginx/templates/default.conf.template
COPY index.html styles.css app.js /usr/share/nginx/html/
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s CMD wget -qO- http://127.0.0.1:8080/healthz || exit 1
