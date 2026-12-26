# Tasks

Next steps for the "Now" items in the [plan](plan.md). Remove a step when it is done.

## E1: hand-check the 50-record sample

- [ ] Fill in an outcome for every row of the private worksheet, working from the originals.
- [ ] Explain each difference, then record the result without private values.

## E2: seven-day KIMDIS run

- [ ] Install one version that includes #286 and #287 before the run, and keep it until the run ends.
- [ ] Start a fresh paused policy, check it offline, then let the owner start the schedule.
- [ ] Record seven consecutive cycles and how late source changes behaved.
- [ ] Keep the original archives outside temporary containers.

## E0: Prefect and FastAPI upgrade

- [ ] Upgrade both together and update the container lock. #256 alone moves only FastAPI.
- [ ] Remove the `orjson` exception from `CONSTRAINTS.md` and the `audit` recipe, before 2027-01-25.

## M1: other dependency updates

- [ ] Merge or close #254 (`coverage`) and #255 (`markdown`).

## M2: protect `main`

- [ ] Add `main` to a ruleset that requires the CI checks and blocks force pushes. The active
  `protect-main` ruleset targets no branch.
- [ ] Decide on the approval rule first: the [prepared ruleset](../docs/repository-settings.md#maindev-protection-prepared-not-enforced)
  needs one independent approval, and a sole author cannot approve their own pull request.
- [ ] Confirm that GitHub reports rules for `main`.
