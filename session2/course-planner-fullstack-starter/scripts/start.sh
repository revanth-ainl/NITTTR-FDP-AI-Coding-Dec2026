#!/bin/sh
# Build the image and run the app on http://localhost:8000 (or PORT=8010 scripts/start.sh)
set -e
cd "$(dirname "$0")/.."
if [ ! -f .env ]; then
  echo "Missing .env: copy .env.example to .env and fill in the values." >&2
  exit 1
fi
mkdir -p data
docker build -t course-planner .
docker rm -f course-planner >/dev/null 2>&1 || true
docker run -d --name course-planner -p "127.0.0.1:${PORT:-8000}:8000" --env-file .env -v "$(pwd)/data:/app/data" course-planner >/dev/null
echo "Course Planner is running at http://localhost:${PORT:-8000}"
