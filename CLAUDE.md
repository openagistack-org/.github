# Claude Configuration

## Working rules for Claude

**Without asking, Claude may:**

- create branches, commit, and push feature branches
- open pull requests
- run tests and CI

**Claude asks first before:**

- merging
- tagging a release
- deploying
- deleting anything
- touching production

**When a detail is unspecified,** Claude picks the safe default, says which one it picked, and keeps going.

**When done,** Claude stops once the pull request is open and CI is green, and reports what changed, the pull request links, and what's left.
