# Stage 2 - Containers

Two containers on one user-defined Docker network (`lm-app` + `lm-db`), data in the named volume `lm-pgdata`.
Host URL: **http://localhost:8082**

## Option 1 - Docker Compose

```bash
cd stage2-containers
cp .env.example .env            # then edit DB_PASSWORD
docker compose up -d --build
docker compose ps
curl http://localhost:8082/ready
```

## Option 2 - plain docker commands (no Compose)

```bash
DB_PASSWORD='ChooseLabPassw0rd' bash stage2-containers/docker_cli.sh
```

## Show that data survives (required evidence)

```bash
python3 tests/simulate_logins.py http://localhost:8082 --mode bruteforce --user alice --count 6
curl -s http://localhost:8082/api/stats                   # note "total"
docker rm -f lm-app lm-db                                 # remove BOTH containers (Compose: docker compose down)
docker volume ls | grep pgdata                            # the volume is still there
# start again (Compose: docker compose up -d   |   CLI: re-run docker_cli.sh) and compare:
curl -s http://localhost:8082/api/stats                   # same "total" -> data kept in the volume
```

## Inspect (so you can explain it)

```bash
docker image ls loginmonitor
docker network inspect lmnet | head -40         # Compose network is named loginmonitor_lmnet
docker exec lm-app getent hosts lm-db           # name resolution on the user-defined network
docker logs -f lm-app
docker stats --no-stream
```

To delete the data on purpose: `docker compose down -v` (Compose) or `docker volume rm lm-pgdata` (CLI).
