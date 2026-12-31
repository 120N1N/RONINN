# CORVUS Automated Ground-Truth Lab

This folder contains the isolated Docker Compose lab used by the automated
ground-truth harness. It is only for local Juice Shop and DVWA testing.

## Safety properties

- Both host ports bind to `127.0.0.1` only (`JUICE_SHOP_PORT`, `DVWA_PORT`).
- Containers run on an isolated, `internal: true` Docker network named
  `corvus-agt-lab-net`.
- Images are pinned to tags plus digests; there is no `latest` reference:
  - Juice Shop `v20.5.0` `sha256:c9fee339f833aafdcd7da115c9b99409f2766de5e2882f0267838efafbfedd09`
  - MariaDB `10.11.20` `sha256:c337adf7a93246ddfda55015e45c8c7a0c7cb04674e4fcde7f8c471dd4f1cf71`
  - PHP `8.2.37-trixie` `sha256:c920cf7866c427c21c203fb0e7b1b7996554761bd1c34e5ea646054723df2abb`
  - DVWA source commit `3cd38c444249e3a016fc203c79ecb68052283f54` (tag `v1.9`), built locally
- Credentials are read only from `lab/.env` at runtime. Only `.env.example`
  is tracked here; `.env` is never created or committed by the harness.
- Healthchecks gate oracle and scanner execution. No destructive or
  out-of-scope scanning is part of the lab.
- The lab helper refuses `reset` unless `--confirm-local-reset` is given.

## Setup

1. Install Docker Engine/Desktop with Compose v2 (`docker compose version`).
2. Copy the example and replace placeholders with unique local-only values:

   ```powershell
   Copy-Item experiments\automated_ground_truth\lab\.env.example experiments\automated_ground_truth\lab\.env
   # edit lab/.env and replace replace-with-... values
   ```

3. Validate and start the lab:

   ```powershell
   docker compose --project-directory experiments\automated_ground_truth\lab -f experiments\automated_ground_truth\lab\docker-compose.yml config --quiet
   docker compose --project-directory experiments\automated_ground_truth\lab -f experiments\automated_ground_truth\lab\docker-compose.yml up -d --wait
   ```

   Or use the harness:

   ```powershell
   python run_experiment.py --mode lab --apps both --scenarios 100
   python experiments\automated_ground_truth\lab\scripts\scenario_control.py health
   ```

4. DVWA first-run setup is attempted automatically by the entrypoint via
   `setup.php`. If the database tables were not created (for example because
   auto-setup was disabled), open `http://127.0.0.1:8081/setup.php` once and
   click **Create / Reset Database**, then verify `http://127.0.0.1:8081/login.php`.

## Commands

```powershell
python experiments\automated_ground_truth\lab\scripts\scenario_control.py status
python experiments\automated_ground_truth\lab\scripts\scenario_control.py health
python experiments\automated_ground_truth\lab\scripts\scenario_control.py up
python experiments\automated_ground_truth\lab\scripts\scenario_control.py down
# Destructive to lab volumes; explicit confirmation required:
python experiments\automated_ground_truth\lab\scripts\scenario_control.py reset --confirm-local-reset
```

## What is intentionally not automated here

- No public IP, external domain, SuaraPipa, or historical target is allowed.
- No container is started when Docker is absent; the harness reports
  `BLOCKED` instead of simulating a lab.
- No secrets are written into experiment evidence or manifests.
