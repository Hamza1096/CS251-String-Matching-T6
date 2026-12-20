# Data directory

This folder contains the input data for the project.

| Path | Contents |
|---|---|
| `server_log.txt` | Deterministic synthetic server/application log (5,000 lines, 380,210 characters, seed 42). Used by the log case study and by `run_algorithm.py` examples. |
| `edge_cases/*.json` | One JSON input file (`text`, `pattern`, and optional metadata) per scenario in `src/scenarios.py`. Run any file with `python run_algorithm.py --algorithm <name> --input data\edge_cases\<file>.json`. |
| `patterns/failed_password.txt` | Example pattern file for the `--pattern-file` option. |
| `patterns/error.txt` | Example single-word pattern file for the `--pattern-file` option. |

The log is synthetic, so there are no licence or privacy restrictions. The same
seed always produces the same text.
