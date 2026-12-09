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

## VM would not create: size not available (7 Dec, about 19:10 to 19:45)
- Create VM page showed: "This size is currently unavailable in uksouth for this subscription: NotAvailableForSubscription". Same in South Africa North.
- The default size (Standard_D2s_v3) was blocked and costs about $85 a month, so I wanted a small B-series one.
- In the size list the B-series rows (B1s, B1ls) were greyed out. "Find deployable options" said none were found. Tried more regions and B-series was blocked in all of them.
- Fix: found a small D-series size that was not greyed out (about 9 to 14 cents an hour). Used it in West Europe. The OS disk type was locked by the portal for this size, so I left the default.
- Cost control: the VM only bills while it runs, and I delete the resource group when I am done.

## Azure Cloud Shell command killed (7 Dec, about 19:17 to 19:37)
- Tried to check which sizes were allowed in each region with az vm list-skus in Cloud Shell. Got "Killed" twice.
- Cause: the command downloads the whole size list for a region, which was too much for Cloud Shell's memory, and the --size filter only applies after that. 
- Fix: stopped using Cloud Shell for this and checked the size picker in the portal instead.

## SSH command typed wrong (8 Dec, 21:52)
- Typed "azureuser20.108.48.233" and then "azureuser 20.108.48.233". Both gave "Could not resolve hostname".
- Cause: missing "@" between the user and the address.
- Fix: ssh -i ~/.ssh/formflow_azure azureuser@20.108.48.233

## Deploy did not run: pasted several commands at once (8 Dec, 22:09)
- Pasted a block of commands into the SSH session. The terminal added a hidden paste marker, so bash tried to run "[200~cd" and printed "command not found". The pull and start never ran, and deploy.log got a garbled line.
- Also checked the VM .env after, because the hidden password prompt and the pasted lines got mixed up.
- Fix: deleted deploy.log, rewrote the VM .env, and ran the commands one at a time. Waited for the prompt after logging in before pasting anything.
- Clean-clone test showed version f1eb1e3 instead of "local". Cause: I had run "export TAG=..." earlier in the same terminal, and it overrides .env. Fix: unset TAG, rebuild.
- Cleanup: ran "docker compose down -v" from the real project folder instead of the clone, which only deleted my local test database. Checked with docker ps -a that no clone-test containers were left. Lesson: put cd in the same command as the cleanup.