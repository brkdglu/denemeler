#!/bin/bash

echo "Waiting for Ignite to be ready..."
until docker exec ignite /opt/ignite/apache-ignite/bin/control.sh --user ignite --password ignite --activate; do
    echo "Waiting for Ignite node to start..."
    sleep 5
done

echo "Cluster activated"

echo "Waiting for SQL connection..."
until docker exec ignite /opt/ignite/apache-ignite/bin/sqlline.sh -u jdbc:ignite:thin://127.0.0.1/ -n ignite -p ignite -e "SELECT 1;" 2>/dev/null; do
  echo "Ignite is unavailable - sleeping"
  sleep 5
done

echo "Ignite is up! Executing DDL..."

# Run Schema SQL
docker exec ignite /opt/ignite/apache-ignite/bin/sqlline.sh -u jdbc:ignite:thin://127.0.0.1/ -n ignite -p ignite --run=/opt/ignite/apache-ignite/schema.sql

echo "Generating dummy data..."
python3 generate_data.py

echo "Copying data to container..."
docker cp data.sql ignite:/opt/ignite/apache-ignite/data.sql

echo "Loading dummy data (this may take a moment)..."
docker exec ignite /opt/ignite/apache-ignite/bin/sqlline.sh -u jdbc:ignite:thin://127.0.0.1/ -n ignite -p ignite --run=/opt/ignite/apache-ignite/data.sql

echo "Setup complete!"
