# FinLogix DevSecOps AWS — Fase 1

Plataforma de factoring y liquidaciones de carga terrestre para
**FinLogix Austral SpA**. Esta fase entrega la base funcional local con
contenedores Docker endurecidos, alineada a **NIST SP 800-53 Rev. 5** y a la
**Ley N. 21.663**.

> Regla absoluta: **cero credenciales, tokens o llaves reales** en el
> repositorio. Toda credencial se inyecta por entorno.

## Contexto de negocio

El sistema previo operaba en un único servidor administrado manualmente, sin
alta disponibilidad ni IaC, con despliegues directos a producción y
credenciales embebidas en el código. Dos incidentes motivaron este rediseño:

1. Filtración de llaves en un commit con acceso a liquidaciones de terceros.
2. Caída de 6 horas en horario punta por ausencia de redundancia.

La Fase 1 establece una base local reproducible y auditable sobre la que se
construirá la arquitectura AWS (VPC Multi-AZ, ALB público, contenedores,
secretos en SSM/Secrets Manager, S3 cifrado, CloudTrail y pipeline con
Security Gates Shift-Left).

## Arquitectura local

```text
        Navegador
            │  http://localhost:8080
            ▼
   ┌────────────────────┐        /api/*  y  /health
   │  LogixPortal       │  ───────────────────────────┐
   │  Nginx (UID 10001) │                             ▼
   │  :8080, no-root    │                  ┌────────────────────┐
   └────────────────────┘                  │  LogixPay-API      │
                                           │  FastAPI :8000     │
                                           │  Uvicorn (UID 10001)│
                                           └────────────────────┘
```

- **Backend – LogixPay-API**: FastAPI + Uvicorn, JWT HS256, autenticación
  Bearer y cabeceras defensivas.
- **Frontend – LogixPortal**: HTML5/CSS/JS vanilla servido por Nginx en el
  puerto 8080. Nginx hace proxy de `/api/*` y `/health` hacia el backend,
  replicando el ruteo futuro del ALB y evitando CORS en el navegador.
- **Docker Compose**: orquestación local con contenedores `read_only`,
  `cap_drop: ALL`, `no-new-privileges` y usuarios no-root.

## Estructura del repositorio

```text
.
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py        # validación estricta del entorno (fail-fast)
│   │   ├── security.py      # comparación en tiempo constante + JWT HS256
│   │   ├── models.py        # modelos Pydantic
│   │   ├── data.py          # datos demo FICTICIOS
│   │   └── main.py          # endpoints y cabeceras defensivas
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── frontend/
│   ├── index.html
│   ├── styles.css
│   ├── app.js               # JWT en memoria, render con textContent
│   ├── nginx.conf           # :8080, server_tokens off, CSP estricta
│   ├── Dockerfile
│   └── .dockerignore
├── docker-compose.yml
├── .env.example
└── README.md
```

## Requisitos

- Docker Engine 24+ y Docker Compose v2.
- `git`.

> Si tu usuario no pertenece al grupo `docker`, antepón `sudo` a los comandos
> `docker` / `docker compose` (caso por defecto en este equipo).

## Clonar y arrancar (local)

1. Clona el repositorio y entra en el directorio:

   ```bash
   git clone <URL_DEL_REPO> finlogix-devsecops-aws
   cd finlogix-devsecops-aws
   ```

2. Levanta ambos servicios (backend + frontend):

   ```bash
   docker compose up -d --build
   ```

   No es necesario crear un archivo `.env`: el repositorio incluye valores
   por defecto **solo para desarrollo** (`JWT_SECRET`, `APP_ADMIN_USER=admin`,
   `APP_ADMIN_PASS=1234`) que permiten arrancar directamente.

3. Verifica que todo esté arriba:

   ```bash
   curl -i http://localhost:8080/health
   ```

   Debes recibir `HTTP/1.1 200 OK` con `{"status":"ok","service":"logixpay-api"}`.

4. Abre el portal en el navegador y entra con las credenciales de desarrollo:

   - URL: <http://localhost:8080>
   - Usuario: `admin`
   - Contraseña: `1234`

