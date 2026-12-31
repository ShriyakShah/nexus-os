# Jarvis CLI â€” Command Reference

_Generated from the curated command tree by `scripts/ci/gen_cli_reference.py` â€” do not edit by hand. Every mounted REST endpoint is additionally reachable via `jarvis api <tag> <op>`._

## auth

- `jarvis auth login --url --key` â€” Verify the key against the server and persist it for future calls.
- `jarvis auth logout` â€” Forget the saved credentials.
- `jarvis auth status --url --key` â€” Report whether the configured (or given) target is reachable.

## board

- `jarvis board achievements` â€” Show unlocked + locked achievements.
- `jarvis board bio` â€” Show the AI-generated bio.
- `jarvis board bio-regenerate --yes --dry-run` â€” Regenerate the AI bio.
- `jarvis board heatmap --days` â€” Show the activity heatmap cells.
- `jarvis board profile` â€” Show the profile (meta + people + review count).
- `jarvis board records` â€” Show personal records.
- `jarvis board summary --window-days` â€” Show personal totals + streaks over a window.

## brain

- `jarvis brain deep-model <model> --persist --yes --dry-run` â€” Set the mission worker's deep model.
- `jarvis brain list` â€” List configured brain providers (alias of status).
- `jarvis brain status` â€” Show configured providers and which one is active.
- `jarvis brain subagent-switch <provider> --persist --yes --dry-run` â€” Switch the mission-worker provider (e.g. Codex -> OpenAI).
- `jarvis brain switch <provider> --persist --yes --dry-run` â€” Switch the ACTIVE main brain provider (e.g. `jarvis brain switch openai`).
- `jarvis brain test <provider> --dry-run` â€” Test connectivity + auth for a provider.

## clis

- `jarvis clis check <name> --yes --dry-run` â€” Probe a CLI's binary + auth (refreshes its status).
- `jarvis clis connect <name> --json-body --yes --dry-run` â€” Connect a CLI's auth (oauth_cli flow or api_key).
- `jarvis clis disconnect <name> --yes --dry-run` â€” Remove a CLI's stored auth credentials.
- `jarvis clis install <name> --method --yes --dry-run` â€” Start an install job for a CLI (output streams in the desktop view).
- `jarvis clis list` â€” List all CLIs with status (connected, installed, version, 7-day usage).
- `jarvis clis show <name>` â€” Show one CLI (homepage, install methods, auth mode, secrets set).
- `jarvis clis usage <name>` â€” Show a CLI's recent usage history.
- `jarvis clis usage-stats <name>` â€” Show a CLI's aggregated usage stats (success rate, avg duration, top commands).

## commands

- `jarvis commands list` â€” List every registry command (id, endpoint, params, danger, UI section).
- `jarvis commands show <command_id>` â€” Show one command's full definition (params schema, voice aliases).

## computer-use

- `jarvis computer-use cancel <mission_id> --yes --dry-run` â€” Cancel one active run.
- `jarvis computer-use cancel-all --yes --dry-run` â€” Cancel every active run (queued and running).
- `jarvis computer-use list --limit` â€” List active and recent Computer-Use runs.
- `jarvis computer-use show <mission_id>` â€” Show one run: status, goal, exit code, final output.
- `jarvis computer-use start <goal> --timeout-s --yes --dry-run` â€” Start a desktop goal in the background; prints the mission id.

## conductor

- `jarvis conductor add --def --yes --dry-run` â€” Add a job from a Job JSON document.
- `jarvis conductor delete <job_id> --yes --dry-run` â€” Delete a job.
- `jarvis conductor list` â€” List Conductor jobs + a run summary.
- `jarvis conductor run <job_id> --yes --dry-run` â€” Manually trigger a job run.
- `jarvis conductor show <job_id>` â€” Show one job + recent runs.
- `jarvis conductor toggle <job_id> --enabled --yes --dry-run` â€” Enable or disable a job.

## config

