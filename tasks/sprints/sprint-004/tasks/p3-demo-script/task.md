# Task: Demo script

**Sprint:** `sprint-004`
**Created:** 2026-12-25

## Goal

`docs/demo_script.md` leads James through a demo of about 5 minutes: what to click, what to type, what appears and what to say. Every step was seen to work several times on the real model.

## Constraints & Context

- Steps from the sprint plan: factual question with sources, out-of-scope refusal, injection blocked with its line in the audit log, `basic` and `full` on the results page, Wi-Fi off and it still answers.
- The question guard is off by default (`security.query.refuse_injection`, rule 4). Changing the config by hand before a demo is easy to forget, so `./run.sh --demo` switches it on for that start only, through an environment variable. The default stays off.
- No change to how answers are found or written.
- Questions run as one chat, in the order of the script, because earlier messages change later answers (`docs/lessons.md`).
- Scores named in the script come from logged runs, with their source (rule 7).
- Trials use a temporary vector store and audit log, never James' own.

## Acceptance Criteria

- [x] `docs/demo_script.md` exists, has a mermaid diagram, and every command is in its own block with a label
- [x] Each question in the script gave a correct answer or the right refusal in at least 10 of 10 complete chats with `qwen2.5:7b`; the counts are in `notes.md`
- [x] After `./run.sh --demo` the injection question is refused and written to the audit log; after `./run.sh` the guard follows the config file. Tests cover on, off and not set
- [x] The whole script was walked through once in a real browser against the real app, and the texts it quotes match the page
- [x] The offline step was tried without network, or is listed as not tried in `handoff.md`
- [x] The script has a list of what to do when something goes wrong, and the known limits
- [x] README links to it; AGENTS.md (Env), `.env.example` and the setup guide name the new variable
- [x] `make check` exits 0

## Plan

1. Test, then add the environment variable; set it in `run.sh --demo`.
2. Try candidate questions in complete chats; keep only those that never failed.
3. Walk through in a browser.
4. Write the script and the links to it.

## Status

`done`

## Outcome

`docs/demo_script.md` has five steps for about 5 minutes. All four questions gave the described result in 10 of 10 complete chats, and the last one also without any network. `./run.sh --demo` switches the question guard on for that start.