5. Para detener el entorno:

   ```bash
   docker compose down
   ```

### Sobreescribir configuración (opcional / producción)

Todos los valores por defecto son **sobreescribibles** mediante variables de
entorno o un archivo `.env` en la raíz del repositorio:

```bash
cp .env.example .env
openssl rand -base64 48          # usar el resultado como JWT_SECRET en .env
# Ajustar APP_ADMIN_USER y APP_ADMIN_PASS con credenciales robustas
sudo docker compose up -d --build
```

En producción es **obligatorio** sobreescribir `JWT_SECRET`, `APP_ADMIN_USER`
y `APP_ADMIN_PASS`. Verificar que `.env` permanezca fuera del índice de Git:

```bash
git check-ignore -v .env
```

## Endpoints

| Método | Ruta                     | Auth   | Descripción                              |
|--------|--------------------------|--------|------------------------------------------|
| GET    | `/health`                | No     | Estado del servicio                      |
| POST   | `/api/v1/auth/login`     | No     | Devuelve JWT HS256                       |
| GET    | `/api/v1/liquidaciones`  | Bearer | Liquidaciones del cliente autenticado    |

Ejemplos:

```bash
curl -s http://localhost:8000/health

curl -s -o /dev/null -w "%{http_code}\n" \
  http://localhost:8000/api/v1/liquidaciones      # 401 sin token

TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"1234"}' | \
  python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')

curl -s http://localhost:8000/api/v1/liquidaciones \
  -H "Authorization: Bearer $TOKEN"

curl -s http://localhost:8080/health              # proxy Nginx -> backend
```

Abrir el portal: <http://localhost:8080>.

## Controles de seguridad (Fase 1)

| Control NIST / Ley 21.663        | Implementación                                        |
|----------------------------------|-------------------------------------------------------|
| IA-5 Gestión de autenticadores   | Credenciales de desarrollo por defecto para "clonar y arrancar"; sobreescribibles por entorno; JWT HS256 con `iss/iat/nbf/exp/jti`. |
| AC-3 / AC-6 Control de acceso    | `/api/v1/liquidaciones` exige Bearer; usuarios UID 10001; `cap_drop: ALL`. |
| SC-8 / SC-13 Protección de info  | Comparación en tiempo constante (SHA-256 + `compare_digest`); TLS en ALB (Fase 2). |
| SC-7 Control de frontera         | Nginx/ALB como único punto de entrada; proxy same-origin. |
| SI-7 / CM-6 Integridad y config  | `read_only`, `no-new-privileges`, versiones fijadas, sin secretos en el código. |
| AU-2 / AU-12 Auditoría           | Logs a stdout/stderr; CloudTrail previsto (Fase 2). |
| SA-11 Pruebas de seguridad       | Gates Gitleaks / Checkov / Trivy previstos (Fase 3). |
| Ley 21.663 Deber de cuidado      | Cero secretos versionados y controles preventivos por defecto. |

### Notas de endurecimiento

- El JWT se almacena **solo en memoria** en el navegador (nunca
  `localStorage` ni `sessionStorage`) y se borra al expirar.
- Todo contenido dinámico se inserta con `textContent`/`createElement`,
  nunca con `innerHTML` (mitigación de XSS).
- Nginx publica una CSP estricta (`default-src 'self'`) y `server_tokens off`.
- `/healthz` es un endpoint local de Nginx para el healthcheck del contenedor.
- Los datos de `backend/app/data.py` son **ficticios**.

## Hoja de ruta

- **Fase 2 – Infraestructura AWS (`infra/`)**: VPC `10.20.0.0/16` Multi-AZ,
  subredes públicas/privadas, ALB, IAM de mínimo privilegio, SSM/Secrets
  Manager, S3 cifrado, CloudTrail y despliegue exclusivo vía CloudFormation.
- **Fase 3 – Pipeline DevSecOps (`.github/workflows/`)**: Gitleaks (incluido
  histórico), Checkov/cfn-lint, Trivy con bloqueo ante CRITICAL, pruebas del
  backend y firma de imágenes antes de publicar en ECR.
