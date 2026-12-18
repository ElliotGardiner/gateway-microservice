For auth changes, commit the final edit and rebuild with `make jwt-up`.
Run `git rev-parse HEAD` and `git status --porcelain --untracked-files=all`
before and after running `make org-lint`, `make org-unit` and
`make test-jwt-audience-canary` as separate commands. Push only if all
pass, both status outputs are empty and HEAD is unchanged. Repeat after edits.
