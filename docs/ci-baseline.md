# CI Baseline

Measured on 2026-12-23, before any workflow was changed. Later CI changes are compared against
these numbers.

**Required checks take 48 seconds at p90. Pull requests take 7.7 hours at p50 to merge, and 98% of
that time passes before the `ready-to-merge` label is added.** Faster checks alone will not
noticeably shorten the time from open to merge.

## Scope and definitions

- **Window**: every workflow run created from 2026-11-23 to 2026-12-23 14:09 UTC (477 runs).
- **Pull requests**: the last 20 merged, #327 to #346.
- **Percentiles**: nearest rank, so every p50 and p90 is an observed value.
- **Wall time**: run `created_at` to `updated_at`, first attempts only.
- **Runner time**: job `started_at` to `completed_at`, summed over the jobs that got a runner.
- **Queue time**: job `created_at` to `started_at`.
- **PR feedback**: creation of the first CI run for a head commit to the completion of its last
  required check. Later runs for the same commit are not counted.

Source: the GitHub REST endpoints `actions/runs`, `actions/runs/{id}/jobs?filter=all` and
`issues/{number}/timeline`.

## Workflows

| Workflow | Trigger | Runs | Wall p50 | Wall p90 | Runner minutes |
| --- | --- | ---: | ---: | ---: | ---: |
| CI & Quality Checks | pull request | 170 | 0.8 min | 1.1 min | 317 |
| CI & Quality Checks | push to `main` | 2 | 0.7 min | 0.8 min | 4 |
| CodeQL (default setup) | 92 PR, 36 push, 4 scheduled | 132 | 0.8 min | 1.6 min | 246 |
| Claude Code Review | PR comment | 156 | 0.2 min | 0.8 min | 47 |
| Dependency Graph | dynamic | 8 | 0.8 min | 0.9 min | 6 |
| Dependabot Updates | dynamic | 5 | 0.9 min | 1.1 min | 4 |
| Dependency Update Check | weekly | 4 | 0.2 min | 0.3 min | 1 |

82 of the 156 Claude Code Review runs were skipped without using a runner.

## Jobs

| Job | Required | Run p50 | Run p90 | Queue p50 | Queue p90 |
| --- | --- | ---: | ---: | ---: | ---: |
| Ansible Linting | yes | 38 s | 44 s | 3 s | 7 s |
| Ansible Syntax Check | yes | 32 s | 37 s | 3 s | 7 s |
| Pre-commit Checks | yes | 18 s | 25 s | 3 s | 7 s |
| Secret Scanning | yes | 10 s | 16 s | 3 s | 8 s |
| Dependency Review | yes | 6 s | 9 s | 3 s | 7 s |
| PR Gatekeeper | no | 3 s | 5 s | 3 s | 7 s |
| CodeQL, actions | no | 39 s | 75 s | 3 s | 7 s |
| CodeQL, python | no | 45 s | 71 s | 3 s | 6 s |
| Claude review | no | 38 s | 47 s | 3 s | 7 s |

The two slowest required jobs spend most of their time installing packages:

- **Ansible Linting**: 27 s installing at p50, 6 s linting.
- **Ansible Syntax Check**: 24 s installing at p50. The check itself takes under 2 s.

## PR feedback

Over 76 head commits:

| Measure | p50 | p90 | Max |
| --- | ---: | ---: | ---: |
| Required checks | 44 s | 48 s | 54 s |
| Required checks and CodeQL | 46 s | 53 s | 71 s |

## Time from open to merge

| Phase | p50 | p90 | Max | Total |
| --- | ---: | ---: | ---: | ---: |
| Open to merge | 7.7 h | 15.4 h | 19.1 h | 156.7 h |
| Open to last Claude response before the label | 0.05 h | 9.8 h | 15.4 h | 42.8 h |
| That response to the `ready-to-merge` label | 2.2 h | 15.4 h | 18.6 h | 103.5 h |
| Label to merge | 1.2 min | 2.4 min | 71.1 min | 2.7 h |

The two middle rows cover 19 PRs, because #337 had no Claude response before its label.

For the 17 automated `sniderbot` PRs alone, open to merge is 8.6 h at p50 and 16.8 h at p90.

Two PRs took about 71 minutes from label to merge:

- **#335**: Ansible Linting failed, and the run was not repeated until 69 minutes later. This was the
  only failed required check in the window.
- **#336**: #337 merged one minute before the label was added. Branch protection requires an
  up-to-date branch, and #336 merged only after it got a new commit.

## Required checks

These are the checks that live branch protection on `main` requires. None of them may become
optional:

- Ansible Linting
- Ansible Syntax Check
- Dependency Review
- Pre-commit Checks
- Secret Scanning

