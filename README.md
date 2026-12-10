# FormFlow: Dockerized 3-tier app with CI/CD

Cloud & DevOps Bootcamp capstone. Name: Adesina Moyinoluwa Moses (individual submission).

FormFlow is a small contact-form app split into three containers, built and deployed to an Azure Linux VM by a GitHub Actions pipeline. Every image is tagged with the git commit that built it, so I can always say which version is running and go back to a good one quickly.

**Live (while the VM is running):** http://20.108.48.233 (port 80 only)

**Other documents:** [Design worksheet](docs/worksheet.md) | [Incident report](docs/incident-report.md) | [Raw incident notes](docs/incident-notes.md)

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
| `docs/` | Worksheet, incident report, notes, screenshots |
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

---

# Screenshots: what I built, in order

## 1. Tools ready
Docker works on my laptop, and my Azure subscription is active.

![Docker hello-world](docs/screenshots/01-docker-hello-world.png)
![Azure subscription active](docs/screenshots/02-azure-subscription-active.png)

## 2. The app running locally, and tier isolation
The form works at `localhost`. The backend on port 5000 cannot be reached from outside, which proves only the frontend is public.

![App running locally](docs/screenshots/03-local-app-running.png)
![Local tests: API works, port 5000 refused](docs/screenshots/04-local-tests.png)

## 3. A real bug found and fixed
The backend crashed once on first start because two gunicorn workers created the same table at the same time. The fix was `--preload`. Full write-up in the [incident report](docs/incident-report.md).

Before (crash in the logs):
![Backend first boot failure](docs/screenshots/05-backend-first-boot-failure.png)

After (clean start):
![Backend after the fix](docs/screenshots/06-backend-after-fix.png)

## 4. Code on GitHub, secrets kept out
I checked that `.env` is ignored before committing, and `.env.example` on GitHub only has placeholders.

![Git safety check](docs/screenshots/07-git-safety-check.png)
![Git commit](docs/screenshots/08-git-commit.png)
![Git push](docs/screenshots/09-git-push.png)
![GitHub repo](docs/screenshots/11-github-repo.png)
![.env.example with placeholders](docs/screenshots/12-github-env-example.png)

## 5. Versioned images on Docker Hub (no `latest`)
Both images are built with the commit ID as the tag and pushed.

![Docker Hub repositories](docs/screenshots/13-dockerhub-repos.png)
![Docker login](docs/screenshots/14-docker-login.png)
![Tagged build](docs/screenshots/16-build-tagged-images.png)
![Push output](docs/screenshots/17-push-output.png)
![Backend tags](docs/screenshots/18-dockerhub-tags.png)
![Frontend tags](docs/screenshots/38-dockerhub-frontend-tags.png)

## 6. The Azure Linux VM
Created with SSH key login only, and ports 80 and 22 open.

![SSH key created](docs/screenshots/19-ssh-key-created.png)
![VM review page](docs/screenshots/20-vm-create-review.png)
![Deployment complete](docs/screenshots/21-deployment-complete.png)
![VM overview](docs/screenshots/24-vm-overview.png)

## 7. Setting up the VM and deploying by hand
I logged in, installed Docker, copied the compose file and did the first deploy by hand, which gave me a known-good version to roll back to.

![SSH login](docs/screenshots/25-ssh-login.png)
![Docker on the VM](docs/screenshots/26-docker-on-vm.png)
![Compose file copied](docs/screenshots/27-compose-copied.png)
![First deploy](docs/screenshots/28-vm-deploy.png)
![App live on the public IP, port 80 only](docs/screenshots/29-app-live.png)

## 8. Secrets
Names only. The values are never shown.

![Docker Hub token list](docs/screenshots/22-dockerhub-token-list.png)
![GitHub secrets](docs/screenshots/23-github-secrets.png)

## 9. The CI/CD pipeline
A push builds, pushes and deploys automatically. The last step checks the live version and would fail the run if it did not match.

![Pipeline running](docs/screenshots/30-pipeline-running.png)
![Pipeline success](docs/screenshots/31-pipeline-success.png)
![App on the new version](docs/screenshots/32-app-new-version.png)

## 10. Rollback, performed for real
I rolled back from `4a28a58` to `f1eb1e3`. The deploy log shows both deploys and the rollback.

![Deploy log](docs/screenshots/33-deploy-log-before.png)
![Rollback result](docs/screenshots/34-rollback-after.png)
![App after rollback](docs/screenshots/35-app-rolled-back.png)

## 11. Works from a clean clone
I cloned the repo fresh, built it, and it ran.

![Clean clone](docs/screenshots/36-clean-clone-test.png)
![Clean clone in the browser](docs/screenshots/37-clean-clone-browser.png)

## Azure setup used

Resource group `rg-formflow`, VM `vm-formflow` (Ubuntu 24.04, Standard_D2als_v6, UK South), ports 80 and 22 open, SSH key login only. Docker installed with the official script.

## Teardown

Delete the resource group `rg-formflow` (removes the VM, disk, IP and network), revoke the Docker Hub token, delete the GitHub secrets, and delete the local `~/.ssh/formflow_azure` key pair.
