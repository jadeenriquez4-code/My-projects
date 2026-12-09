#!/usr/bin/env sh
set -eu
python -m ml.pipeline
alembic upgrade head
python -m backend.seed
