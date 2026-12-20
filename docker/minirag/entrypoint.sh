#!/bin/bash
set -e   # if error happen stop 

echo "Running database migrations....RMZ......"
cd /app/models/db_schemes/miniragDb/
alembic upgrade head
cd /app

echo "Starting FASTAPI Application........"
exec "$@"
