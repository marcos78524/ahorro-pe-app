# Despliegue de Ahorro PE en un VPS (MVP, ~US$10–20 al mes)

Todo corre en **un solo servidor** con Docker:

```
Internet ──► Caddy (HTTPS) ──► web (Next.js) ──► api (FastAPI) ──► Postgres + Typesense
                                                     ▲
              cron 5:00 y 13:00 ── pipeline.sh: scrapers → normalizer (IA) → indexer
```

| Servicio | Siempre encendido | Para qué |
|---|---|---|
| caddy | sí | Recibe el tráfico y saca el certificado HTTPS gratis |
| web | sí | La página que ve la gente |
| api | sí | Datos y búsqueda. **No es pública**: solo la usa la web por dentro |
| postgres | sí | Base de datos (sin puerto abierto a internet) |
| typesense | sí | Buscador (sin puerto abierto a internet) |
| scrapers, normalizer, indexer | no | Tareas que lanza cron y se apagan al terminar |

**Costos aproximados:**

| Concepto | Costo |
|---|---|
| VPS de 4 GB de RAM (por ejemplo Hetzner CX22) | ~€4–6 al mes |
| Dominio `.pe` | ~US$30–50 al año (un `.com` es más barato) |
| IA (Claude Haiku) | Centavos por cada mil productos nuevos; los títulos ya vistos no se vuelven a pagar |
| Cloudflare (opcional) | Gratis |

---

## PARTE A — Prueba en tu PC (30 minutos)

Antes de pagar un servidor, levanta exactamente lo mismo en tu PC con **Docker Desktop**.

```powershell
cd C:\Users\Usuario\Documents\PROYECTO_AHORRO_PE\ahorro-pe-app
Copy-Item .env.prod.example .env.prod
notepad .env.prod
```

En `.env.prod`, pon dos claves cualquiera en `POSTGRES_PASSWORD` y `TYPESENSE_API_KEY`. Deja `DOMAIN=:80`.

```powershell
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

La primera vez tarda entre 5 y 10 minutos porque compila las imágenes. Luego carga los datos de prueba e indexa:

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new()   # para que las tildes y la ñ lleguen bien
Get-Content deploy/demo-data.sql -Raw -Encoding UTF8 | docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T postgres psql -U ahorro -d ahorro
docker compose -f docker-compose.prod.yml --env-file .env.prod run --rm indexer
```

**Prueba:** abre http://localhost y busca "leche". Deberías ver la misma leche en las dos tiendas demo, con la más barata primero.
La portada se actualiza cada 10 minutos (ISR). Si sale vacía, recarga en un rato o reinicia la web con `docker compose -f docker-compose.prod.yml --env-file .env.prod restart web`.

Cuando termines, apágalo:

```powershell
docker compose -f docker-compose.prod.yml --env-file .env.prod down
```

---

## PARTE B — Servidor real

### 1. Sube el código a GitHub

```powershell
git add -A
git commit -m "Despliegue en VPS"
git push
```

Revisa que `.env.prod` **no** aparezca en GitHub; ya está en `.gitignore`.

### 2. Crea el VPS

