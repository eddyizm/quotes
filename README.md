# quotes
FastAPI quote app

## local development (no container build)

Run the app directly on your machine against a containerised Postgres — handy for quick changes without rebuilding the image each time. Requires Python 3.14.11 and podman.

```bash
# 1. create the venv and install the pinned dependencies
python3.14 -m venv env                 # use /usr/bin/python3.14 if 3.14 isn't on PATH
env/bin/pip install --upgrade pip
env/bin/pip install -r requirements.txt

# 2. run only Postgres (skip "pod create" if quote_pod already exists)
podman pod create -p 5432:5432 --name=quote_pod
podman pod start quote_pod
podman run -d --pod=quote_pod --name=postgres_db -v dbdata:/var/lib/postgresql/data \
  --env-file src/core/.env docker.io/postgres:latest

# 3. start the app from the repo root
env/bin/granian --interface asgi src.main:app --host 0.0.0.0 --port 8000
```

Use `src.main:app` with a **colon** — `app` is the FastAPI object in `src/main.py`, not a submodule, so `python -m src.main.app` will not work. Uvicorn works too:

```bash
env/bin/python -m uvicorn src.main:app --host 0.0.0.0 --port 8000
```

Notes:
- Settings come from `src/core/.env`. `POSTGRES_SERVER=localhost` works from the host because port 5432 is published on the pod.
- Dependencies use `psycopg2-binary`, so no `pg_config` / `libpq-dev` is needed locally.
- If you already have the `quote_pod` from the container setup below, just start `postgres_db` and skip step 2's `pod create` — the pod already publishes 5432.

## container set up
set up local pod, container and db.  
`podman pod create -p 8000:8000 -p 5432:5432 --name=quote_pod && podman pod start quote_pod`    

`podman build -t quote-app -f Dockerfile --ignorefile .dockerignore`  

`podman run -d --pod=quote_pod --name=postgres_db -v dbdata:/var/lib/postgresql/data  --env-file src/core/.env docker.io/postgres:latest`  

`podman run -d --pod=quote_pod --env-file src/core/.env --name=quote-app quote-app`

# Podman   

Set up pod to put all related app containers together, like docker compose.  Note mapped ports are only declared at the top level , rather the pod the containers are in.

// moving this pod building to a start up script

### create systemd services
Using the user flag, these generated files get stored here [podman docs](https://docs.podman.io/en/latest/markdown/podman-generate-systemd.1.html)  

These commands only work after having everything up and running. Which then need to be removed. 

`podman generate systemd --new --files --name quote_pod`

copy files

`mv -v *.service ~/.config/systemd/user/`

enable/disable
`systemctl --user enable pod-quote_pod.service`

enable linger  
`loginctl enable-linger $USER`

and start
`systemctl --user start pod-quote_pod.service`

check running
`systemctl --user --type=service --state=running`

## running jobs 

call scraper via container. Use this in the crontab job. 

`0 0 * * * podman exec quote-app python -m src.bin.scraper 2>&1 | logger -t quote-scraper`

and review cron logs `journalctl -t quote-scraper`

### check db in container

`psql -U $POSTGRES_USER $POSTGRES_DB`

### restore backup  
`gunzip -c ragingdharmaDbBackup_2025-04-25.sql.tar.gz | podman exec -i postgres_db psql -U root -d postgres`

### tests

Initital testing is against a local container postgres using `pytest` and only testing the open api endpoints atm. With the local dev setup above, run `env/bin/pytest` from the repo root — it uses `TestClient` and needs the Postgres container from step 2 (API tests hit the DB; some need seeded data).

TODO: test the jinja templates, test auth and protected routes.

