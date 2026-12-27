# Alembic Migrations

This directory contains database migration scripts for the CyberAI project.

## Usage

### Create a new migration

```bash
cd backend
alembic revision --autogenerate -m "description of changes"
```

### Apply migrations

```bash
alembic upgrade head
```

### Rollback migrations

```bash
alembic downgrade -1  # Rollback one version
alembic downgrade base  # Rollback all migrations
```

### View current revision

```bash
alembic current
```

### View migration history

```bash
alembic history
```

## Migration Workflow

1. Make changes to models in `app/db/models.py`
2. Create migration: `alembic revision --autogenerate -m "description"`
3. Review the generated migration in `alembic/versions/`
4. Apply migration: `alembic upgrade head`
5. Test the changes

## Notes

- Always review auto-generated migrations before applying
- Test migrations on a development database first
- Backup database before applying migrations in production
- Migrations are versioned and can be rolled back if needed