- `jarvis config get <path>` â€” Get a config value by dotted path (control-key gated).
- `jarvis config language get` â€” Show the current reply language + the available options.
- `jarvis config language set <lang> --persist --yes --dry-run` â€” Set the reply language (hot-reloads, no restart).
- `jarvis config list` â€” List the mutable-settings allowlist (path, risk tier, restart needed).
- `jarvis config set <path> <value> --reason --yes --dry-run` â€” Set a mutable config value via the atomic write pipeline (destructive: --yes).

## contacts

- `jarvis contacts add --name --alias --relationship --email --phone --url --tag --organization --role --birthday --note --favorite --json-body --yes --dry-run` â€” Add a contact (field flags, or --json-body for the full record).
- `jarvis contacts delete <slug> --yes --dry-run` â€” Delete a contact.
- `jarvis contacts edit <slug> --name --alias --relationship --email --phone --url --tag --organization --role --birthday --note --favorite --json-body --yes --dry-run` â€” Edit a contact â€” only the given flags change (partial PATCH).
- `jarvis contacts export --out` â€” Export all contacts as vCard 3.0 (.vcf).
- `jarvis contacts import <file> --yes --dry-run` â€” Import contacts from a vCard file (merges, never clobbers).
- `jarvis contacts list` â€” List contacts.
- `jarvis contacts show <slug>` â€” Show one contact.

## costs

- `jarvis costs entries --days --provider --model --role --surface --search --sort --limit --offset` â€” The individual model calls behind the totals.
- `jarvis costs rates --days` â€” The rate card per model â€” and which models have no published rate.
- `jarvis costs summary --days --provider --model --role --surface --search` â€” Totals plus the breakdown by provider, model, role, surface and day.

## docs

- `jarvis docs list` â€” List documentation pages.
- `jarvis docs search <query>` â€” Search the docs.
- `jarvis docs show <slug>` â€” Show one doc page's body.
- `jarvis docs tree` â€” Show the Diataxis-grouped doc tree.

## friends

- `jarvis friends add --json-body --yes --dry-run` â€” Add a friend.
- `jarvis friends delete <friend_id> --yes --dry-run` â€” Delete a friend and their channels.
- `jarvis friends edit <friend_id> --json-body --yes --dry-run` â€” Edit a friend (partial).
- `jarvis friends list` â€” List friends with their channels.
- `jarvis friends message <friend_id> --text --yes --dry-run` â€” Send an outbound message to a friend (consequential â€” needs --yes).
- `jarvis friends messages <friend_id>` â€” Show the message thread with a friend.
- `jarvis friends show <friend_id>` â€” Show one friend (detail + channels + permission profile).

## frontier

- `jarvis frontier ack --yes --dry-run` â€” Acknowledge (dismiss) the pending frontier proposals.
- `jarvis frontier pending` â€” List proposed model upgrades awaiting acknowledgement.

## ide

- `jarvis ide archive-terminal <name> --restore --workspace --dry-run` â€” Hide a coding session from the chat list, or restore it.
- `jarvis ide close-terminals <names> --yes --dry-run` â€” Stop several coding agents and close their terminal panes.
- `jarvis ide move-terminal <name> <target_workspace> --workspace --beside --side --dry-run` â€” Move a terminal pane into another open workspace.
- `jarvis ide rename-terminal <name> <new_name> --dry-run` â€” Rename a running terminal pane without restarting its agent.

## local-models

