# Production deployment baseline

Use an immutable runtime image and external PostgreSQL. The web process serves
requests; the release operator applies migrations once before starting or
scaling the new web processes. See [ADR 0007](adr/0007-production-deployment-contract.md).

Inject `DEBUG=False`, `SECRET_KEY`, `ALLOWED_HOSTS`, `DATABASE_URL`, and
`CSRF_TRUSTED_ORIGINS` in the deployment environment. Configure PostgreSQL TLS
for the provider. Production also requires a task backend other than the
development-only immediate backend. The reference Compose file starts only
web; configure worker, scheduler, realtime, ingress, monitoring, and backup
processes separately as required by the deployment.

## Release order

1. Run `just check-deploy` with release settings and review the migration plan.
2. Verify a backup checkpoint or managed restore point before schema changes.
3. Use `just prod-build` to build the immutable release image.
4. Run `just deploy-migrate` once from that image. If it fails, do not start the
   new web processes. Triage the failure and assess the state of the schema.
5. Use `just deploy` to start the web process; start each enabled external
   process with its deployment platform.
6. Run the unauthenticated web health probe (`GET /dashboard/login/`) and
   capability-specific smoke tests. Login alone does not prove database write
   readiness or worker health.
7. Monitor logs and error rates through the release stabilization window.

## Operational handoff

Record the image identifier, backup checkpoint, latest restore-drill result,
rollback compatibility decision, monitoring owner, escalation contact, and
smoke results in the deployment team's records, not in this repository.
Keep credentials, raw payloads, and identifiable customer data out of logs.

If rollback is necessary, check whether the previous image works with the
current schema before returning traffic to it. For an irreversible or
incompatible migration, choose a forward fix or follow the approved restore
procedure. Test restoration on an isolated target before using production data
for recovery. The recovery verification record should cover database
connectivity, migration consistency, application boot, the unauthenticated
health probe, authorization, and monitoring through the stabilization window.

[Repository checks](repository-checks.md) use disposable infrastructure. They
do not replace production credentials and configuration, a restore drill, or
monitoring and alert verification.
