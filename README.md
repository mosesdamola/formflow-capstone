# FormFlow: Dockerized 3-tier app with CI/CD

Cloud & DevOps Bootcamp capstone. Name: Adesina Moyinoluwa Moses (individual submission).

FormFlow is a small contact-form app split into three containers, built and deployed to an Azure Linux VM by a GitHub Actions pipeline. Every image is tagged with the git commit that built it, so I can always say which version is running and go back to a good one quickly.

**Live (while the VM is running):** http://20.108.48.233 (port 80 only)

## Architecture

```
Internet --(port 80)--> [ frontend: Nginx ] --/api/--> [ backend: Flask ] --> [ database: PostgreSQL ]
                         only public tier               private network       private network, volume
```

| Folder / file | What it is |
|---|---|
| `frontend/` | HTML form, Nginx config, Dockerfile |
| `backend/` | Flask app, requirements, Dockerfile |
| `docker-compose.yml` | Runs all three locally (builds the images) |
| `docker-compose.prod.yml` | Runs on the VM (pulls images by tag) |
| `.github/workflows/deploy.yml` | The CI/CD pipeline |
| `docs/worksheet.md` | Phase 0 design worksheet |
| `docs/incident-report.md` | Incident report |
| `docs/screenshots/` | Screenshots of every step |
| `.env.example` | Template for secrets (the real `.env` is not in the repo) |

Only the frontend publishes a port. The backend and database have no `ports:` entry, so they cannot be reached from outside.

## Run it locally

```bash
cp .env.example .env      # then edit DOCKERHUB_USER and DB_PASSWORD
docker compose up --build
```
Open http://localhost. The footer shows the running version (`local` here).

## How versioning works

- Images are tagged with the 7-character commit ID, for example `adedamolaa/formflow-backend:f1eb1e3`. No `latest` tag is ever pushed.
- `GET /api/version` and the page footer show the running version.
- `~/formflow/deploy.log` on the VM records every deploy and rollback.

## CI/CD pipeline

On every push to `main` that changes code (docs and `.md` changes are ignored), `.github/workflows/deploy.yml`:
1. sets the tag to the short commit ID;
2. builds and pushes both images to Docker Hub with that tag;
3. copies the compose file to the VM and SSHes in to set `TAG`, pull, and restart;
4. writes a line to `deploy.log`;
5. checks `/api/version` on the live site and fails the run if it does not show the new tag.

Secrets used (names only): `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `VM_HOST`, `VM_USER`, `VM_SSH_KEY`. The database password lives only in `~/formflow/.env` on the VM.

## Rollback

On the VM:
```bash
cat ~/formflow/deploy.log                                   # find the last good tag
cd ~/formflow && sed -i 's/^TAG=.*/TAG=<good-tag>/' .env
docker compose pull && docker compose up -d
curl -s localhost/api/version                               # confirm
echo "$(date -u +%FT%TZ) ROLLBACK to <good-tag>" >> deploy.log
```
I did this once for real, from `4a28a58` back to `f1eb1e3`: see `docs/screenshots/34-rollback-after.png` and `35-app-rolled-back.png`.

## Azure setup used

Resource group `rg-formflow`, VM `vm-formflow` (Ubuntu 24.04, West Europe), ports 80 and 22 open, SSH key login only. Docker installed with the official script.

## Screenshots, in order

| # | What it shows |
|---|---|
| 01-02 | Docker working, Azure subscription active |
| 03-06 | App running locally, isolation test, backend crash and fix |
| 07-12 | Git safety check, commit, push, GitHub repo, `.env.example` placeholders |
| 13-18 | Docker Hub repos, login, tagged build, push, tags (no `latest`) |
| 19-23 | SSH key, VM creation, deployment complete, token list, GitHub secrets |
| 24-29 | VM overview, SSH login, Docker on the VM, compose copied, manual deploy, app live |
| 30-32 | Pipeline running, pipeline success, app on the new version |
| 33-35 | Deploy log, rollback result, app after rollback |

## Teardown

Delete the resource group `rg-formflow` (removes the VM, disk, IP and network), revoke the Docker Hub token, delete the GitHub secrets, and delete the local `~/.ssh/formflow_azure` key pair.
