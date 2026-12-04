# VEYORA deployment plan

The public synthetic demonstration is hosted separately on GitHub Pages. This plan covers a future deployment of the full server edition. See [public hosting and maintenance](RELEASE_HOSTING.md).

Release preparation is approved. The public runtime requires a selected authorized host that meets the no-card and no-charge constraints. See the [public hosting decision](RELEASE_HOSTING.md) for available paths.

## Recommended architecture

Use an existing authorized Linux host with Docker Compose, durable disks, and a HTTPS reverse proxy. Run one frontend, one API, one Celery worker, MySQL 8.4, and Redis. Keep MySQL, Redis, and the API behind the proxy or on the Docker network. Mount the same artifact volume into API and worker. This preserves the exact storage semantics of the tested stack. An existing host may avoid a new subscription, subject to its operator's networking, support, and backup requirements.

A managed alternative uses Vercel for Next.js and a container platform for the API and worker with MySQL and Redis. Vercel Hobby is for personal non-commercial use. Railway documents a no-card Free plan with limited usage, 0.5 GB RAM per service and a single 0.5 GB volume per project. Those limits are unsuitable as a guarantee for the full application, and separate per-service disks are insufficient for shared API/worker data. Use a verified shared filesystem or implement object storage before splitting those services across hosts. [Vercel Hobby terms](https://vercel.com/docs/plans/hobby) · [Railway pricing and resources](https://docs.railway.com/pricing/plans) · [Railway volume limits](https://docs.railway.com/volumes/reference)

## Repository and accounts

1. After approval, verify the authorized host, domain, and repository. Select an SMTP provider if one is available. Confirm quotas, network policy and costs before creating resources.
2. Review `git status --short`, `git log -1 --oneline`, and `git ls-files`. Check that local secrets, private data, Kaggle files, and runtime volumes are excluded. Configure a private repository remote only after approval.
3. If using Vercel, the project listing previously returned HTTP 403 for the default team scope. Select the intended team, obtain its team-access consent link through the Vercel connection, open the link and complete consent or SSO if required. Retry the original project lookup for the same scope. Verify the project root `apps/web` before importing source.

## Host and environment

On the approved host, keep secrets in the host's private environment file or secret store. Never copy development mail spools or test databases. Configure MySQL credentials using `MYSQL_PASSWORD` and `MYSQL_ROOT_PASSWORD`; use `DATABASE_URL` with verified TLS for a separately managed database. Set `VEYORA_SECURE_COOKIES=1` and `VEYORA_PUBLIC_ORIGIN=https://<your-domain>`. When an approved relay is available, set `VEYORA_SMTP_HOST`, `VEYORA_SMTP_PORT`, `VEYORA_MAIL_FROM`, and, when required, `VEYORA_SMTP_USER` and `VEYORA_SMTP_PASSWORD`. The checked-in compose.production.yaml reads SMTP secrets from the host environment or ignored .env file. Without a configured relay and sender, production sign-in stays available and password recovery explicitly returns an unavailable response. Keep `VEYORA_REDIS_URL` confined to API and worker. Set `VEYORA_DATA=/data` in both services and use a volume with access limited to those containers.

Use the same-origin Next.js rewrite for browser API traffic, with `VEYORA_API_URL` set at build time. The default Compose rewrite addresses `http://api:8000`. For Vercel the rewrite must target the approved HTTPS API origin. Verify Set-Cookie, CSRF and file downloads through the browser origin. Configure DNS and a TLS certificate at the reverse proxy. Route public HTTPS to the web service only, allow at least 11 MB request bodies at the proxy for uploads, and verify the database and broker have no published ports.

## Release sequence after approval

```sh
docker compose -f compose.yaml -f compose.analytics.yaml -f compose.production.yaml config --quiet
docker compose -f compose.yaml -f compose.analytics.yaml -f compose.production.yaml build
docker compose -f compose.yaml -f compose.analytics.yaml -f compose.production.yaml up -d mysql redis
docker compose -f compose.yaml -f compose.analytics.yaml -f compose.production.yaml run --rm api alembic upgrade head
docker compose -f compose.yaml -f compose.analytics.yaml -f compose.production.yaml up -d --wait
docker compose -f compose.yaml -f compose.analytics.yaml -f compose.production.yaml exec -T api alembic current
```

Run the same commands in staging first. If an override supplies SMTP or production settings, include it in every Compose command. Probe the API readiness internally and verify the public demo, registration, secure cookie flags, cross-workspace ownership, SMTP delivery, import, forecast, download and sign-out with dedicated synthetic accounts before directing traffic to the release.

## Operations

Monitor readiness, forecast age, failed tasks, container memory, volume usage, MySQL backups and SMTP delivery. Quiesce writes for paired database and artifact backups. Encrypt and retain the backups off-host, and validate a test restore before launch. Preserve previous image digests and use the previous application image only with a compatible schema. For incompatible migrations, restore into a separate environment and cut over after verifying the restored dataset and worker behavior. Use the [existing deployment notes](DEPLOYMENT.md) for the configuration and backup script details.


## Restore rehearsal procedure

Use a distinct Compose project and unused loopback ports so the fixture stack cannot overwrite an active database. Set unique credentials in the shell and use a known-good database dump and paired artifact archive. For a backup of an operational stack, quiesce all writes and jobs before capturing both files.

1. Start MySQL alone in the isolated project. Wait for its health check, copy in the SQL dump with Compose, and import it into the fresh veyora schema with the application database user.
2. Populate the isolated artifact volume from the paired archive with a disposable container, with network access disabled and the archive mounted read-only. Ensure the restored files are readable by the API and worker user.
3. Start the isolated API and worker. Verify Alembic head, read a known dataset and report as its authorized owner, and reload a known model against its SHA-256 and stored metadata.
4. Stop the isolated projects after recording results. Keep backups and temporary credentials on the operator's secure storage outside the tracked source. Repeat before production cutover and after schema or storage changes.
