# Contributing

Bug reports and pull requests are welcome. Keep each submission to one topic, and describe what
you did, what you expected and what happened instead.

## Development setup

The project uses [mise](https://mise.jdx.dev) for the toolchain and [uv](https://docs.astral.sh/uv/)
for dependencies. The suite runs on SQLite; PostgreSQL is optional.

```shell
mise trust
mise run bootstrap      # install dependencies into .venv
mise run test           # pytest with coverage on SQLite, then the JavaScript tests in node
mise run test-postgres  # pytest against PostgreSQL
mise run test-browser   # install Chromium, then the browser tests
mise run test-all       # the Python and Django matrix via tox
mise run lint           # pre-commit, including ty and Ruff
mise run check          # ruff and ty alone, on tracked and untracked files
mise run messages       # update and compile the German catalogue
mise run build-docs     # the Sphinx docs, failing on any warning
mise run serve-docs     # the docs on a local server, rebuilt on change
mise run demo           # the demo project on localhost:8000
```

The catalogue tests need GNU gettext (`msgfmt`, `msgcmp`).

`mise run test-postgres` connects to the local Unix socket as the current user and needs the
CREATEDB privilege. Set `POSTGRES_HOST`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_PORT` or
`POSTGRES_DB` to use another server.

## Changes

- Write a failing test first, then the change.
- Use [Conventional Commits](https://www.conventionalcommits.org/) for commit messages.
- After adding or changing a text, run `mise run messages` and translate the new entries.
- Add an entry to the `## Unreleased` section of `CHANGELOG.md` for every user-visible change.
  Entries are grouped under `### 💥 Breaking Changes`, `### 🚀 Features`, `### ⚠️ Deprecations`,
  `### 🐛 Bug Fixes` and `### 📚 Documentation`. A bold sentence names the change; details follow.

## Releases

Rename `## Unreleased` in `CHANGELOG.md` to the version and date, commit, and push a tag such as
`v0.1.0`. The release workflow runs the test workflow, publishes to TestPyPI, then PyPI, and
creates a signed GitHub release with that changelog section.
