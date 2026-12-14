# tokest-report

Token estimates for a source tree, computed with a pluggable heuristic and
stored per file in SQLite so later runs can be compared.

```
python -m tokest docs/ --model heuristic-v1
```

## Development

```
python -m unittest discover -s tests
```
