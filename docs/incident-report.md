# Incident Report: backend crashed on first start

Name: Adesina Moyinoluwa Moses (individual submission)

**Note on timing.** I hit this while testing on my laptop, before the VM deploy, and then fixed it. The fix is in the images I deployed to the VM (`f1eb1e3` and later).

---

## Symptom

I ran `docker compose up --build` for the first time. The app came up, but the backend logs showed:

- `[ERROR] Reason: Worker failed to boot.`
- `backend-1 exited with code 3 (restarting)`

Then it started again by itself and the site worked, so at first it looked fine. I only noticed because I read the logs. Evidence: screenshot `05-backend-first-boot-failure.png`.

## Investigation trail

1. **Looked at the container state with `docker compose ps`.** The backend had restarted, so something had crashed once.
2. **Read the logs with `docker compose logs backend | head -40`.** The traceback ended with `psycopg2.errors.UniqueViolation: duplicate key value violates unique constraint "pg_class_relname_nsp_index"`. It pointed at `init_db()` in `app.py`, on the `CREATE TABLE IF NOT EXISTS` line.
3. **My first guess was that the backend started before the database was ready.** That did not fit the log. A "not ready" problem shows a connection error, but here the backend had connected and run a query, and the error came back from Postgres itself. So I ruled that guess out.
4. **Checked how the backend starts.** gunicorn starts 2 workers, and each worker loaded `app.py`, which ran `init_db()`. Two workers tried to create the same table at the same moment.

## Root cause

gunicorn started two workers, and both ran the table-creation code at the same time. Postgres let one succeed and rejected the other with a duplicate-key error, which crashed the worker.

## Fix

I added `--preload` to the gunicorn command in `backend/Dockerfile`, so the app loads once, runs `init_db()` once, and then creates the workers.

```
CMD ["gunicorn", "--preload", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
```

**Proof.** The crash only happens when the table does not exist yet, so I tested on a fresh database: `docker compose down -v && docker compose up -d --build`. The logs showed a clean start with both workers booting, no "Worker failed to boot", and no `UniqueViolation`. All three containers were up. Evidence: `06-backend-after-fix.png`. The images I pushed afterwards (`f1eb1e3` and later) include the fix.

## Design reflection

My Phase 0 design made this failure harder to see. I set `restart: unless-stopped` so the app would recover from crashes, and it did, so the site looked healthy and the real error was hidden. If I had not read the logs, the same bug could have shipped to the VM, where a crash loop on first boot would be much harder to notice. My design also only had a health check on the database, not on the backend, so nothing flagged that the backend had failed once.

If I redesigned it, I would:
- add a health check to the backend (using `/api/health`) and make the frontend wait for it;
- move table creation into a separate one-off step instead of running it when every worker starts;
- watch for restarts, since a container that keeps restarting is a symptom and not a success.

Fixing the single line was the easy part. The design lesson is that recovery features can hide the problem you most need to see.
