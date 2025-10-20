#!/bin/bash
cd "$(dirname "$0")"
source .venv/bin/activate
python src/client/simple_client.py
