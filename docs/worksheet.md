# Phase 0 Design Worksheet: FormFlow

Name: Adesina Moyinoluwa Moses (individual submission)  |  Repo: https://github.com/mosesdamola/formflow-capstone

I wrote this before building and updated the last section after, so it matches what I really did.

---

## 2.1 Tier boundaries

| Tier | What is inside | Who can reach it |
|---|---|---|
| Frontend (Nginx) | One HTML/JS form page and the Nginx config. It also forwards any request that starts with `/api/` to the backend. | The internet, on port 80 only |
| Backend (Flask + gunicorn) | The logic: it validates a form, saves it, and answers `/api/health` and `/api/version`. | Only the frontend, over Docker's private network |
| Database (PostgreSQL) | The saved form submissions, kept in a Docker volume so they survive a restart. | Only the backend |

**Why three containers and not one**
- I can change and redeploy one tier without touching the others. A text change on the page should not restart the database.
- If someone breaks into the frontend, they still cannot reach the database straight away.
- The brief says the app must be reachable on port 80 only. Because Nginx forwards `/api/` to the backend internally, the backend never needs a public port. I checked this: `curl localhost:5000` fails from outside (screenshot 04).

---

## 2.2 Versioning and tagging strategy

**How images are tagged.** Every image is tagged with the first 7 characters of the git commit that built it, for example `adedamolaa/formflow-backend:f1eb1e3`. The frontend and backend from the same commit share the same tag. I never push `latest`. A commit ID cannot be reused for different code, so a tag can never quietly change.

**How I know what is live.** Three checks, which should always agree:
1. The commit ID is baked into the backend image at build time. `GET /api/version` returns it, and the page footer shows it ("Running version: ...").
2. On the VM, `~/formflow/.env` holds the current `TAG=`, and `~/formflow/deploy.log` gets one new line for every deploy and rollback (time, tag, who or what triggered it).
3. The GitHub Actions run history shows which commit was deployed and when.

**Rollback procedure**
1. SSH into the VM and run `cat ~/formflow/deploy.log` to find the last known-good tag.
2. Set that tag in `.env`: `sed -i 's/^TAG=.*/TAG=<good-tag>/' .env`
3. Run `docker compose pull && docker compose up -d`.
4. Run `curl localhost/api/version` and check it shows the good tag. Open the site and check the footer too.
5. Add a ROLLBACK line to `deploy.log`.

**Why this works without a staging environment.** Old images stay on Docker Hub under their own tags, so going back is a pull, not a rebuild. It takes about ten seconds. The pipeline's last step also checks the live version after every deploy, which is my safety net in place of a second environment.

**A weak spot I know about.** Rollback restores the code, not the database. If a future version changed the database structure, going back may not be clean.

---

## 2.3 Secrets handling plan

None of these are written in a Dockerfile, in `docker-compose.yml`, or committed to the repo. `.env` is listed in `.gitignore`, and the repo only has `.env.example` with placeholders (screenshot 12).

| Secret | Where it lives |
|---|---|
| Database password (VM) | Only in `~/formflow/.env` on the VM, permissions 600. I typed it in at a hidden prompt, so it never went through GitHub. |
| Database password (my laptop) | Only in my local `.env`, which Git ignores. It is a different password from the VM one. |
| Docker Hub access token | GitHub Actions secret `DOCKERHUB_TOKEN` (read and write, expires in 30 days) |
| Docker Hub username | GitHub Actions secret `DOCKERHUB_USERNAME` |
| VM SSH private key | GitHub Actions secret `VM_SSH_KEY`. The key pair was made only for this project and is deleted when I tear down. |
| VM address and user | GitHub Actions secrets `VM_HOST` and `VM_USER` |

Only the names of the secrets appear in my screenshots (screenshot 23), never the values.

---

## What changed from my plan (and why that is fine)

- **A second compose file for the VM.** I added `docker-compose.prod.yml`. It only pulls images and has no `build:` sections, because the VM should run what the pipeline built and not build its own.
- **`--preload` on gunicorn.** I found a crash on the first start (see the incident report) and fixed it in the backend Dockerfile.
- **VM size.** I planned a small B-series VM, but my subscription blocked every B-series size in every region I tried (`NotAvailableForSubscription`). I used a small D-series size instead (`Standard_D2als_v6`), in UK South. The OS disk type was locked by the portal for this size, so I left the default.
- **Port 22 is open to all addresses.** GitHub's runners have no fixed IP, so I cannot limit SSH to one address. I reduced the risk with key-only login (no passwords) and a short-lived VM. In a real system I would use a self-hosted runner or Azure Bastion.
- **Docs-only pushes do not deploy.** I added `paths-ignore` for `docs/**` and `*.md` so screenshots and notes do not trigger a deploy.
