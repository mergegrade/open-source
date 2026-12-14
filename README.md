# MergeGrade for open source

Public repositories get MergeGrade **free, with no application**. Install the GitHub App and
the next pull request gets its grade. On every plan, Free included:

- 30 scored pull requests a day across the account's public repositories (60 on Max), up to 25
  changed files scored each. Public pull requests never use the monthly count.
- The required check: set `gate.mode: required` in `.quality.yml` and make the MergeGrade
  check required to block merges below your bar.
- No form, no approval, no expiry, no card. Private repositories keep their plan's limits.

Details: https://mergegrade.dev/open-source

## Install

[Install MergeGrade](https://app.mergegrade.dev/install) on the account that owns the
repository. That's all.

## Measurement workflow

`.github/workflows/measure.yml` is the reusable workflow that measures test coverage and type
checks for MergeGrade. A repository calls it from its own `.github/workflows/mergegrade.yml`,
which MergeGrade's setup pull request links to; the GitHub App itself never writes workflows.
Pin it to a tag (`@v1`). It sends numbers, never code.

## Need more than 30 a day?

[Open an issue](../../issues/new?template=higher-limit.yml) about your project. Issues are
public; we ask for no email.

Until December 4, 2026 this repository took applications for a three-month program. That
program is gone: what it gave is now on for every public repository.