Protection also requires an up-to-date branch, one approving review, resolved conversations and
linear history. It applies to administrators. The active ruleset on `main` adds no required checks: it
blocks deletion and force pushes, and requests a Copilot review.

Live settings differ from `infrastructure/__main__.py` and `PR_APPROVAL_PROCESS.md` in two places:

| Setting | Live | In code and docs |
| --- | --- | --- |
| PR Gatekeeper required | no | yes |
| Signed commits required | no | yes |

## Findings for later phases

- **Repeat runs**: 94 of the 170 PR runs tested a commit that already had a CI run. They used 179 of
  the 317 runner minutes. The workflow runs on every `labeled` event, and automation adds labels as
  it opens a PR. The run started by `ready-to-merge` is needed today, because it approves and merges.
- **Claude reviews cancel themselves**: all 58 cancelled review runs were cancelled when the review
  posted its own comment. That comment starts a new run in the same concurrency group, which cancels
  the first and is then skipped.
- **Pushes to `main` rarely run CI**: only 2 CI runs came from a push, because merges made with
  `GITHUB_TOKEN` do not start push workflows. Removing the push trigger would save almost nothing.
- **CodeQL uses GitHub's default setup**: `codeql.yml` is disabled, so editing it changes nothing.
- **The weekly update check failed all 4 times**: it fails by design when an update is available. The
  latest run reported newer versions of `remote_homeassistant` and Home Assistant.

## Comparing before and after

Measure both setups on the same day, against the same `main`:

1. Open the PR with a first commit that leaves the workflow unchanged, and collect several CI runs.
2. Push the workflow change as the next commit, before `main` moves, and collect the same number.
3. Compare the medians, not single runs.

The first step can also be a same-day re-run of a merged PR whose content matches `main`. Older runs are not
a fair comparison: their content differs, and install times change from day to day.

Single runs also vary with nothing changed. These are the six runs of one commit,
`94f8a30d2a38bb33c3e97a841fc2129ce276f064` (#340):

| Run | Linting | Syntax | Pre-commit | Secrets | Dependency Review |
| --- | ---: | ---: | ---: | ---: | ---: |
| 50485870626 | 40 s | 33 s | 16 s | 8 s | 4 s |
| 50485870709 | 43 s | 31 s | 21 s | 8 s | 7 s |
| 50485870969 | 39 s | 32 s | 23 s | 10 s | 4 s |
| 50485870983 | 38 s | 30 s | 17 s | 9 s | 8 s |
| 50485871628 | 33 s | 30 s | 17 s | 9 s | 7 s |
| 50486857704 | 40 s | 21 s | 21 s | 10 s | 8 s |

## Targets

Status: **agreed on 2026-12-23**.

| Measure | Baseline | Target |
| --- | ---: | ---: |
| PR feedback, required checks, p90 | 48 s | 30 s or less |
| Open to merge, p50 and p90 | 7.7 h and 15.4 h | Report only |

- **Feedback**: this needs faster installs in Ansible Linting, Ansible Syntax Check and Pre-commit
  Checks. The estimates below replay the 76 measured commits with shorter steps.
- **Open to merge**: this mostly measures the wait for a person to add the label, which CI changes do
  not affect. Report it before and after, even if it does not move.

| Estimated setup | p50 | p90 |
| --- | ---: | ---: |
| Today | 44 s | 48 s |
| Ansible installs cut to 5 s in both jobs | 23 s | 33 s |
| Also pre-commit's install cut to 2 s | 22 s | 29 s |
| Also its hook run cut to 4 s | 21 s | 27 s |

## Results

### Installing with uv (#352)

Measured on 2026-12-23, as five re-runs of each setup. **The median time to the last required check fell
from 49 s to 36 s. The 30 s target is not met yet.**

| Time to the last required check | Median | Slowest | Each re-run |
| --- | ---: | ---: | --- |
| Before (run 51411396324) | 49 s | 52 s | 47, 52, 46, 49, 49 s |
| After (run 51415263795) | 36 s | 46 s | 28, 36, 28, 46, 39 s |

| Job, median run time | Before | After |
| --- | ---: | ---: |
| Ansible Linting | 38 s | 17 s |
| Ansible Syntax Check | 34 s | 11 s |
| Pre-commit Checks | 16 s | 15 s |
| Secret Scanning | 9 s | 11 s |
| Dependency Review | 5 s | 5 s |

- **The rest is mostly waiting**: in the three "after" runs over 30 s, the last job to finish started 19 to
  23 s after the run did. In the other two it started after 11 to 12 s.
- **Caching pre-commit's hooks was tried and removed**: with the cache (run 51414250429) the median was 28 s
  and the slowest run 46 s. That lower median came from shorter waits, because Pre-commit Checks never
  finished last. In one of the five runs without the cache it did, and a cache would have saved about 7 s.
- **Five runs cannot show a p90**: check the target against normal PRs once enough have run.
