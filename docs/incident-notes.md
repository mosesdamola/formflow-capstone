# Incident Notes

Raw notes, written as things happen. Used later to write the final incident report.

## Small issues log
- 10:40 Edited .env.example instead of .env, so my real username and password ended up in the template that gets committed.
- Noticed it in a screenshot before any git commit.
- Fix: copied values to .env, restored placeholders in .env.example, checked with grep.
- Lesson: .env.example is committed, .env is not. Check which tab is open before saving.

## Backend crashed on first boot (races on table creation)
- 10:05 docker compose up showed "Worker failed to boot", backend exited with code 3 and restarted by itself.
- Checked docker compose logs backend. Error: UniqueViolation on pg_class_relname_nsp_index, raised inside init_db() at CREATE TABLE IF NOT EXISTS.
- Ruled out: database not ready. The backend did connect and run a query, and the error came from Postgres itself.
- Cause: gunicorn runs 2 workers and both ran init_db() at the same time, so both tried to create the same table.
- It looked fine afterwards only because the restart policy retried and the table now existed.
- Fix: added --preload to the gunicorn command in backend/Dockerfile so the app loads once (init_db runs once) before the workers are created.
- Proof: ran docker compose down -v to start with an empty database, then docker compose up -d --build. Logs show a clean start with no worker failure, and docker compose ps shows all three containers up (screenshots 05 and 06).