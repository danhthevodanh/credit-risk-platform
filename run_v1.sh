#!/usr/bin/env bash
set -euo pipefail
python -m src.generator.generate_data
python -m src.ingestion.load_data
python -m src.features.build_features
python -m src.models.train_pd
python -m src.risk.calculate_ecl
