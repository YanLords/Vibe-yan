# Mistral Vibe

[![PyPI Version](https://img.shields.io/pypi/v/mistral-vibe)](https://pypi.org/project/mistral-vibe)
[![Python Version](https://img.shields.io/badge/python-3.12%2B-blue)](https://www.python.org/downloads/release/python-3120/)
[![CI Status](https://github.com/mistralai/mistral-vibe/actions/workflows/ci.yml/badge.svg)](https://github.com/mistralai/mistral-vibe/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/mistralai/mistral-vibe)](https://github.com/mistralai/mistral-vibe/blob/main/LICENSE)

```
██████████████████░░
██████████████████░░
████  ██████  ████░░
████    ██    ████░░
████          ████░░
████  ██  ██  ████░░
██      ██      ██░░
██████████████████░░
██████████████████░░
```

Mistral Vibe is an open-source coding agent for your terminal. Describe what you want, and it reads your code, edits files and runs commands, asking before it does anything risky.

**Read the [documentation](https://docs.mistral.ai/vibe/code/overview) to learn more.**

## Get started

Install Vibe on macOS or Linux:

```bash
curl -LsSf https://mistral.ai/vibe/install.sh | bash
```

On Windows, install [uv](https://docs.astral.sh/uv/) first:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then, in a new terminal:

```powershell
uv tool install --python 3.14 mistral-vibe
```

If you already use uv, `uv tool install --python 3.14 mistral-vibe` works on any platform.

Once installed, run `vibeyan` in your project and sign in with your Mistral account or an API key. Type `/help` to see every command.

<details>
<summary>Install troubleshooting</summary>

If a new terminal says `vibeyan` is not found, run `uv tool update-shell` and open a new terminal.

`--python 3.14` keeps uv off Python versions some of Vibe's dependencies don't ship wheels for yet, such as 3.15. uv downloads Python 3.14 if you don't have it. If an existing install hangs or fails while upgrading, the install is likely running on such a Python version; reinstall it on 3.14 with `uv tool install --force --python 3.14 mistral-vibe`.

Vibe needs a GIL-enabled build of Python 3.12 or later. If uv still picks a free-threaded (no-GIL) Python and the install fails, use the GIL build of Python 3.14:

```bash
uv python install cpython-3.14
uv tool install --python cpython-3.14+gil mistral-vibe
```

</details>

### Providers and Models

Vibe is not tied to a single provider. It can call any OpenAI-compatible, OpenAI
Responses, or Anthropic Messages endpoint. A **provider** says where and how to
call it; a **model** says which provider serves it. Both live in `config.toml`
and merge by name, so a project file adds to your user file.

```toml
[[providers]]
name = "my-gateway"
api_base = "https://gateway.example.com/v1"
api_key_env_var = "MY_GATEWAY_API_KEY"
api_style = "openai"

[[models]]
name = "some-model-id"     # the id sent to the API
provider = "my-gateway"
alias = "gw"               # what you type in `/model`
display_name = "My Gateway"
input_price = 1.0          # USD per million tokens
output_price = 3.0
```

`backend` selects the transport: `"mistral"` uses the native Mistral SDK, while
`"generic"` (the default) uses HTTP adapters chosen by `api_style`.

`api_style` decides both the path appended to `api_base` and the auth header:

| `api_style` | Path appended to `api_base` | Auth header |
| --- | --- | --- |
| `openai` (default) | `/chat/completions` | `Authorization: Bearer` |
| `reasoning` | `/chat/completions` | `Authorization: Bearer` |
| `openai-responses` | `/responses` | `Authorization: Bearer` |
| `anthropic` | `/v1/messages` | `x-api-key` |
| `vertex-anthropic` | `/v1/messages` | Google ADC token |

> [!IMPORTANT]
> `api_base` is concatenated with that path verbatim. Because the Anthropic
> adapter appends `/v1/messages` itself, an Anthropic-style provider sets
> `api_base` **without** a trailing `/v1` — `https://opencode.ai/zen/go`, not
> `https://opencode.ai/zen/go/v1`.

Provider values are literal: `config.toml` does not expand environment
variables. Secrets therefore reach a request only through `api_key_env_var`, and
`extra_headers` is for non-secret headers.

#### OpenCode Go

Vibe ships [OpenCode Go](https://opencode.ai/docs/go/) presets, so an API key is
all you need:

```bash
export OPENCODE_API_KEY="your_opencode_api_key"
vibeyan --model kimi-k2.7-code
```

OpenCode Go serves one catalogue over three API families under a single key, so
the preset declares three providers that share `OPENCODE_API_KEY`:

| Provider | `api_style` | Models |
| --- | --- | --- |
| `opencode-go` | `openai` | GLM-5.3(-Flash)/5.2, Kimi K3 / K2.7 Code / K2.6, LongCat, DeepSeek V4, MiMo, Hy3, … |
| `opencode-go-responses` | `openai-responses` | Grok 4.7/4.6, GPT 6 Luna, GPT 5.6 Luna, Muse Spark |
| `opencode-go-anthropic` | `anthropic` | Qwen3.8 Max/Flash, Qwen3.7 Plus, MiniMax M3/M2.7 |

Each model's OpenCode Go id doubles as its alias, so `/model kimi-k2.7-code`
selects Kimi K2.7 Code. Run `/model` to browse them all, or read the catalogue at
`https://opencode.ai/zen/go/v1/models`.

OpenCode Go asks agent clients to identify themselves with their own User-Agent
rather than a generic SDK name. Vibe sends its own by default; if the gateway
throttles you, pin one per provider:

```toml
[[providers]]
name = "opencode-go"
api_base = "https://opencode.ai/zen/go/v1"
api_key_env_var = "OPENCODE_API_KEY"
api_style = "openai"
extra_headers = { "User-Agent" = "vibeyan/2.25.8" }
```

OpenCode Go also asks for a stable `x-opencode-session` per conversation. Vibe
cannot set that from `config.toml` — config values are literal, so the header
would carry one id for every session.

### TLS and Corporate Certificate Authorities

By default, Vibe uses the bundled `certifi` certificate roots for outbound HTTPS requests. If your organization installs private certificate authorities in the operating system trust store, you can opt in to the system trust store in `config.toml`:

```toml
enable_system_trust_store = true
```

`SSL_CERT_FILE` and `SSL_CERT_DIR` are still supported and are loaded as additional trust anchors.

### OpenTelemetry Tracing

Vibe can export traces for agent, model, and tool operations over OTLP/HTTP. Enable tracing in `config.toml`:

```toml
enable_otel = true
```

By default, Vibe sends traces to the telemetry endpoint associated with the configured Mistral provider and authenticates with that provider's API key. `enable_telemetry` must also remain enabled.

To send traces to another collector, configure its base URL. Vibe appends `/v1/traces`; configure authentication with the standard `OTEL_EXPORTER_OTLP_*` environment variables when needed.

```toml
enable_otel = true
otel_endpoint = "https://collector.example.com:4318"
```

Span attributes are redacted on the client before export. The default mode redacts sensitive values, `strict` redacts sensitive attributes entirely, and `none` disables redaction:

```toml
otel_redaction = "default" # "default", "strict", or "none"
```

Use `none` only when the collector is trusted to receive potentially sensitive prompt, response, and tool data.

### Custom System Prompts

You can create instruction files to add custom instructions. You can also replace the entire system prompt.

Vibe loads the first of these it finds in a directory, in this order:
`AGENTS.override.md`, `AGENTS.md`, `AGENTS.MD`, `CLAUDE.md`, `CLAUDE.MD`. It is the
same set other coding agents read, so an existing `CLAUDE.md` works unchanged, and
an `AGENTS.override.md` replaces the `AGENTS.md` sitting beside it.

Place instruction files in:
- `~/.vibe/` — user-level instructions for all projects
- Project directories — project-specific instructions, loaded from cwd up to the trust root

Priority: closer directories override more distant ones. Instructions override the default system prompt. Files are only loaded for trusted folders.

Custom system prompts entirely replace the default one (`prompts/cli.md`). Create a markdown file in the `~/.vibe/prompts/` directory with your custom prompt content.

To use a custom system prompt, set the `system_prompt_id` in your configuration to match the filename (without the `.md` extension):

```toml
# Use a custom system prompt
system_prompt_id = "my_custom_prompt"
```

This will load the prompt from `~/.vibe/prompts/my_custom_prompt.md`.

Project-local prompts in `.vibe/prompts/` are also supported and override user-level prompts with the same name. This applies to all custom prompts (system and compaction).

### Custom Compaction Prompts

Compaction uses the built-in prompt at `prompts/compact.md` by default. You can replace it with a custom prompt from `~/.vibe/prompts/` (or `.vibe/prompts/`) using the same resolution rules as system prompts.

To use a custom compaction prompt, set `compaction_prompt_id` in your configuration to match the filename (without the `.md` extension):

```toml
# Use a custom compaction prompt
compaction_prompt_id = "my_compaction_prompt"
```

Any extra instructions passed to `/compact ...` are appended after the configured compaction prompt.

Compaction keeps the same session and visible conversation. Later model requests
use the latest compacted context followed by newer messages.

### Custom Agent Configurations

You can create custom agent configurations for specific use cases (e.g., red-teaming, specialized tasks) by adding agent-specific TOML files in the `~/.vibe/agents/` directory.

To use a custom agent, run Vibe with the `--agent` flag:

```bash
vibeyan --agent my_custom_agent
```

Vibe will look for a file named `my_custom_agent.toml` in the agents directory and apply its configuration.

Example custom agent configuration (`~/.vibe/agents/redteam.toml`):

```toml
# Custom agent configuration for red-teaming
active_model = "mistral-medium-3.5"
system_prompt_id = "redteam"

# Disable some tools for this agent
disabled_tools = ["edit", "write_file"]

# Override tool permissions for this agent
[tools.bash]
permission = "always"

[tools.read]
permission = "always"
```

Note: This implies that you have set up a redteam prompt named `~/.vibe/prompts/redteam.md`.

### Tool Management

The built-in shell surface is controlled by the `managed_shell_tools_enabled` config
field and the `vibe_cli_managed_shell_tools` GrowthBook experiment. The default variant
keeps the legacy one-shot `bash` tool, including its existing Windows behavior.
The managed variant exposes OS-native shell tools:
POSIX systems, including WSL where Vibe runs as Linux, get managed `bash`,
`bash_output`, `bash_stdin`, `bash_sessions`, and `bash_log_file`; native Windows
gets `git_bash`, `git_bash_output`, `git_bash_stdin`, `git_bash_sessions`, and
`git_bash_log_file` when Git Bash is available. If Git Bash is unavailable,
native Windows falls back to `powershell`, `powershell_output`,
`powershell_stdin`, `powershell_sessions`, and `powershell_log_file`.

Managed shell sessions return a `session_id`, inline output, a cursor for polling
more output, and a log path under `~/.vibe/shell-tool/sessions/`. Long-running
commands can be left alive with `background = true`, and interactive commands can
be driven with the matching stdin tool.

POSIX `bash` reads permissions, allowlists, and denylists from `[tools.bash]`.
Native Windows `git_bash` reads them from `[tools.git_bash]`; native Windows
`powershell` reads them from `[tools.powershell]`. Neither Windows tool reads
`[tools.bash]`. Git Bash is preferred when Vibe can resolve a usable `bash.exe`
from PATH, Git for Windows, or standard Git install locations. If Git Bash is
unavailable, the PowerShell resolution order is `pwsh.exe`, then
`powershell.exe`. `cmd.exe` is not used by the managed Windows shell tools.

```toml
[tools.git_bash]
permission = "ask"
shell = "C:\\Program Files\\Git\\bin\\bash.exe"

[tools.powershell]
permission = "ask"
shell = "powershell.exe"
```

The rollout assignment is server-managed and is not a `config.toml` option.

#### Enable/Disable Tools with Patterns

You can control which tools are active using `enabled_tools` and `disabled_tools`.
These fields support exact names, glob patterns, and regular expressions.
When both are set, `enabled_tools` first narrows the tool set, then
`disabled_tools` removes matching tools from that set.

Examples:

```toml
# Only enable tools that start with "serena_" (glob)
enabled_tools = ["serena_*"]

# Regex (prefix with re:) — matches full tool name (case-insensitive)
enabled_tools = ["re:^serena_.*$"]

# Disable a group with glob; everything else stays enabled
disabled_tools = ["mcp_*", "grep"]
```

Notes:

- MCP tool names use underscores, e.g., `serena_list` not `serena.list`.
- Regex patterns are matched against the full tool name using fullmatch.

### MCP Server Configuration

You can configure MCP (Model Context Protocol) servers to extend Vibe's capabilities. Add MCP server configurations under the `mcp_servers` section:

Remote MCP servers can be added non-interactively from the shell. Static auth
is selected when `--api-key-env` or `--header` is provided; otherwise the
server uses OAuth and starts browser login by default.

```bash
vibeyan mcp add mistralai \
  --url https://api.mistral.ai/mcp \
  --transport streamable-http \
  --api-key-env MISTRAL_API_KEY

vibeyan mcp add linear \
  --url https://mcp.linear.app/mcp

vibeyan mcp remove mistralai
```

Use `--no-login` to persist an OAuth server without starting login. Static auth
also supports repeatable `--header`, `--api-key-header`, `--api-key-format`,
`--startup-timeout-sec`, and `--tool-timeout-sec`. Run `vibeyan mcp add --help`
for the complete command reference. `vibeyan mcp remove <name>` removes the server
from the user configuration. Removing an OAuth server also deletes its stored
tokens, client information, and configuration fingerprint when available.

With `VIBE_CLI=rust`, shell `mcp add` uses the OAuth-only `/mcp add` syntax:
`vibeyan mcp add https://mcp.linear.app/mcp --name linear --no-login`.
It accepts `--scope` (repeatable), `--transport`, and `--allow-insecure-http`;
without `--no-login`, it starts browser login. Both `add` and `remove NAME`
update the user configuration without opening a chat session. For stdio or
static-auth additions, use `VIBE_CLI=python vibeyan mcp add` with the flags above.

Hosted OAuth MCP servers can also be added from inside Vibe:

```text
/mcp add https://mcp.linear.app/mcp
/mcp add https://mcp.example.com/mcp --name docs --scope read --transport http --no-login
```

`/mcp add` is OAuth-only. It writes `auth.type = "oauth"` with optional
scopes and starts login by default. It uses `transport = "streamable-http"`
unless you pass `--transport http`. Pass `--no-login` to add the server without
starting OAuth login. The shortcut supports `streamable-http` and `http`
transports.

```toml
# Example MCP server configurations
[[mcp_servers]]
name = "my_http_server"
transport = "http"
url = "http://localhost:8000"

[mcp_servers.auth]
type = "static"
headers = { "X-Client" = "vibe" }
api_key_env = "MY_API_KEY_ENV_VAR"
api_key_header = "Authorization"
api_key_format = "Bearer {token}"

[[mcp_servers]]
name = "my_streamable_server"
transport = "streamable-http"
url = "http://localhost:8001"

[mcp_servers.auth]
type = "static"
headers = { "X-Client" = "vibe" }

[[mcp_servers]]
name = "fetch_server"
transport = "stdio"
command = "uvx"
args = ["mcp-server-fetch"]
env = { "DEBUG" = "1", "LOG_LEVEL" = "info" }
```

Supported transports:

- `http`: Standard HTTP transport
- `streamable-http`: HTTP transport with streaming support
- `stdio`: Standard input/output transport (for local processes)

Key fields:

- `name`: A short alias for the server (used in tool names)
- `transport`: The transport type
- `url`: Base URL for HTTP transports
- `headers`: Additional HTTP headers
- `api_key_env`: Environment variable containing the API key
- `command`: Command to run for stdio transport
- `args`: Additional arguments for stdio transport
- `startup_timeout_sec`: Timeout in seconds for the server to start and initialize (default 10s)
- `tool_timeout_sec`: Timeout in seconds for tool execution (default 60s)
- `env`: Environment variables to set for the MCP server of transport type stdio

HTTP MCP servers can use either static auth or OAuth. Both use an `auth` block;
legacy top-level `api_key_env` / `headers` keys are still accepted and promoted
to static auth when Vibe loads the configuration.

```toml
[[mcp_servers]]
name = "linear"
transport = "streamable-http"
url = "https://mcp.linear.app/mcp"

[mcp_servers.auth]
type = "oauth"
scopes = []
```

MCP tools are named using the pattern `{server_name}_{tool_name}` and can be configured with permissions like built-in tools:

```toml
# Configure permissions for specific MCP tools
[tools.fetch_server_get]
permission = "always"

[tools.my_http_server_query]
permission = "ask"
```

MCP server configurations support additional features:

- **Environment variables**: Set environment variables for MCP servers
- **Custom timeouts**: Configure startup and tool execution timeouts

Example with environment variables and timeouts:

```toml
[[mcp_servers]]
name = "my_server"
transport = "http"
url = "http://localhost:8000"
env = { "DEBUG" = "1", "LOG_LEVEL" = "info" }
startup_timeout_sec = 15
tool_timeout_sec = 120
```

### Hooks

Hooks wire arbitrary shell commands into Vibe's lifecycle to gate, audit, or rewrite agent behavior. No flag is required — declaring a hook is enough.

Declared in `<project>/.vibe/hooks.toml` (project, loaded first; trusted only) and `~/.vibe/hooks.toml` (user-global, loaded second; duplicates by `name` lose to the project entry):

```toml
[[hooks]]
name = "deny-rm-rf"
type = "pre_tool"
match = "bash"                       # tool-name matcher (fnmatch glob + `re:` regex escape, case-insensitive)
command = "uv run python /path/to/guard-bash"
timeout = 60.0                       # seconds; default 60 for all hooks
strict = false                       # tool hooks only: turn failures into denials (pre) / text-clears (post)
description = "Reject dangerous shell commands."
```

Subagents inherit the parent's hook config so policies apply transitively.

#### Common ground

Every hook is spawned with a JSON invocation on **stdin** (UTF-8) containing the session context: `session_id`, `parent_session_id`, `transcript_path`, `cwd`, plus `hook_event_name` discriminating the hook type. Tool hooks add tool-specific fields (below).

Every hook signals back via its **exit code** and **stdout**. The contract on stdout is strict: either empty (do nothing), or a JSON object matching the schema below. Use **stderr** for diagnostics / debug logs.

- **Exit `0`, empty stdout** — passthrough.
- **Exit `0`, valid JSON object on stdout** — structured response. Universal top-level fields:
  - `system_message` (string, optional) — shown to the user in the UI.
  - `decision` (`"allow"` | `"deny"`, optional, default `"allow"`) — the effect of `"deny"` depends on the hook type.
  - `reason` (string, optional) — accompanies `decision: "deny"`.
  - Event-specific payload under `hook_specific_output`.
- **Exit `0`, non-empty but non-conforming stdout** (free-form text, broken JSON, JSON scalar/array, schema mismatch) — treated as a hook failure with the parse error as the message. Warning by default; escalated to deny / clear under `strict = true` on a tool hook.
- **Any non-zero exit / timeout / spawn failure** — same failure path. Diagnostic taken from stderr (falling back to stdout, then the exit code).

Unknown JSON fields are tolerated at every level (forward-compatible). Fields that aren't meaningful for the current hook type are silently ignored.

#### `post_agent`

Fires after every assistant turn that ends without pending tool calls.

- **Receives** (in addition to the session context): no extra fields.
- **Can return**:
  - `decision: "deny"` + `reason` — `reason` is injected as a new user message asking for a retry. Capped at **3 retries per hook per user turn**; further denies become terminal warnings.
  - `system_message` — UI-only.

#### `pre_tool`

Fires per tool call, **before** the user permission prompt. First deny short-circuits remaining `pre_tool` hooks for that call.

- **Receives** (in addition to the session context): `tool_name`, `tool_call_id`, `tool_input` (the model's raw arguments).
- **Can return**:
  - `decision: "deny"` + `reason` — denies the tool call; `reason` becomes the tool error the LLM sees.
  - `hook_specific_output.tool_input` (object) — **full replacement** of the model's arguments. Re-validated against the tool's schema (validation failure → synthesized denial). Rewrites compose left-to-right across hooks. The rewritten arguments are also what the permission prompt displays, what the tool runs with, and what subsequent LLM turns see on the assistant message.
  - `system_message` — UI-only.

#### `post_tool`

Fires per tool call **if and only if the tool body actually ran**. `tool_status` is `success`, `failure`, or `cancelled` (cancellation during the tool body — cancellation is shielded so audit hooks still run). Does not fire when the tool never executed: `pre_tool` denial, user denial at the approval prompt, permission `NEVER`, or cancellation before the body started.

- **Receives** (in addition to the session context): `tool_name`, `tool_call_id`, `tool_input` (post-rewrite), `tool_status`, `tool_output` (structured result dict; null on failure), `tool_output_text` (the running text the LLM will see, mutable by prior hooks), `tool_error`, `duration_ms`.
- **Can return**:
  - `decision: "deny"` + `reason` — replaces `tool_output_text` with `reason`. Pipeline continues; subsequent hooks see the replacement.
  - `hook_specific_output.additional_context` (string) — **appended** (with a `\n` separator) to `tool_output_text`. Composes with a same-hook deny: deny replaces first, then `additional_context` is appended to the replacement.
  - `system_message` — UI-only.

### Session Management

#### Session Continuation and Resumption

Vibe supports continuing from previous sessions:

- **`--continue`** or **`-c`**: Continue from the most recent saved session
- **`--resume`**: Open an interactive session picker
- **`--resume SESSION_ID`**: Resume a specific session by ID (supports partial matching)
- **`/resume`** or **`/continue`**: Open the session picker from inside Vibe; press `D` twice to delete a local saved session. The active session cannot be deleted from this picker.

```bash
# Continue from last session
vibeyan --continue

# Open session picker
vibeyan --resume

# Resume specific session
vibeyan --resume abc123
```

Session logging must be enabled in your configuration for these features to work.

The first user message pins the resolved model to that session. Resuming keeps
the pinned model even if your configured default changes. `/model` uses the
normal config persistence target and updates an existing session override
immediately; the session file is synchronized when the next user message is
sent. An explicit persistent target selected through `/config` changes only
that layer. `/clear` starts a new, unpinned conversation that follows the
current config. If a selected model is no longer configured, Vibe falls back
to the current default model.

#### Working Directory Control

Use the `--workdir` option to specify a working directory:

```bash
vibeyan --workdir /path/to/project
```

This is useful when you want to run Vibe from a different location than your current directory.

Use `--add-dir` (repeatable) to make additional directories available to the agent for the duration of the session:

```bash
vibeyan --add-dir /path/to/other-project --add-dir /path/to/library
```

Each path is implicitly trusted (no trust prompt) and contributes its `AGENTS.md` and `.vibe/` configuration (tools, skills, agents, prompts, hooks) to the session. File-tool permissions treat each `--add-dir` path the same way as your primary working directory — reads and writes inside them don't require the "outside workdir" prompt. Nested paths collapse: passing `/repo` and `/repo/sub` is equivalent to passing just `/repo`.

Use `--worktree NAME` to create (or reuse) a [git worktree](https://git-scm.com/docs/git-worktree) and run inside it:

```bash
vibeyan --worktree my-feature
```

The worktree lives under `$VIBE_HOME/worktrees/<repo-name>-<repo-hash>/NAME` and is checked out on a branch named `NAME` (created if it doesn't exist, attached if it does). Vibe `cd`s into it before the session starts and trusts it for the session (no trust prompt). If you start Vibe from a subdirectory, Vibe enters the matching subdirectory inside the worktree.

Existing worktrees are reused only when they belong to the same git repository and are checked out on branch `NAME`; otherwise Vibe exits with an error instead of running in the wrong checkout.

Pass `--worktree` with no name to have Vibe name one for you:

```bash
vibeyan "Fix the login bug" --worktree     # -> fix-the-login-bug, on vibe/fix-the-login-bug
vibeyan --worktree                         # no prompt -> a random slug, e.g. brave-quiet-otter
```

The name comes from your prompt, shortened to whole words. Without a prompt — or when the prompt has nothing usable in it, such as emoji only — Vibe generates a random slug instead. Unlike the named form, this never reuses an existing worktree: Vibe claims a free name, adding `-2`, `-3` and so on if needed, so two sessions started at once can never land in the same checkout. The branch is always `vibe/<name>`, matching the worktrees Le Chat Desktop creates.

Order matters, because `--worktree` takes an optional value: `vibeyan --worktree "Fix the login bug"` reads the prompt as the *name*. Put the prompt first, or separate it with `--`:

```bash
vibeyan --worktree -- "Fix the login bug"
```

Automatic cleanup only applies to worktrees Vibe created this run, and only after a session actually started — a startup failure (bad config, `--continue` with no sessions) never deletes anything, and a reused worktree is always left in place. When an interactive session exits, Vibe removes the worktree directory automatically if there are no uncommitted changes, untracked files, or commits beyond the commit where the worktree session started. If any of those exist, Vibe asks whether to keep or remove the worktree. When Vibe created the branch it is deleted alongside the worktree; a branch that already existed and was merely attached is kept unless you confirm its deletion. Keeping preserves the directory and branch so you can return later; removing force-deletes them, discarding changes, untracked files, and commits. Programmatic runs (`vibeyan -p ... --worktree NAME`) do not clean up automatically because there is no exit prompt; remove them manually with `git worktree remove`. `--worktree` is ignored with `--setup` and `--check-upgrade`.

Sessions are scoped per directory, so `-c`/`--continue` and the `--resume` picker only see sessions started inside that worktree. To carry a session across worktrees, resume it explicitly by ID with `--resume <ID>`.

#### Worktree ownership

Whichever way a worktree is created, Vibe writes an ownership record beside it under `$VIBE_HOME/worktrees/.claims/<repo-name>-<repo-hash>/<name>/`, recording the branch, the commit the session started from, and whether Vibe created the branch. Nothing is ever removed without one: a worktree you made yourself, or one whose record is missing or unreadable, is left alone.

The record directory also holds a marker per session currently working in the worktree. Sessions from different clients run in separate processes with nothing shared between them, so a marker is the only evidence that someone else is still in there. A worktree with any marker left is kept. A process killed outright leaves its marker behind and the worktree survives, which is the direction worth failing in.

The app-server never removes a worktree on its own. Closing a session does not count: the desktop app releases an idle session's process a second after each turn to reclaim it, and the session stays live and resumable, so its worktree outlives that. A worktree that exists is removed in exactly one situation — **you delete its session**. It still has to be one Vibe created, held by nobody else, and free of uncommitted changes, untracked files, and commits made since the session began; anything else is kept and logged.

Two things are cleaned up without asking, neither of which is a worktree you could have worked in. A session whose very first turn never completed has its worktree rolled back, because such a session is never published and leaves no session file — there is nothing to return to. And a reservation that never became a worktree, an empty directory left by a claim whose `git worktree add` did not land, is discarded the next time a session starts in that repo.

The cost of that conservatism is that a worktree whose app-server was killed outright stays on disk, holding a marker for a session that no longer exists. Removing it is a judgement about whether you are finished with the work, which only you can make.

On Windows, Vibe resolves an absolute Git executable for automatic repository
inspection and ignores executables inside the current project. Set
`GIT_PYTHON_GIT_EXECUTABLE` to an absolute path when using a custom or portable
Git installation. Vibe still starts when no trusted Git executable is available;
only Git-dependent metadata and features are unavailable.

### Update Settings

Vibe checks PyPI at most once per day during a session. When a newer version is found, the next launch shows an update prompt before opening the chat, offering to either update immediately (via `uv tool upgrade mistral-vibe` or `brew upgrade mistral-vibe`) or continue with the current version.

Run `vibeyan --check-upgrade` to check PyPI immediately, prompt to install a newer version if one exists, and exit.

To disable the daily check entirely, add this to your `config.toml`:

```toml
enable_update_checks = false
```

### Notification Settings

Vibe can notify you when the agent needs your attention (awaiting approval, asking a question, or task complete). This is useful when you switch to another window while the agent works.

To disable notifications:

```toml
enable_notifications = false
```

### Custom Vibe Home Directory

By default, Vibe stores its configuration in `~/.vibe/`. You can override this by setting the `VIBE_HOME` environment variable:

```bash
export VIBE_HOME="/path/to/custom/vibe/home"
```

This affects where Vibe looks for:

- `config.toml` - Main configuration
- `.env` - API keys
- `connector_bootstrap_cache.json` - Short-lived connector discovery cache
- `agents/` - Custom agent configurations
- `prompts/` - Custom system and compaction prompts
- `tools/` - Custom tools
- `logs/` - Session logs

Custom tools will be deprecated in a future release. Prefer skills for new
extensions; Vibe can help migrate existing custom tools to skills.

### Logging

Vibe writes structured logs to `~/.vibe/logs/vibe.log`. Use `/log-level` to open an interactive picker that lets you set the session override and/or persist a level to `config.toml`. You can also set `log_level` directly in `config.toml` or via the `/config` screen.

Valid levels: `DEBUG`, `INFO`, `WARNING` (default), `ERROR`, `CRITICAL`.

Precedence: session override > `LOG_LEVEL` env var > `log_level` in config.toml > default.

The `LOG_LEVEL` environment variable overrides the config value at startup. Use `DEBUG_MODE=true` to force `DEBUG` at startup.

## Documentation

- [Work with the CLI](https://docs.mistral.ai/vibe/code/cli/work-with-cli)
- [Configuration](https://docs.mistral.ai/vibe/code/cli/configuration)
- [Commands and shortcuts](https://docs.mistral.ai/vibe/code/cli/commands-shortcuts)
- [Safety, approvals and permissions](https://docs.mistral.ai/vibe/code/safety-approvals-permissions)
- [Use Vibe in other IDEs](https://docs.mistral.ai/vibe/code/use-vibe-in-other-ides)
- [Programmatic mode, managed shell tools and proxy setup](https://github.com/mistralai/mistral-vibe/blob/main/docs/README.md)
- [Changelog](https://github.com/mistralai/mistral-vibe/blob/main/CHANGELOG.md)

## Feedback

Bug reports and feature requests are welcome; we do not accept pull requests. See [CONTRIBUTING](https://github.com/mistralai/mistral-vibe/blob/main/CONTRIBUTING.md).

## Data collection and usage

Use of Vibe is subject to our [Privacy Policy](https://legal.mistral.ai/terms/privacy-policy). Set `enable_telemetry = false` in `config.toml` to turn off telemetry and crash reporting.

## License

Copyright 2025 Mistral AI. Licensed under the [Apache License, Version 2.0](https://github.com/mistralai/mistral-vibe/blob/main/LICENSE).
