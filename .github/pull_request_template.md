## Summary

## Data and metrics

- [ ] NASA pins are unchanged, or the new digest is explained in `provenance/SOURCE.md`
- [ ] Synthetic rows stay labeled `is_synthetic`
- [ ] Metric definitions in `models/marts/_metrics.yml` match the README

## Test plan

- [ ] `make run` on DuckDB
- [ ] `sqlfluff lint models macros snapshots tests analyses`
- [ ] MetricFlow query for every headline metric

## Checklist

- [ ] No secrets, warehouse files, or the NASA zip
- [ ] Contracts and tests cover the grain I changed
- [ ] Docs lineage or metric notes updated if the model graph changed
