# Release Notes Writer (Rovo agent, Forge)

Rovo agent for Jira that collects issues in a fix version and drafts grouped release notes
(New / Improved / Fixed, with unfinished issues listed separately). Issues labeled
`no-release-notes` are skipped.

- `npm test` runs unit tests for grouping and JQL building.
- Deploy: `.github/workflows/forge-deploy.yml`.
