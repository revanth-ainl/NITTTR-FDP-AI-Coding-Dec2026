#!/bin/sh
# Stop and remove the container. The database in data/ is kept.
docker rm -f course-planner >/dev/null 2>&1 && echo "Stopped." || echo "Not running."
