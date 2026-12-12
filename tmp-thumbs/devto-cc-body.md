Claude Code guesses less when the repo tells it the rules. Out of the box it will read your code and do a decent job, but it doesn't know that `npm test` takes four minutes, that `legacy/` must never be edited, or that your team writes commit messages in a certain way. These are the files I set up first, in this order, with the smallest version of each that still pays off.

## 1. CLAUDE.md at the repo root

This is the file Claude Code reads at the start of every session. Keep it short and factual. Mine usually has four parts:

```markdown
# Project notes for Claude

## Commands
- Install: pnpm install
- Test one file: pnpm vitest run path/to/file.test.ts
- Full test suite is slow (4 min). Run single files while iterating.
- Lint: pnpm lint --fix

## Layout
- apps/web: Next.js front end
- packages/api: tRPC routers, one file per domain
- legacy/: old PHP admin. Read only. Never edit.

## Rules
- TypeScript strict. No `any` without a comment saying why.
- New API routes need a test in the same folder.

## Before you finish
- Run lint and the tests for the files you changed.
```

The "test one file" line alone saves a lot of waiting. If you only add one file today, add this one.

## 2. A couple of slash commands

Anything you type more than twice a week becomes a Markdown file in `.claude/commands/`. The file name is the command name, and `$ARGUMENTS` is whatever you type after it.

`.claude/commands/review-pr.md`:

```markdown
---
description: Review the current branch against main
---
Compare this branch with main. List real bugs first, then risky changes,
then style notes. Skip anything the linter already catches.
Focus on: $ARGUMENTS
```

Now `/review-pr auth changes` gives the same kind of review every time, and the whole team gets it once the file is committed.

## 3. settings.json with permissions

`.claude/settings.json` is shared with the team. I use it to allow the boring safe commands so Claude stops asking, and to block files it should never read:

```json
{
  "permissions": {
    "allow": [
      "Bash(pnpm lint:*)",
      "Bash(pnpm vitest run:*)"
    ],
    "deny": [
      "Read(./.env)",
      "Read(./.env.*)",
      "Read(./secrets/**)"
    ]
  }
}
```

Personal tweaks go in `.claude/settings.local.json`, which should stay out of git.

## 4. One hook that formats after every edit

Hooks run your own commands at fixed points. The one I always add runs the formatter after Claude edits a file, so diffs stay clean. Hooks get a JSON payload on stdin, and the edited path is in `tool_input.file_path`:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "jq -r '.tool_input.file_path' | xargs pnpm prettier --write"
          }
        ]
      }
    ]
  }
}
```

This goes in the same `settings.json`. Start with one hook. It is easy to add five and then wonder why every edit is slow.

## 5. A subagent for the job you keep delegating

Subagents live in `.claude/agents/`. Each one gets its own instructions and its own tool list, which keeps a narrow job from wandering. A test writer is a good first one:

```markdown
---
name: test-writer
description: Writes and fixes unit tests for a given file. Use after a feature change.
tools: Read, Edit, Bash
---
Write tests that match the style of the nearest existing test file.
Run only the test file you touched. Do not change source files;
if the source looks wrong, say so instead.
```

## 6. .mcp.json for the tools you already use

MCP servers let Claude Code read from GitHub, your database, your issue tracker and so on. A project-level `.mcp.json` is committed, so keep secrets out of it and use environment variables instead:

```json
{
  "mcpServers": {
    "github": {
      "type": "http",
      "url": "https://api.githubcopilot.com/mcp/",
      "headers": {
        "Authorization": "Bearer ${GITHUB_PAT}"
      }
    }
  }
}
```

Each person sets `GITHUB_PAT` in their own shell. Nobody's token ends up in the repo.

## How I check it works

After setting this up I run three small tasks in a fresh session: fix a lint error, add a test for one function, and run `/review-pr` on a real branch. If Claude uses the single-file test command, leaves `legacy/` alone and the formatter runs on its own, the setup is doing its job. If not, the fix is almost always a vaguer-than-needed line in CLAUDE.md.

---

If you would rather hand this off, I set up these files for your repo and test them on your code: [Claude Code setup on Fiverr](https://www.fiverr.com/yeogreenji/set-up-claude-code-for-your-repo-with-claude-md-commands-hooks-and-mcp). The snippets above are free to copy either way.

*I drafted this with AI help and checked every config against the Claude Code docs.*
