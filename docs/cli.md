# CLI contract

Run `python3 check.py <fixture.json>` from the repository or pass the absolute path to `check.py`. Inputs are UTF-8 JSON objects up to 2 MiB. The [passing fixture](../examples/pass.json) and [finding fixture](../examples/finding.json) define the current project inputs. This is a pre-1.0 interface.

| Exit | JSON status | Meaning |
| --- | --- | --- |
| 0 | ok | No findings |
| 1 | findings | One or more observations need review |
| 2 | invalid_input | Input could not be evaluated |

The output contains a `findings` array. The negative fixture demonstrates `duplicate_execution`.

Supply `expected` and `observed` as arrays of offset-bearing timestamp strings. Each instant must fit the datetime range in UTC and the declared zone. The two offsets in a daylight-saving fold represent distinct instants. A local time in a gap is invalid.

Run `python3 scripts/benchmark.py` for 100 measured evaluator invocations against the checked-in negative fixture after one warm-up. Results are machine-specific. See R12 before comparing performance across systems.

## Schedule version 1

Run `python3 check.py examples/schedule.json`. The [example](../examples/schedule.json) lists all eight required keys. Mixing an explicit expected list into this mode is invalid.

- Use integer version 1, tzdb "2026c", one of UTC, Europe/Amsterdam, America/New_York, Asia/Tehran or Australia/Lord_Howe, and 1–4096 distinct local wall times in schedule (YYYY-MM-DDTHH:MM:SS). Resolution never falls back to the machine's zone files in this mode.
- Set gap to skip to omit nonexistent slots or reject to fail the entire input. Set fold to earlier, later or both to select by chronological instant. Unique slots always resolve once.
- Supply through in UTC (YYYY-MM-DDTHH:MM:SSZ). Resolve the policy before filtering by this inclusive cutoff. Include only completed observations through that instant, using the offsets for the selected zone. Future observations are invalid. For a fold between runs, a later-only occurrence becomes due at the second instant.
- The original offset-array format continues to use the host database. There is no recurrence generator or background scheduler.

Run `go run tests/vectors.go` from the repository root with Go 1.21+ to check the nine modern vectors independently. The Go test enumerates possible minute offsets in the fixture range, while Python uses both folds and round-trips each candidate. Neither uses the current time.
