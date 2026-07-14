# Deployment Guide

## Docker Compose (Recommended for Development/Staging)

```bash
cp .env.example .env
docker-compose up -d
docker-compose logs -f backend
```

## Production Deployment

### Environment Variables

All variables from `.env.example` must be set. Critical production settings:

- `APP_ENV=production`
- `DEBUG=false`
- `SECRET_KEY` and `JWT_SECRET_KEY` — generate with `openssl rand -hex 32`
- Database credentials for managed PostgreSQL
- At least one LLM provider API key

### AWS Deployment

1. **ECS/Fargate**: Deploy backend, celery-worker, frontend containers
2. **RDS**: PostgreSQL 16
3. **ElastiCache**: Redis 7
4. **EC2 or managed Qdrant Cloud**: Vector database
5. **DocumentDB or MongoDB Atlas**: MongoDB
6. **ALB + NGINX**: Load balancing and SSL termination
7. **S3**: Document upload storage (configure `UPLOAD_DIR` or use S3 adapter)

### Azure Deployment

1. **Container Apps**: Backend and worker services
2. **Azure Database for PostgreSQL**
3. **Azure Cache for Redis**
4. **Static Web Apps**: Frontend
5. **Application Gateway**: SSL and routing

### Railway / Render

1. Connect GitHub repository
2. Set environment variables in dashboard
3. Deploy backend as web service
4. Deploy Celery worker as background worker
5. Deploy frontend as static site
6. Add PostgreSQL and Redis plugins

### Health Checks

- Backend: `GET /health`
- Metrics: `GET /metrics` (Prometheus)
- Grafana dashboards at port 3000

### Scaling

- Backend: Horizontal scaling behind load balancer
- Celery workers: Scale based on queue depth
- Qdrant: Cluster mode for large vector collections
- Redis: Sentinel or Cluster for HA
