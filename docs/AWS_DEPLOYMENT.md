# Deploying TrustGuard to AWS

This guide describes a standard, low-ops setup. **It has not been executed by the author**; treat commands as a checklist and verify each step in your account. Costs apply.

## Target architecture

```
Route 53 -> ALB (HTTPS, ACM certificate)
              |-> ECS Fargate service: trustguard-frontend (Nginx, port 80)
                        |  /api -> service discovery name "backend"
              ECS Fargate service: trustguard-backend (port 8000)
                        |-> RDS PostgreSQL 16 (private subnets)
                        |-> ElastiCache Redis (private subnets)
                        |-> S3 bucket (optional, private, encrypted)
Secrets Manager: JWT_SECRET, DB password, API keys
CloudWatch Logs; (optional) Amazon Managed Prometheus/Grafana
```

Fargate keeps this simple. Move to EKS/Kubernetes only when you need it.

## One-time setup

1. **Region and network**: use a VPC with 2+ public subnets (ALB) and 2+ private subnets (tasks, RDS, Redis).
2. **ECR**: create repos `trustguard-backend` and `trustguard-frontend`.
3. **RDS**: PostgreSQL 16, private, encrypted, automated backups on, security group allowing 5432 only from the backend tasks.
4. **ElastiCache**: Redis 7, private, security group allowing 6379 only from the backend tasks.
5. **Secrets Manager**: create secrets for `JWT_SECRET` (48+ random chars), the DB password, and optional `SAFE_BROWSING_API_KEY`, `ANTHROPIC_API_KEY`, SMTP credentials.
6. **S3 (optional, for stored screenshots)**: block all public access, enable default encryption, add a lifecycle rule to expire objects (e.g. 30 days). Set `STORE_UPLOADS=true`, `S3_BUCKET`. Grant the **task role** (not access keys) `s3:PutObject` on `arn:aws:s3:::BUCKET/uploads/*`.
7. **ECS**: create a cluster and two Fargate services with task definitions:
   - backend: image from ECR, port 8000, 0.5 vCPU / 1 GB minimum, env vars from the table below, secrets injected from Secrets Manager, health check `GET /health`.
   - frontend: image from ECR, port 80. Nginx proxies `/api` to `http://backend:8000`, so enable **ECS Service Connect / Cloud Map** with the name `backend`, or edit `proxy_pass` in `frontend/nginx.conf` to your internal address.
8. **ALB + HTTPS**: request an ACM certificate, create an HTTPS listener forwarding to the frontend target group, redirect HTTP to HTTPS. Only the frontend is public.
9. **DNS**: point your domain to the ALB with Route 53.

### Backend environment

| Variable | Value |
|---|---|
| `ENVIRONMENT` | `production` |
| `DATABASE_URL` | `postgresql+psycopg2://USER:PASS@RDS_ENDPOINT:5432/trustguard` (build from the secret) |
| `REDIS_URL` | `redis://ELASTICACHE_ENDPOINT:6379/0` |
| `JWT_SECRET` | from Secrets Manager |
| `CORS_ORIGINS`, `FRONTEND_URL` | `https://your-domain` |
| `TRUST_PROXY` | `true` (traffic comes via Nginx which overwrites `X-Forwarded-For`) |
| `SAFE_BROWSING_API_KEY` | optional, enables real threat-intel checks |

> Security note: the ALB sits in front of Nginx. Nginx uses `$remote_addr` as the client IP, which would be the ALB's address. To rate-limit per real client, add `real_ip_header X-Forwarded-For; set_real_ip_from <ALB subnet CIDRs>;` to `nginx.conf`.

## CI/CD with GitHub Actions

`.github/workflows/deploy.yml` builds both images, pushes them to ECR and forces a new ECS deployment. It authenticates with **OIDC**, so no AWS keys live in GitHub.

1. In IAM, create an OIDC identity provider for `token.actions.githubusercontent.com`.
2. Create a role trusted by your repo (`repo:ORG/REPO:ref:refs/tags/v*` or the `production` environment) with permissions for `ecr:*` on the two repos and `ecs:UpdateService`, `ecs:DescribeServices`.
3. In GitHub, set repository **variables** `AWS_REGION`, `ECS_CLUSTER` and **secret** `AWS_DEPLOY_ROLE_ARN`; create an environment named `production` (add required reviewers if desired).
4. Run the workflow manually or push a tag such as `v1.0.0`.

The ECS task definitions should reference the `:latest` tags (or you can extend the workflow to register a new task definition revision with the commit SHA tag).

## First deployment checklist

- [ ] `https://your-domain/health` returns `{"status":"ok","cache":"redis"}` (via the backend, or check the target group health)
- [ ] Register a user and run a message/URL analysis
- [ ] Create an admin: `aws ecs execute-command ... python -m app.scripts.create_admin you@example.com --role admin`
- [ ] Confirm `/docs` and `/metrics` return 404 publicly
- [ ] RDS automated backups and deletion protection enabled
- [ ] Configure SMTP (e.g. Amazon SES) so password-reset emails are sent

## Monitoring

The backend exposes Prometheus metrics at `/metrics` (blocked at Nginx). Locally use `docker compose --profile monitoring up`. On AWS either run Prometheus/Grafana as separate ECS services in private subnets, or use Amazon Managed Service for Prometheus + Managed Grafana; scrape the backend's task IPs/Service Connect name on port 8000. A starter Grafana dashboard is in `monitoring/grafana/dashboards/`.

## Scaling

- Backend is stateless: raise the ECS service desired count and add target-tracking auto scaling on CPU.
- Redis is required once you run more than one backend task (shared rate limits and refresh-token denylist).
- Move OCR to a separate worker queue (SQS) if screenshot volume grows. This is the first piece worth splitting out.
- Before the first schema change, adopt Alembic migrations.

## Common errors

| Problem | Likely cause / fix |
|---|---|
| Tasks restart in a loop | Missing/short `JWT_SECRET` or wrong `DATABASE_URL`; check CloudWatch logs |
| 502 from ALB | Frontend task cannot resolve `backend`; configure Service Connect or fix `proxy_pass` |
| `psycopg2.OperationalError` | RDS security group does not allow the backend task security group |
| Workflow fails at "configure credentials" | OIDC trust policy `sub` does not match your repo/ref/environment |
| Screenshot upload 413 | ALB/Nginx body limit; Nginx allows 6 MB by default |