- `jarvis local-models assistant benchmarks --refresh --provider` â€” Read the benchmark data used by the assistant.
- `jarvis local-models assistant diagnose --provider` â€” Start a guided diagnostic conversation.
- `jarvis local-models assistant health --provider` â€” Read the selected provider's local-model health.
- `jarvis local-models assistant session --provider` â€” Read the existing assistant session and its readiness.
- `jarvis local-models assistant setup --provider` â€” Start the existing guided setup conversation.
- `jarvis local-models assistant test --role --provider` â€” Run the setup test for all roles or the selected roles.
- `jarvis local-models catalog recommended --provider` â€” The curated shortlist ranked for this machine, with its review date.
- `jarvis local-models catalog search <query> --sort --capability --limit --provider` â€” Browse the library; offline is reported as a sentence, not a failure.
- `jarvis local-models catalog tags <name> --provider` â€” Every tag of one library model with size, quantization, context and fit.
- `jarvis local-models hf enable <state> --provider --dry-run` â€” Show or flip the Hugging Face browsing switch.
- `jarvis local-models hf files <user> <repo> --provider` â€” The .gguf files of one repository with quantization, size and fit.
- `jarvis local-models hf pull <user> <repo> --quant --provider --dry-run` â€” Start pulling hf.co/<user>/<repo>[:<quant>] through the normal pull path.
- `jarvis local-models hf search <query> --sort --limit --provider` â€” GGUF repositories on Hugging Face.
- `jarvis local-models models delete <name> --reassign --provider --yes --dry-run` â€” Remove a download from the server (refused while a role still uses it).
- `jarvis local-models models list --provider` â€” Every download with its facts, what is loaded, and the disk total.
- `jarvis local-models models show <name> --provider` â€” One download with the long facts (license, parameters, template).
- `jarvis local-models models unload <name> --provider --yes --dry-run` â€” Free the memory a loaded model holds; the next turn pays the load again.
- `jarvis local-models options clear <name> --provider --dry-run` â€” Drop the profile so the server's defaults apply again.
- `jarvis local-models options get <name> --provider` â€” The profile of one model as configured (empty when none).
- `jarvis local-models options set <name> <values> --provider --dry-run` â€” Replace the profile of a model with the given knobs (whole set).
- `jarvis local-models options suggest <name> --provider` â€” An advisory profile for this machine, with one reason per knob.
- `jarvis local-models roles list --provider` â€” Every role with its pick, what qualifies, and the recommendation.
- `jarvis local-models roles set <role> <model> --provider --dry-run` â€” Assign a model to a role (written through the config writers).
- `jarvis local-models server autostart <state> --provider --dry-run` â€” Show or flip "start the server with Jarvis" (fires only while local models are in use).
- `jarvis local-models server env-guide --os --provider` â€” Copyable per-OS commands for the server's environment variables.
- `jarvis local-models server log --lines --provider` â€” The last lines of the server log Jarvis writes when it starts the server.
- `jarvis local-models server status --provider` â€” Runtime picture plus what is loaded and how much disk the downloads take.
- `jarvis local-models server stop --provider --yes --dry-run` â€” Stop the server Jarvis itself started (never one started elsewhere).
- `jarvis local-models server test <base_url> --provider` â€” Probe a host before saving it: version and latency, or why it failed.
- `jarvis local-models server verify --provider` â€” Prove the setup works: the server, one real chat answer, one real embedding.

## marketplace

- `jarvis marketplace browse` â€” Show everything the community marketplace offers, and what you already have.
- `jarvis marketplace connect-pat <plugin_id> --token --yes --dry-run` â€” Connect a plugin with a personal access token.
- `jarvis marketplace connect-poll <plugin_id> <flow_id>` â€” Poll an in-progress OAuth connect flow.
- `jarvis marketplace connect-start <plugin_id> --yes --dry-run` â€” Begin an OAuth connect flow (prints the redirect URI + flow id).
- `jarvis marketplace disconnect <plugin_id> --yes --dry-run` â€” Disconnect a plugin.
- `jarvis marketplace install <item_id> --yes --dry-run` â€” Install a marketplace entry by name â€” skill, plugin or agent â€” and report it.
- `jarvis marketplace list` â€” List marketplace plugins + their connection status.

## mcps

