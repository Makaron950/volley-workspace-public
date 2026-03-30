# Security Policy

## Scope

This repository is public and should not contain:

- private VSM files
- private match videos
- machine-specific secrets or credentials
- hard-coded local paths that identify a workstation or user

Generated local state should stay outside tracked source files and within ignored folders
such as `runtime/`, `outputs/`, `data/generated/`, local `.env` files, and
`.streamlit/secrets.toml`.

## Reporting

If you discover a security issue or notice private data accidentally exposed in this
repository, do not open a public issue with the full details.

Instead, report it privately through GitHub contact channels associated with the
repository owner so the data can be removed or rotated first.

## Operational guidance

Before publishing changes, verify that:

- no credentials were added to source files or examples
- no private scouting exports, VSM files, or videos were committed
- local absolute paths are not present in tracked files
- generated outputs remain ignored by git
