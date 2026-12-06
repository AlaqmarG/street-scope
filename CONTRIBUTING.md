# Contributing

Street Scope is a course project, so changes are reviewed on a best-effort basis.

## Set up

- Python 3.11+. There is no single environment file. Component 1 has `component1/requirements.txt`; the other components need `osmnx`, `folium` and `ultralytics`, among others (see each script's imports).
- Many scripts use hardcoded paths. Read the "Running it" section of the README first.
- The dataset and model weights are large. Do not commit new copies or re-add files you have downloaded. Keep them local or link to them.

## Checks

There are no automated tests or CI. Before opening a PR, run the script you changed (for example `python component4/main.py` from the repo root) and say what you ran in the PR.

## Branch and pull request flow

1. Fork or branch from `main`, for example `fix/edge-weights`.
2. Keep each PR to one change.
3. Open a PR against `main` and fill in the template.
4. A PR needs one approving review before it can merge. Resolve all review comments.

## Commit style

Short, plain messages in the imperative, often prefixed with the path or a type, as in the history:

- `component4/main.py: tidy up a bit`
- `chore: update readme`
