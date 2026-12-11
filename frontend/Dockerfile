FROM nginx:1.27-alpine

# Usuario y grupo no-root con UID/GID fijos (mismos que el backend).
RUN addgroup -g 10001 -S appgroup \
    && adduser -u 10001 -S -G appgroup -H -s /sbin/nologin appuser \
    && rm -f /etc/nginx/conf.d/default.conf

COPY nginx.conf /etc/nginx/nginx.conf
COPY index.html /usr/share/nginx/html/index.html
COPY styles.css /usr/share/nginx/html/styles.css
COPY app.js /usr/share/nginx/html/app.js

RUN chown -R 10001:10001 /usr/share/nginx/html

USER 10001:10001

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1

# Se omite el entrypoint de la imagen base (requiere root) y se ejecuta nginx
# directamente como usuario no privilegiado.
ENTRYPOINT []
CMD ["nginx", "-g", "daemon off;"]