- `jarvis mcps check <name> --yes --dry-run` â€” Health-check an MCP server (lists its tools).
- `jarvis mcps delete <name> --yes --dry-run` â€” Remove an MCP server.
- `jarvis mcps disable <name> --yes --dry-run` â€” Disable an MCP server.
- `jarvis mcps enable <name> --yes --dry-run` â€” Enable an MCP server.
- `jarvis mcps import-claude-desktop --yes --dry-run` â€” Import MCP servers from the Claude Desktop config.
- `jarvis mcps list` â€” List MCP servers + a summary.

## missions

- `jarvis missions approve-tool <mission_id> <trace_id> --yes --dry-run` â€” Approve one paused mission tool call and resume it.
- `jarvis missions cancel <mission_id> --yes --dry-run` â€” Cancel a running mission (kills its worker).
- `jarvis missions deny-tool <mission_id> <trace_id> --reason --dry-run` â€” Deny one paused mission tool call without executing it.
- `jarvis missions dispatch <prompt> --language --confirmed --yes --dry-run` â€” Dispatch a new self-healing mission â€” spawns a worker (destructive: --yes).
- `jarvis missions kill <worker_id> --yes --dry-run` â€” Hard-kill a worker process by id.
- `jarvis missions list --state --limit` â€” List missions (optionally filtered by state).
- `jarvis missions rerun <mission_id> --confirmed --yes --dry-run` â€” Re-dispatch a terminal mission's prompt as a new linked mission.
- `jarvis missions result <mission_id>` â€” Read a mission's signed outcome and actual deliverable contents.
- `jarvis missions show <mission_id>` â€” Show one mission with its events + verdicts.
- `jarvis missions tool-approvals <mission_id>` â€” List supervisor tool calls waiting for approval in a mission.

## outputs