1. Crea una cuenta en [Hetzner Cloud](https://www.hetzner.com/cloud) o en el proveedor que prefieras (DigitalOcean, Vultr, Contabo).
2. Crea un servidor con estas opciones:
   - **Ubuntu 24.04**
   - **4 GB de RAM** (por ejemplo CX22)
   - Ubicación **US East (Ashburn)**: es la más cercana a Perú en Hetzner.
3. En **SSH keys**, sube tu llave pública. Si no tienes una, créala en PowerShell:

```powershell
ssh-keygen -t ed25519
Get-Content $HOME\.ssh\id_ed25519.pub
```

4. Copia la IP pública del servidor.

### 3. Prepara el servidor

```powershell
ssh root@TU_IP
```

Ya dentro del servidor (Linux):

```bash
git clone https://github.com/marcos78524/ahorro-pe-app.git /opt/ahorro-pe-app
cd /opt/ahorro-pe-app
bash deploy/setup-vps.sh        # Docker, firewall, swap, zona horaria de Lima
```

Si tu repositorio es privado, GitHub pedirá usuario y un **token**, no tu contraseña. Créalo en GitHub en *Settings → Developer settings → Personal access tokens*, con permiso de solo lectura sobre el repositorio.

### 4. Configura los secretos

```bash
cp .env.prod.example .env.prod
sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 24)/" .env.prod
sed -i "s/^TYPESENSE_API_KEY=.*/TYPESENSE_API_KEY=$(openssl rand -hex 24)/" .env.prod
chmod 600 .env.prod
nano .env.prod
```

En `nano`, pega tu `ANTHROPIC_API_KEY`. La sacas en console.anthropic.com → *API Keys*; carga unos US$5 de crédito para empezar. Para guardar y salir: `Ctrl+O`, `Enter`, `Ctrl+X`.

Si prefieres Gemini (tiene capa gratuita): pon `LLM_PROVIDER=gemini-api`, tu `GEMINI_API_KEY` de Google AI Studio y el nombre del modelo Flash-Lite en `LLM_MODEL`.

### 5. Levanta todo

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
docker compose -f docker-compose.prod.yml --env-file .env.prod ps
```

Deben aparecer 5 servicios en estado `running`. Las tablas se crean solas la primera vez.

### 6. Prueba con datos demo

```bash
DC="docker compose -f docker-compose.prod.yml --env-file .env.prod"
$DC exec -T postgres psql -U ahorro -d ahorro < deploy/demo-data.sql
$DC run --rm indexer
chmod +x deploy/*.sh
./deploy/smoke-test.sh
```

Debe terminar en `7 OK, 0 con falla`. Luego abre `http://TU_IP` desde tu navegador o tu celular.

**Si algo falla**, mira los logs:

```bash
$DC logs --tail=50 api
$DC logs --tail=50 web
```

### 7. Prueba la IA (opcional; cuesta centavos)

El normalizador convierte títulos de productos en datos limpios: marca, tamaño y pack.

```bash
$DC exec -T postgres psql -U ahorro -d ahorro -c \
 "INSERT INTO listing (kid, retailer_id, module, title, title_hash, url, current_price)
  VALUES ('demo-a#99','demo-a','supermercado','LECHE GLORIA AZUL LATA 400GR X 6 UND', md5('ia'), 'https://example.com/x', 22.5)"
$DC run --rm normalizer
$DC exec -T postgres psql -U ahorro -d ahorro -c \
 "SELECT l.title, p.brand, p.name, p.content, p.unit, p.pack, l.price_per_unit
  FROM listing l JOIN product p ON p.id = l.product_id WHERE l.kid = 'demo-a#99'"
```

Deberías ver `Gloria | Leche evaporada | 400 | g | 6` y el precio por kilo.

### 8. Tu dominio con HTTPS

1. Compra el dominio (por ejemplo en punto.pe para `.pe`, o en Cloudflare o Namecheap para `.com`).
2. En el DNS, crea un registro **A** `@` → `TU_IP`. Opcionalmente crea otro **A** `www` → `TU_IP`.
3. En el servidor, cambia el dominio y reinicia Caddy:

```bash
sed -i "s/^DOMAIN=.*/DOMAIN=ahorro.pe/" .env.prod
$DC up -d caddy
```

Caddy obtiene el certificado HTTPS solo, en menos de un minuto. Abre `https://ahorro.pe`.

Si usas Cloudflare delante (CDN y protección gratis), pon el SSL de Cloudflare en modo **Full (strict)**.

### 9. Tiendas reales y automatización

1. Edita `services/scrapers/retailers.yaml`: activa una tienda con `enabled: true`. **Antes revisa sus términos de uso y su `robots.txt`.**
2. Agrega su dominio a `ALLOWED_RETAIL_HOSTS` en `.env.prod`.
3. Haz una ronda a mano:

```bash
mkdir -p backups
$DC build scrapers
./deploy/pipeline.sh
```

4. Si todo sale bien, borra los datos demo (sigue las instrucciones dentro de `deploy/demo-clean.sql`).
5. Programa las tareas automáticas:

```bash
crontab deploy/crontab
crontab -l
```

Desde ahora se extraen precios a las **5:00 y 13:00** (hora de Lima) y se hace un respaldo diario a las 3:30.

### 10. Respaldos fuera del servidor (importante)

Los respaldos quedan en `/opt/ahorro-pe-app/backups`, pero si el servidor se pierde, se pierden con él.
Las opciones más simples para guardar una copia fuera:
- Activa los **Backups** del proveedor. En Hetzner cuestan +20% del precio del servidor, unos €1 al mes.
- O copia la carpeta a tu PC de vez en cuando:

```powershell
scp -r root@TU_IP:/opt/ahorro-pe-app/backups C:\Users\Usuario\Documents\respaldos-ahorro
```

### 11. Actualizar después de cambios en el código

```bash
cd /opt/ahorro-pe-app
git pull
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
./deploy/smoke-test.sh
```

**Migraciones nuevas:** si agregas un archivo `apps/api/migrations/002_*.sql`, ejecútalo a mano. Docker solo ejecuta las migraciones la primera vez.

```bash
$DC exec -T postgres psql -U ahorro -d ahorro < apps/api/migrations/002_xxx.sql
```

---

## Cuándo pasar a Google Cloud

Pasa a la infraestructura de `infra/terraform` (Cloud Run, Cloud SQL, BigQuery) cuando se cumpla alguna de estas condiciones:
- el servidor pase de ~70% de CPU o RAM de forma sostenida;
- necesites alta disponibilidad (que no se caiga si falla un servidor);
- empieces a vender datos B2B y necesites BigQuery.

El código es el mismo. La diferencia es `EVENTS_BACKEND=pubsub` y el normalizador en modo push.
