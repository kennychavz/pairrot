#!/bin/bash
cd "$(dirname "$0")"
source .venv/bin/activate
python src/server/simple_endpoint.py