- `jarvis outputs files <slug>` â€” List the artifacts a mission produced.
- `jarvis outputs graph <slug>` â€” Print a session's mission-map page (self-contained HTML node graph).
- `jarvis outputs list` â€” List output sessions (a mission's deliverable folders).
- `jarvis outputs open-with <slug> <path> --opener --yes --dry-run` â€” Open an artifact with a chosen editor (desktop only).
- `jarvis outputs openers` â€” List installed editors/apps that can open an artifact.
- `jarvis outputs plan <slug>` â€” Show a session's plan + steps.
- `jarvis outputs preferred-opener <opener> --yes --dry-run` â€” Get or set the default artifact opener.

## permissions

- `jarvis permissions open-settings <permission_id> --yes --dry-run` â€” Open the matching macOS privacy pane through LaunchServices.
- `jarvis permissions request <permission_id> --yes --dry-run` â€” Ask macOS for one permission through the same service the app uses.
- `jarvis permissions reset <permission_id> --bundle-id --yes --dry-run` â€” Forget what macOS recorded for PersonalJarvis, so it asks again on next use (macOS only).
- `jarvis permissions status --include-automation` â€” Show each macOS privacy permission and what is waiting on one. Never prompts.

## refresh

- `jarvis refresh` â€” Clear the cached API schema (next call re-fetches it).

## sessions

- `jarvis sessions command <session_id> <command> --arguments --request-id --yes --dry-run` â€” Run an explicit command in a Jarvis or agent chat.
- `jarvis sessions control <session_id>` â€” Read a chat's current work mode and persistent goal.
- `jarvis sessions delete <session_id> --yes --dry-run` â€” Delete a text conversation thread.
- `jarvis sessions latest-turn --session-id` â€” Show the latest persisted user transcript and its complete turn.
- `jarvis sessions list --days --limit` â€” List text + voice sessions, newest first.
- `jarvis sessions resume <kind> <session_id> --yes --dry-run` â€” Seed the brain from a past conversation to continue it in text.
- `jarvis sessions show <kind> <session_id>` â€” Show one conversation with its messages.
- `jarvis sessions speak <kind> <session_id> --yes --dry-run` â€” Start a voice session seeded from a past conversation (503 on headless).

## skills

- `jarvis skills catalog-install <name> --source-url --title --raw-url --yes --dry-run` â€” Install a skill from the catalog (lands as a draft).
- `jarvis skills catalog-search <query>` â€” Search the installable skill catalog.
- `jarvis skills commit --draft --yes --dry-run` â€” Commit a generated draft to disk (still state=draft until enabled).
- `jarvis skills create <intent> --name --trigger --schedule --language --yes --dry-run` â€” Author AND write a new skill in one step (the voice path's `create-skill`).
- `jarvis skills disable <name> --yes --dry-run` â€” Deactivate a skill.
- `jarvis skills draft <intent> --name-hint --category --trigger --schedule --language --yes --dry-run` â€” Generate a skill draft from an intent WITHOUT writing it (review, then `commit`).
- `jarvis skills enable <name> --yes --dry-run` â€” Activate a skill.
- `jarvis skills import <source> --yes --dry-run` â€” Install a skill from a local folder or a SKILL.md link.
- `jarvis skills list` â€” List all discovered skills.
- `jarvis skills reload --yes --dry-run` â€” Re-scan the skills directory.
- `jarvis skills show <name>` â€” Show one skill's detail.

## socials

- `jarvis socials add --json-body --yes --dry-run` â€” Add a social link.
- `jarvis socials delete <social_id> --yes --dry-run` â€” Delete a social link.
- `jarvis socials edit <social_id> --json-body --yes --dry-run` â€” Edit a social link (partial).
- `jarvis socials list` â€” List social links.

## system

- `jarvis system audio-devices --output --input` â€” List audio devices, or pick where the voice plays / which mic listens.
- `jarvis system restart --force --yes --dry-run` â€” Refuse a CLI restart; use the desktop UI's explicit Restart action.
- `jarvis system status` â€” Report server reachability + version (GET /api/control/auth/probe).

## tasks

- `jarvis tasks cancel <task_id> --yes --dry-run` â€” Soft-cancel a scheduled/running task.
- `jarvis tasks create --json-body --yes --dry-run` â€” Create + schedule a task from a TaskSpec JSON document.
- `jarvis tasks delete <task_id> --yes --dry-run` â€” Hard-delete a task (terminal states only, server-enforced).
- `jarvis tasks get <task_id>` â€” Show one task with its step timeline.
- `jarvis tasks list --state --limit` â€” List tasks (optionally filtered by state).

## telephony

- `jarvis telephony config` â€” Show the telephony config.
- `jarvis telephony outbound <to> --message --yes --dry-run` â€” Place a real outbound call (destructive: costs money; needs --yes).
- `jarvis telephony status` â€” Report telephony availability/status.

## version

- `jarvis version` â€” Print the jarvisctl version.

## wiki

- `jarvis wiki backfill --days --max-sessions --preview --yes --dry-run` â€” Backfill recent Realtime sessions through evidence-safe Wiki capture.
- `jarvis wiki health` â€” Show wiki subsystem health: bootstrap, last write, chain failures, backlog (spec A5).
- `jarvis wiki ingest <text> --source --dry-run` â€” Store a fact through the guarded Wiki curator.
- `jarvis wiki page <slug>` â€” Read a wiki page by vault path / slug.
- `jarvis wiki recall <query>` â€” Full-text search the wiki.
- `jarvis wiki reindex --preview` â€” Rebuild the wiki search index from the active vault.
- `jarvis wiki tree` â€” Show the vault folder tree + stats.
- `jarvis wiki vaults` â€” List the user's registered Obsidian vaults (connect picker, spec A6).

## workflows

- `jarvis workflows create --def --yes --dry-run` â€” Create a workflow from a WorkflowDef JSON document.
- `jarvis workflows delete <workflow_id> --yes --dry-run` â€” Delete a workflow.
- `jarvis workflows list` â€” List workflows + a run summary.
- `jarvis workflows run <workflow_id> --yes --dry-run` â€” Trigger a workflow run.
- `jarvis workflows run-history --workflow-id` â€” List workflow runs (optionally for one workflow).
- `jarvis workflows show <workflow_id>` â€” Show one workflow + recent runs.



