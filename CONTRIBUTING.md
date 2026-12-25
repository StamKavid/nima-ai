# Contributing

## Local setup

```bash
sh scripts/install-just.sh
export PATH="$PWD/.tools/bin:$PATH"
just setup
just check
just audit
git switch -c feature/short-description
```

The project-local just 1.59.0 and secret-scanner installers support Linux x86_64.
On other platforms, install the pinned just version from its official distribution.
Historical verification reports retain the make commands actually run at the time;
current development and CI commands use just.

The bundled secret-scanner installer supports Linux x86_64. On another platform,
install Gitleaks 8.30.1 through its official distribution and run checks with
`just GITLEAKS=/path/to/gitleaks check`.

## Delivery

1. Review the capability map and active task list.
2. Write or update a bounded spec with acceptance criteria. Follow the installed
   spec skill's review gates for a new feature; the approved research direction
   does not automatically approve every implementation detail.
3. Break the feature into vertical slices, each with an observable outcome and
   explicit verification. Keep task dependencies visible.
4. Write a failing behavioral test, implement the smallest useful slice, and
   verify its failure paths. Configuration and prose do not need cosmetic tests.
5. Run local checks, review the staged diff, and make a focused conventional commit.
6. Open a pull request. Describe behavior, validation evidence, limitations, and
   rollback. Resolve material review findings and obtain authorization to merge.
7. Release only after staging validation and a documented rollback. Release
   automation is introduced with the first deployable service.

Use synthetic or anonymized fixtures with source provenance. Live government
APIs are opt-in smoke tests; they must not make ordinary CI depend on government
uptime. Raw source archives and investigation data stay outside Git.

## Commit identity

Use the actual contributor's verified GitHub email or GitHub noreply address,
configured locally for this repository. Claude Code sessions use the signed identity in
[AGENTS.md](AGENTS.md#git-identity) instead. For the owner's own commits:

```bash
git config --local user.name StamKavid
git config --local user.email 69797374+StamKavid@users.noreply.github.com
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
gh api user --jq .login
```

GitHub identifies a commit author from the commit email; this is separate from
the account authenticating a push or triggering Actions. Verify resolved author
and committer accounts after publishing the first commit. Never rewrite shared
history without reviewing its impact and obtaining authorization.

## Dependencies and skill updates

Update one dependency or related group at a time. Read release notes, review
the lockfile diff, and run checks. Keep third-party skill updates separate from
application changes and retain the MIT notice and provenance.
