# tokest-report

Token estimates for a source tree, computed with a pluggable heuristic and
stored per file in SQLite so later runs can be compared.

```
python -m tokest docs/ --model heuristic-v1
```

Sample run against a small docs directory:

```
$ python -m tokest docs/ --model heuristic-v1 --json
{
  "root": "docs",
  "model": "heuristic-v1",
  "files": [
    {"path": "docs/api.md", "tokens": 118},
    {"path": "docs/guide.md", "tokens": 412}
  ],
  "total": 530
}
```

## How it works

The scanner walks the given path, skips `.git`, `__pycache__`, `.venv` and
`node_modules`, and keeps files with a known text suffix. Each file is read
once and handed to the selected heuristic, which returns an integer estimate.
Results print as a table, as JSON with `--json`, or land in SQLite with `--db`.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `path` | `.` | File or directory to scan |
| `--model` | `heuristic-v1` | Heuristic used for the estimate |
| `--db` | none | SQLite file that keeps per-file totals |
| `--json` | off | Emit the report as JSON |

Exit codes: `0` on success, `2` for a missing path or an unknown model.

## Models

- `heuristic-v1` blends character and word-piece density plus a line penalty.
- `chars4` is the plain four-characters-per-token rule.
- `words` counts word pieces and applies a 1.3 multiplier.

Adding a model means writing one function and registering it in
`tokest/estimator.py`.

## Storage

`--db` creates two tables: `estimates`, keyed by path and model, and `runs`,
which records the total for each invocation. Re-running the same model updates
existing rows instead of duplicating them.

## Development

```
python -m unittest discover -s tests
```

Clone and run from source:

```
git clone https://github.com/r-dosaaf/tokest-report
cd tokest-report && python -m unittest discover -s tests
```

## Limitations

Heuristics approximate byte-pair tokenizers; they do not load model
vocabularies. Counts are stable per model but not comparable across models.
Released under the MIT license.
