---
name: ad-pr-reviewer
description: >-
  Understand PR review comments, then edit the code or reply. Use when an issue
  has the status/Post-Review label (PR reviewed, comments left).
---

# Post-Review

Use Gitea MCP. The issue has `status/Post-Review`: the PR is reviewed and has comments. Handle each review comment.

## Steps

1. **Read.** `pull_request_read` `get_review_comments`. Keep each comment's id, path, line, and body.
2. **Branch.** `pull_request_read` `get`, then check out the PR head branch. If the worktree is dirty, stop and ask.
3. **Locate.** Open that path and line on the working branch.
4. **Question.** If it asks for a feasible approach and is not an action: investigate, then reply. Do not edit.
5. **Action.** If it asks for a concrete change: do it, verify, commit on this branch, then reply. Do not push unless asked.

## Commits

- One comment maps to one or more commits. Do not combine changes from several comments into one commit.
- `spotlessApply` is always its own commit. Do not mix it with a functional change.

## Reply

Post a new inline comment on the same file and line. It shows beside that line in Files. It is not a reply on the original thread.

- `pull_request_review_write`, method `create`, state `COMMENT`
- `commit_id`: PR head SHA
- `comments`: same `path`, and the same `new_line_num` or `old_line_num`. If the edit moved that line, use the new line of the same code.
- Do not use `reply_comment`. Do not resolve the thread.
- Start the body with which comment this answers (`Re: #<id>`). For an action, state the change and how it was verified. For a question, state the approach only.
