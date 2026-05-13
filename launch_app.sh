#!/bin/bash
# Pragyan AI Launcher
# Clickable launcher for the Production Builder app

cd "$(dirname "$0")"

# Activate virtual environment
source .venv/bin/activate

# Launch the app
python3 launch.py

# Deactivate venv
deactivate