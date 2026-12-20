> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 16. Section numbers are global; the index maps each one to its file.

## 16. Operations Runbook
What to do when something goes wrong. Each entry says how you notice, what to check and what to do. Add an entry for every alert you set up, before launch.
<!-- TEMPLATE: add the project's own entries (stuck jobs, failing integrations, data-quality alerts…). -->

**The site is down or returns errors**
- *Check:* `docker compose ps` for unhealthy services, the health endpoint, then the logs (`docker compose logs <service>`).
- *Do:* restart the unhealthy service; if the database is the cause, check disk space and connections before restarting it.

**The uptime monitor sends an alert**
- *Check:* which check failed. The main page alone points at the frontend or its host; the readiness route at the backend or its database; a route that reports on background work, at a worker that stopped finishing its cycles.
- *Do:* follow the matching entry here, and note the alert and its cause.
- *Service:* <!-- TEMPLATE: the monitoring service, its account owner, and the date it was set up. -->

**The server is short of disk or memory**
- *Check:* free disk (`df -h`, `docker system df`) and each service's memory against its limit (`docker stats --no-stream`).
- *Do:* remove old images, keeping the current and previous releases; check that log rotation and the retention runs happened (their daily log events); move old backups off the server. On a shared server, never touch another project's containers, volumes or files.

**A secret or key may have leaked**
- *Do:* generate a new value, update the environment variable, restart the services that use it, and check the audit log for actions you didn't take. Update every client that uses the key. If it was committed, removing it from Git doesn't make it private again; rotate it all the same.

**Too many failed sign-in or key attempts**
- *Do:* wait out the lockout window. If the attempts weren't yours, treat it as a possible attack and check the logs for that IP.

**Restore from backup**
- *Do:* stop the backend, restore the latest good backup, start the backend (it applies any newer migrations), and confirm the health endpoint and the main page. Record the restore. Test this procedure on a schedule.

**Releasing a merged change**
- *Do:* only with the owner's approval for this release (Section 11.2): back up, deploy the merged commit, check the health endpoint and the main page, and record what was released and when.
<!-- TEMPLATE: the project's release steps, or a link to its deployment guide. -->

**A deploy went wrong**
- *Do:* redeploy the previous release. Migrations should only add to the schema, so the previous release still runs against the newer database; a migration that removes something documents its rollback in its pull request.
