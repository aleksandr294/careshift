---
name: git-conventional-commits
description: Create git commits following Conventional Commits 1.0.0. Use whenever committing changes or when asked for a commit message.
---

# Git commits (Conventional Commits 1.0.0)

## Format

```
<type>[optional scope][!]: <description>

[optional body]
```

- **type**: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`,
  `ci`, `chore`, `revert`.
- **scope** (optional): the area, for example `app`, `analytics`, `infra`,
  `openspec`.
- **description**: imperative mood, lowercase start, no trailing period, at
  most 72 characters.
- Add `!` and a `BREAKING CHANGE:` footer for a breaking change.

## Procedure

1. Work on a feature branch, never on `main`.
2. Look at `git status` and `git diff` before committing.
3. One commit, one purpose.
4. Stage files by path. Never stage `.env`, keys, tokens or other secrets.
5. Do not amend, force, or skip hooks. If a check fails, report it.
