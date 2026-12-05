# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Fresh Gemini narration uses Gemini 3.8 Flash-Lite TTS through `par-cli-tts` 0.7.1. Existing cached narration is unchanged.

## [0.5.4] - 2026-11-20

<!-- 2026-07-16 audit remediation (SEC-101..107, ARC-101..116, QA-001..019, DOC-001..015) -->

### Fixed

- **Branch prefetch preserves generated choices** when sibling choices finish together. If a branch is pruned while work is pending, late results are discarded and the branch stays deleted. (#25)

- **Windows correctness verified on a live Windows 11 ARM64 VM** — The full suite now passes on Windows (1162 passed, 1 intentionally skipped symlink test; was 43-44 failures on 0.5.3). Fixes the live run surfaced: persisted relative asset paths (portraits, scenes, covers) were written with `\` separators on Windows via `str(Path.relative_to())`, corrupting paths stored in `game.json` — all 16 producers now go through `paths.game_relative()`, which always stores forward slashes (legacy backslash paths still load: `Path` parses both separators on Windows); the offline image-model migration crashed applying on Windows because fsyncing a directory fd is POSIX-only; and the app-state cache key now includes file size beside mtime, since Windows mtime granularity collapsed same-tick rewrites into stale cache hits (the intermittently failing wizard-clamps test). (#23)

- **Local models no longer run stories past every ending cue** — Added a hard ending cap at 5× the target major-beat count (scaled by pacing): past the cap the beat prompt orders a final beat (`is_ending=true`, no choices) and, if the model still returns a non-ending beat, the pipeline commits it as the ending anyway. Smaller models (e.g. `qwen2.5:32b-instruct` via Ollama) reliably ignore the escalating ending-pressure tiers and previously ran 60+ beats without ever setting `is_ending`. (#23)

- **`safe_join` path-traversal guard now works on Windows** — The containment check compared resolved path strings with a hardcoded `/` separator, so every legitimate relative asset path raised "path traversal detected" once `Path.resolve()` produced backslash-separated Windows paths. The check now uses `Path.is_relative_to`, which is separator-agnostic and also rejects sibling directories sharing a name prefix. (#23)

- **Windows crash fixes from PR #24** — `TTSPlayer` no longer crashes with `PermissionError [WinError 32]` when deleting an audio file the player still holds open; TTS pause/resume works on Windows (process suspension via `NtSuspendProcess`/`NtResumeProcess` instead of the nonexistent `SIGSTOP`/`SIGCONT`); and LLM-chosen character ids that aren't valid Textual widget ids (e.g. `"Jane Doe"`) no longer crash the portraits screen or story import. Test-suite Windows portability: ambient `STORYGEN_*` env vars are scrubbed per test, and POSIX-only permission/symlink assertions are guarded. (#23, #24)

### Security

- **Provider dependency updates** — Updated the OpenAI SDK to 3.57, Pydantic AI to 2.71, and `par-cli-tts` to 0.7.0 to pick up current dependency fixes. Google GenAI and Tenacity stay on their compatible release lines.

- **Static-asset side-door closed + client auth wired** — Removed the unauthenticated `games_root` static mount that served `game.json` and the LLM cache over `/api/images/*`; every image/audio asset now flows through an existing token-gated router route. The web frontend can now present the bearer token (`NEXT_PUBLIC_API_TOKEN`) on REST calls and the WebSocket `bearer.<token>` subprotocol; WebSocket `advance` frames are rate-limited like REST; `/api/presets` is token-gated; preset-name slugs are sanitized; CORS `allow_credentials` is `False`. (SEC-101…107)

### Changed

- **Dependency refresh** — Updated the Python and web dependency graphs to current compatible releases, including Next.js 16.4.6, FastAPI 0.165, Vitest 5.1, and jsdom 31. Textual-pyfiglet stays on 1.0 for Textual 8 compatibility. TypeScript stays on 6.0 because the lint stack does not support TypeScript 7 yet. Removed the stale global Babel pin so consumers resolve their supported Babel 7 release.

- **OpenAI model retirement migration** — Default text model is now `gpt-6-luna` (was `gpt-4o-mini`); OpenAI's recommended replacement ahead of the January 14, 2027 retirement of `gpt-4o` / `gpt-4o-mini` / `gpt-4.1` / `gpt-4.1-mini`. Image suggestions drop the retiring `gpt-image-1` (October 23, 2026) and `gpt-image-1.5` (December 1, 2026) for `gpt-image-2.5-sunburst` / `gpt-image-2.5-flare`; the `gpt-image-2` default is unaffected. Registry, app-state defaults, docs, and pinned tests updated.
- **Story-quality prompt overhaul** — The beat system prompt now anchors on the theme's premise (previously the model was told to resolve "the central conflict" without ever being told what it is); pacing guidance states explicit major-beat progress units and fixes the short-story tighten-threshold floor so short stories no longer overrun before tightening; a runaway pacing guard force-advances the climax/resolve tier from raw beat count if the model under-marks `is_major`; choice-design rules require distinct directions with a ~12-word cap and no filler; continuation rules require enacting the chosen action and honoring established facts; the running summary is restructured into plot/decisions, character changes, current situation, open threads, and established facts; new-character introductions are capped at one per beat; the CAST prompt no longer duplicates a character's backstory-summary sentence when the full backstory is included; and the root node's opening blurb is explicitly labeled as marketing copy rather than in-story narration.
- **Pipeline flow** — `_merge_relationships` now resolves LLM-emitted character names to roster ids (case-insensitive) before merging, preventing duplicate relationship rows from piling up in every subsequent beat prompt; the running summary is now generated concurrently with illustration planning instead of sequentially, halving post-commit latency on major beats.
- **API session owns the live save (ARC-101/102/106)** — `PipelineSessionManager` is the single owner of the in-memory `GameSave` per active game (`get_or_load_save`), with a per-game `asyncio.Lock` serializing load→advance→persist across REST and WebSocket. Fixes silent usage/cost loss after the first advance (stale-save closure aliasing) and concurrent-advance save clobbering; adds idle-eviction.
- **Settings, listing, and provider correctness** — `get_app_config` cache invalidated on settings update (ARC-103); game-listing schema moved into `storage/save.py` so migrations always apply (ARC-109); the `llm/models.py` shim is retired for `core.models` (ARC-105); TTS uses a per-request player (ARC-107); `BeatPipeline.advance` decomposed (ARC-110); `ImageProvider` declares `supports_reference_images` (ARC-115); `deps.py` back-compat cruft removed (ARC-113); OpenAPI snapshot drift guard added (ARC-108).
- **Web God-components decomposed** — PlayPage (1218→367 lines) and CharactersPage (1226→195) split into focused modals + hooks; 45 new web tests cover the store + extracted components. (QA-001/002/003)
- **`make checkall` now covers the web surface** — New `web-check` target (eslint + vitest + tsc) is part of the gate; `make build` installs the `[api]` extra + dev deps so a fresh checkout passes; CI lints the web. (QA-004/ARC-111/ARC-116)
- **`storygen-api serve` default port** is now 8101 (was 8000), matching docs and the :8100 CORS pairing. (DOC-010)

### Internal

- **2026-07-16 audit remediation** — Resolved all 54 findings (7 security, 15 architecture, 17 code-quality, 15 documentation), including a documentation sweep: two-mode auth semantics across 5 docs, repointed stale `AUDIT.md` references, keybinding + `runtime/`-layer fixes in ARCHITECTURE, missing env vars, new `docs/TROUBLESHOOTING.md` and `CONTRIBUTING.md`, and API schema docstrings. `make checkall` is 922 Python + 62 web tests; ruff, pyright strict, and tsc clean.

### Fixed

- **ElevenLabs voice previews failed with a misleading API-key error** — A blank key input in Settings now falls back to the provider's environment variable before constructing the TTS provider. Previously the player passed `api_key=None` explicitly, which suppressed the ElevenLabs SDK's env fallback, so previews and narration 401'd ("Neither authorization header nor xi-api-key received") even with `ELEVENLABS_API_KEY` set. Switching TTS providers in Settings now also clears the stale voice list instead of showing the previous provider's voices, and the preview error names an unconfigured provider instead of always blaming the API key. Preview now also refuses to run when no voice is actually selected: after a voice-list refresh Textual resets the Select to the truthy `Select.NULL` sentinel, which the old guard passed through as the literal voice id `Select.NULL`, making every preview fail with the generic key error until a voice was picked from the dropdown.

- **Identify character text-authentication failures** — A `401` during catalog creation now produces an actionable text-provider toast and explains that portrait generation did not run. Text Settings correctly labels environment/`.env` key overrides instead of claiming the stored Settings key is active. Credential precedence and credentials are unchanged.

- **Character-creation diagnostic coverage** — Expanded the TUI file log to capture errors before portrait rendering, including text-agent exceptions, invalid output, skipped art, persistence and refresh failures. Existing exception reports are sanitized into traceback metadata without copying their messages. Startup records identify diagnostic version 2. The original no-reference failure still needs a captured runtime error.

- **TUI image-failure diagnostics** — The CLI now writes sanitized provider/model, operation, HTTP error metadata and traceback frames to a private rotating file under `$XDG_STATE_HOME/storygen/logs/tui.log`. Console logging handlers are isolated for the TUI session and restored on exit; prompts, credentials, image data, raw exception messages and response bodies are omitted. This adds evidence collection for the unresolved no-reference portrait failure.

- **Character creation with a reference image** — The web character form now uses a multipart upload endpoint that validates and normalizes the reference, passes it to the initial portrait render, and saves it for regeneration. Previously the form sent multipart data to a JSON-only endpoint and failed validation before generation.

- **Graph path highlighting precision** — In the graph view, cyan path highlighting now follows the direct root-to-current lineage only. Path-node rows show cyan on the branch connector (├── / └──), expand icon, and label; ancestor guide columns stay default. "Between" rows (siblings of a path node that come before it, plus their descendants) get only the single T-junction cell highlighted. Rows past where the path branches off and descendants of the current node are no longer highlighted. The internal `_StoryTree` was refactored to compute a single column span per row and split segments at character boundaries for partial cells.

### Security

- **Web API hardened** — The FastAPI surface (`src/storygen_api`) is now auth-gated (bearer token via `STORYGEN_API_TOKEN`), loopback-bound by default, SSRF-allowlisted (provider base-URL allowlist rejecting private/link-local IP ranges), path-validated (uuid/node/char id checks at every path builder), rate-limited (sliding-window per IP), and no longer leaks exception strings in error responses. CORS is pinned to actual method/header usage with configurable origins. When the token is unset, loopback peers are trusted (so `make api-dev` + `make web-dev` work out of the box) and off-box clients stay fail-closed (503 / WS 4403); setting the token enforces bearer auth for all clients, loopback included. (Audit SEC-001…011)

### Changed

- **WebSocket protocol fixed** — The server now emits the exact fields the web frontend expects (`narration_delta.text`, `beat_committed.choices[]`, `image_committed`/`image_failed`, full `new_characters` cards, `error.message`) and validates `from_node_id`/`choice_id` against the save before invoking the pipeline. Broadcast mutation races fixed via an `asyncio.Lock` snapshot. (ARC-001/007/009)
- **Shared headless runtime layer** — Duplicated LLM adapters and `WizardFlow` extracted into `src/storygen/runtime/` so the FastAPI surface reuses them without importing Textual. Fixed a usage-tracking divergence that silently dropped token accounting on API-side calls. (ARC-003/005)
- **`app_state` split** — The God module is now `app_state/{defaults,models,io}.py` with a back-compat re-export; state files are written `0600`. (ARC-013/SEC-005)
- **Dependency bounds** — `textual`, `pydantic-ai`, `openai` pinned to `<MAJOR+1>`; `_private` cross-module imports renamed to public (`_prompts` → `prompts`, `_image_util` → `image_util`, `_header_util` → `header_util`). (ARC-014/QA-007)

### Internal

- **CI gate green** — `make checkall` (lint + typecheck + test) is now read-only and passing: 0 ruff / 0 pyright (was 75 + 5 red throughout the audit), 902 tests (was 769). A GitHub Actions gate runs on push/PR covering the Python gate, web build, and Playwright e2e. (QA-001/ARC-006/ARC-008/ARC-015)
- **API + web test layer** — Added Python API/WebSocket/security/rate-limit tests, a vitest layer for the WS contract + config, and a hermetic Playwright e2e that drives the play surface against a mocked backend. (ARC-002/ARC-015)
- **God-screen targeted extraction** — Separable pure logic pulled out of the four large screens into `src/storygen/screens/controllers/` (portraits outfit bookkeeping, settings image-model select logic, wizard confirm-summary builder), each unit-tested without a Textual `App`. The screens keep their `@work` workers and message handlers, which Textual pins in place by design. (ARC-012/QA-006)

## [0.5.3] - 2026-11-19

### Fixed

- **Ollama structured story steps** — Extended native JSON-schema output beyond Theme to cast/catalog characters, backstory adaptation, beats, illustration plans, summaries, and recaps. Plain-text blurbs and other providers are unchanged; beat narration is still emitted only after validation and before the committed-beat callback.
- **Prevent new non-ending beats without choices** — Reject and retry model output that would leave the reader without a next choice. Existing saves and valid endings are unchanged.

### Verification

- With Ollama 0.40.16 and `qwen2.5:32b-instruct` on macOS, verified Theme, cast, plain-text blurb, three persisted beats, rolling summary, catalog character, backstory adaptation, and illustration planning. That run exposed a non-ending beat with no choices and did not reach an ending; recap did not finish before the test cutoff. The subsequent validation fix is covered by an automated retry regression, not a follow-up live playthrough.

## [0.5.2] - 2026-11-19

### Fixed

- **Theme generation output contract** — Ask for exactly one structured Theme instead of three alternatives, matching the shared TUI/API wizard agent schema. Ollama theme generation uses native JSON-schema output rather than output-tool calls, which still failed with `qwen2.5:32b-instruct` after the prompt correction; other providers retain their existing output mode (issue #23).

### Verification

- Reproduced the Theme retry failure with Ollama 0.40.16 and `qwen2.5:32b-instruct` on macOS. The corrected native-output path returned a validated Theme in one request on two consecutive runs. Windows and later story-generation steps were not live-tested.

## [0.5.1] - 2026-11-11

### Fixed

- **Image model retirement migration** — New stories now default to GPT Image 2.6 Flare for scenes and portraits; Settings also offers 2.6 Sunburst. Both use native transparent PNG portraits and reference-image edits without `input_fidelity`. An opt-in offline migration updates existing OpenAI GPT Image 2 / 1.5 save configurations and Settings preferences with dry-run, private backups, atomic replacement, and change detection. Existing story content, images, and custom endpoints are preserved. See `docs/IMAGE_MODEL_MIGRATION.md`.

### Added

- **Safe saved-model migration** — `python -m storygen.storage.migrate_image_models` previews affected settings and saves; `--apply` creates private byte-exact backups and atomically changes only supported OpenAI model pins. Existing story content, cached images, and historical costs remain unchanged. Repeated runs make no further changes.

### Verification

- Added migration safety and real-SDK request serialization coverage for GPT Image 2.6, including portrait transparency, references, and streaming. See the migration guide for validation and rollback steps.

## [0.5.0] - 2026-05-18

### Fixed

- **Improved terminal image rendering** — Portrait and scene image display in the terminal now handles sizing, fallback, and reference image handling more robustly across `portraits`, `image_panel`, `image_util`, `replay`, and `character_sheet` screens. New `app_state` fields control image display preferences.

### Changed

- **Switch `par-textual-image` to PyPI** — Dependency changed from local editable path to the published PyPI package (`par-textual-image>=0.1.0`). Removed `[tool.uv.sources]` path override.

### Internal

- Updated GitHub Actions to latest major versions for CI workflow.
- Added `deploy` make target and `cut-release` command for streamlined releases.

## [0.4.0] - 2026-05-04

### Changed

- **Consolidate info actions into modal picker** — Portraits, Graph, Endings, and Relationships bindings removed from the play footer. Press `i` to open an Info picker modal (same pattern as Regen) with per-option guards (disabled when unavailable). Frees 4 footer slots for a cleaner UI.
- **Beat prompts include full character backstory** — The CAST roster in beat prompts now includes each character's full backstory (not just a one-sentence summary), giving the beat agent context to naturally introduce characters, reference their history, and maintain relationship dynamics. `backstory_summary` is auto-populated from the full backstory on load. Save migration v3→v4.
- **Scene illustration featured character cap raised to 4** — The illustration agent can now include up to 4 characters as featured references (up from 3), reducing cases where a character appears in the scene image without a reference portrait.

### Added

- **Voice preview in settings** — A "Preview" button next to the TTS voice selector generates and plays a short audio sample using the selected voice, so users can audition voices before starting a story.
- **Recap read-aloud hotkey** — Press `t` in the recap modal to read the recap text aloud via TTS.
- **Auto-read recaps** — New TTS setting "Auto-read recaps aloud when shown" automatically speaks recap text when the recap modal appears (matching the existing auto-read behavior for story beats).
- **Web export audio speed control** — The exported HTML book's audio player now has a speed button that cycles through 0.75x, 1x, 1.25x, 1.5x, and 2x playback rates.
- **Wizard LLM debug caching** — Wizard-stage LLM exchanges (theme, characters, adapt-backstory, blurb) are now cached to `wizard-*.json` files in the LLM debug cache directory, alongside the existing per-node pipeline caches.

- **Character Relationship Tracking** — Pairwise relationships between characters (ally, rival, neutral, romantic, mentor, student, family, stranger) are tracked as the story progresses. The beat agent extracts relationship changes inline during beat generation. Current relationships are fed back into beat prompts for narrative consistency. Press `f` during gameplay to view all relationships in a modal with strength bars (1-5) and context. Save migration v2→v3 adds the `relationships` field.
- **Story Templates / Presets** — Six curated story presets (Haunted Mansion Mystery, Space Opera Epic, Dragon's Quest, Noir Detective, Enchanted Forest, Zombie Apocalypse) bundled as TOML. "Quick Start" button on the main menu launches directly into a preset. "Load Preset" button on the wizard THEME step auto-fills all wizard fields. "Save as Preset" on the CONFIRM step saves custom presets to `$XDG_CONFIG_HOME/storygen/presets/`. Custom and curated presets are discovered alongside each other.
- **Narrative Recap / "Previously On..."** — On-demand recap via `Shift+R` in PlayScreen generates a dramatic "Previously on..." summary of the story so far, cached per-node. Auto-recap (configurable in Settings) shows a recap every N major beats. Recap automatically shown when resuming a saved game. Save migration v1→v2 adds the `recap_text` field to all nodes.
- **Image Style Gallery** — New screen accessible from Settings to compare image providers side-by-side. Users pick a character description and select providers to compare. Shows provider name, model, generation time, and estimated cost for each result. Supports OpenAI, Gemini, Z.AI, and Ollama.
- **Graph prune subtree** — Press `p` in the story graph to delete a node and all its descendants. A confirmation dialog shows the node and image count before deletion. Pruning reverts the parent choice to "unexplored", cleans up image and TTS audio files from disk, and relocates the current position if it was inside the pruned branch. Root node cannot be pruned.
- **Dynamic pacing control** — Choose Slow / Moderate / Fast pacing when creating a story. Slow produces longer narration with fewer but weightier choices. Fast produces shorter narration with more frequent choices. Pacing also adjusts story escalation thresholds. Configurable per-story in the wizard LENGTH step and as a default in Settings.
- **Reference image support in library browser** — Set, change, or remove a reference image for any library character directly from the browser. Supports "use as-is" and "style transfer" modes. Style-transfer mode shows an art style input pre-filled with the story's configured style. Reference images are stored per-character and passed to portrait regeneration and new character creation.
- **Reference image in character creation modal** — New optional reference image input when creating a character from the library. Supports file browse with live preview and passes the reference to portrait generation.
- **Stored reference images passed to regeneration** — Portrait regeneration and outfit generation in both the portraits screen and library browser now load and pass stored reference images to the image provider, ensuring regenerated portraits stay visually consistent.

### Fixed

- **Export allowed during generation** — The Export Book button was enabled while images or TTS audio were generating. Now disabled during any active image or audio generation.
- **TTS voice preview stale cache** — Previewing a voice then changing the voice and previewing again would play the old voice's cached audio. `TTSPlayer.configure()` now invalidates the temp audio cache so a new voice forces fresh generation.
- **Reference image modal OK button never enables** — Image validation was coupled with thumbnail rendering; if the thumbnail failed the OK button stayed disabled. Validation and preview are now separate — OK enables as soon as the image file loads successfully.
- **Reference image Browse button invisible** — Path Input defaulted to `width: 100%`, pushing the Browse button off-screen. Added `width: 1fr` to path inputs in both reference image and create character modals so the Browse button is always visible.
- **Browse button does nothing (tkinter picker fails silently)** — Replaced the tkinter native file dialog (which silently catches all exceptions) with a Textual-native `ImageFilePickerModal` using `DirectoryTree` filtered to image files.
- **Style-transfer art style input not visible** — Changed the art style row from Horizontal to Vertical layout so the Input gets full width instead of being squeezed beside the label.
- **No feedback during style-transfer generation** — Added a persistent notification ("Generating style-transfer portrait…") while the LLM generates the image, so users aren't left wondering if anything is happening.
- **Style-transfer portraits not transparent** — Added `background="transparent"` to the `images.edit` API call for non-v2 models. For gpt-image-2 the API doesn't support it, so transparency relies on prompt instructions.
- **Auto-select setting starts auto-play** — The persisted "Auto-select choices" setting in Settings now actually triggers auto-play on mount and screen resume. Previously enabling it had no effect until the user manually pressed `a`.
- **Export book auto-read on last page** — Auto-read now plays audio on the final (ending) page before stopping, instead of stopping immediately without reading it.
- **Export book auto-read stops cleanly on last page** — When audio ends on the final page, auto-read now resets the button to "Auto-Read" instead of leaving it stuck on "Stop".
- **Export book hides audio controls when story has no audio** — Auto-Read button is disabled and audio player HTML is omitted when the exported story has no TTS audio, avoiding empty UI elements.
- **Blank screen on escape from play** — Pressing Escape to return to the main menu from the play screen showed a blank screen. Fixed by switching to the menu screen instead of popping the play screen off the stack.
- **Concurrent portrait regeneration race** — Clicking Regenerate on multiple characters in quick succession fired parallel API requests with no throttling, risking rate-limit hits and data races. Both the portraits screen and library browser now track in-flight regenerations in a busy set; all Regenerate buttons are disabled while any regeneration is running.
- **Duplicate characters in new story** — The LLM character agent could return characters with duplicate names (e.g. "Paul Robello" and "Paul" treated as two people). The wizard now deduplicates generated characters by both full name and first name (case-insensitive), keeping the first occurrence.
- **Resume button stays enabled after deleting last story** — The Resume Last Story button and `r` keybinding were not refreshed when returning to the menu. Now checks that the game directory actually exists on mount and every screen resume, disabling both the button and binding when no story is resumable.
- **Scene image reuses wrong character's face** — When the illustration agent described more characters than it featured (capped at 3), the image model would paint un-referenced characters by reusing a referenced character's face. Added explicit guidance to only render referenced characters and never reuse faces.
- **Regen image shows no throbber or toast** — Selecting "Regenerate image" from the regen picker showed the old image instead of a generating throbber because `on_screen_resume` (fired when the modal dismissed) re-rendered the old on-disk image before the worker started. Now sets the throbber synchronously in the pick callback and guards `on_screen_resume` with an `_image_regen_active` flag.
- **Illustration agent omits central characters from reference portraits** — The agent could feature a background character (e.g. Maya) instead of the scene's central character (e.g. Olivia), causing the image model to paint the wrong face. Now requires every character named in the image prompt to appear in `featured_character_ids`, and instructs the agent to prioritize characters central to the scene's action.

## [0.3.1] - 2026-05-01

### Changed

- **Export book mobile-friendly** — Added responsive CSS breakpoints for screens under 600px and 380px: compact nav buttons with 44px minimum touch targets, reduced padding/fonts, narration left-aligned on narrow screens, and a narrower fallback that hides the chapter counter.
- **Export book swipe navigation** — Touch swipe gestures (left = next, right = previous) with threshold filtering to avoid accidental triggers.
- **Renamed `_gradient_text` to `gradient_text`** — Public API, used across modules (intro + play screens).

### Fixed

- **Lint: unused `shutil` import** — Removed from `test_book_export.py`.
- **Typecheck: private usage** — `_gradient_text` was accessed cross-module; renamed to public `gradient_text`.

## [0.3.0] - 2026-05-01

### Added

- **Export Book** — Press `x` on an ending screen to export the story path as a standalone HTML book reader. The book includes: chapter-by-chapter navigation with arrow keys, 3D page-turn animation (CSS `rotateY` with `prefers-reduced-motion` fallback), light/dark mode toggle persisted via `localStorage`, custom audio player for TTS narration (when available), auto-read mode (audio-aware advancement + configurable timer for non-audio pages), and a "The End" marker on the final chapter. Scene images and TTS audio files are copied alongside `index.html` into `~/Desktop/<Title>_Book/`. Uses Jinja2 template rendering with all CSS/JS inline. Exported HTML includes Open Graph / Twitter Card meta tags and a footer credit linking to the project GitHub.
- **TTS audio indicator** — Story nodes with cached TTS audio now show a `♪` indicator in the story graph tree view (with legend entry) and in the PlayScreen header subtitle. The indicator appears immediately after audio finishes generating.
- **Colorful ending banner** — The "The End" banner on ending nodes now uses the same blocky figlet font and purple-to-cyan gradient as the splash page, centered below the narration text instead of above it.

### Changed

- **Export filenames use underscores** — `sanitize_title` now converts spaces to underscores; export output directories are `~/Desktop/<Title>_Book/` instead of `~/Desktop/<Title> - Book/`. Copied assets get `644` permissions for reliable browser loading from `file://` URLs.
- **TTS cancels on navigation** — Moving forward, backward, jumping via graph/endings, or regenerating a beat now stops any playing TTS audio automatically.

### Fixed

- **Export book audio loading** — Audio tracks now load reliably on every chapter after page navigation (`audioEl.load()` called after setting src).
- **Export book auto-read looping** — Auto-read no longer replays the same chapter's audio; a per-page tracking flag ensures audio plays once before advancing.
- **Export tests touch real Desktop** — Tests that verify default output directory now patch `Path.home` to use `tmp_path` instead of writing to `~/Desktop`.

## [0.2.2] - 2026-04-30

### Fixed

- **Character image API key error** — Character portrait provider now falls through to `STORYGEN_IMAGE_API_KEY` before `OPENAI_API_KEY`. Previously, when `OPENAI_API_KEY` pointed to a non-OpenAI provider (e.g. z.ai) for text generation, the character image provider would try to call OpenAI's image API with that wrong key.
- **Test popups** — `open_in_system_viewer` now skips during pytest runs, preventing "could not be opened" system dialogs.

### Changed

- Default story length changed from 10 to 5 major beats.
- Wizard "Generate Characters" and "Import from Library" buttons now disable each other while either operation is in progress.

### Added

- **Wizard progress indicator** — Confirm step now shows inline progress (portrait generation, blurb writing, cover art) instead of only transient toast notifications.
- **Auto-open cover art** — Cover art generated during wizard setup now auto-opens in the system viewer when the auto-open setting is enabled.
- **API key inputs** — Settings screen now has password-masked API key inputs for text, scene image, character image, and TTS providers. Keys persist in `state.json`; priority: env var > Settings-persisted key > `.env`.
- **Import from Library button** — Wizard character step now has a visible "Import from Library" button alongside the existing Ctrl+L hotkey.

## [0.2.1] - 2026-04-30

### Changed

- **Incremental major-beat summaries** — Summary generation now builds on the previous major beat's summary plus full narrations of all beats in between, instead of summarizing from just the current beat alone. Improves story coherence as games get longer.
- **Improved beat prompt context** — Beat generation now includes the last major beat's summary plus full narrations of all beats since that major beat (via `segment_since_last_summary`), replacing the old tiered approach (truncated excerpts + full parent only).
- Added `segment_since_last_summary` helper to `storage/tree.py` for reuse by both the beat prompt builder and the summary agent.
- Removed unused `_truncate` helper and `_RECENT_BEAT_WINDOW` / `_OLDER_BEAT_EXCERPT_CHARS` constants from `pipeline.py`.

### Added

- **Auto-open full-res art** — New Settings toggle ("Auto-open full-res images in system viewer when generated") that opens every newly generated image (scene illustrations and character portraits) in the OS default viewer immediately after creation. Persisted in `state.json` as `auto_open_art` (default OFF). Gated by the art-enabled switch. Triggers on: scene image commit, portrait regeneration, reference-image set, outfit creation, library character creation, and library portrait regeneration.

## [0.2.0] - 2026-04-26

### Added

- **Text-to-speech** — Read story narration aloud via `par-cli-tts` (OpenAI, ElevenLabs, Deepgram, Gemini, Kokoro). Settings: provider, API key, voice selection with refresh, auto-read toggle. Play screen: `t` pause/resume, `T` restart, `s` stop. Audio caching in `audio/` is keyed by node, provider, and voice, with provider-preferred file extensions to avoid stale narration after TTS setting changes.
- **Auto-select** — Press `a` to auto-play the story with random choices. Waits for image display (5s viewing delay) and TTS playback to finish before advancing. Stops at endings or when toggled off with `a`.
- **Deferred illustration fix** — Prefetched nodes that have an illustration plan but no image now trigger scene generation when picked. The `i` (retry image) key also works for `not_planned` nodes with prompts.
- New `storygen.core.models` package — canonical home for shared domain types (`Character`, `StoryNode`, `Choice`, `IllustrationPlan`, `TextProviderConfig`, `ImageProviderConfig`, `NarrationStyle`, `ReaderLevel`, …). Resolves the `storage`/`llm` circular import.
- New `storygen.images.constants` module — provider-agnostic image-size / quality constants (`Final[Literal[...]]`).
- New `storygen.widgets._image_util.render_image_thumbnail` helper with optional `on_click` callback (now used by `portraits`, `library_browser`, and `endings`).
- New `storygen.widgets._header_util.format_cost_subtitle` helper (used by `play` and `portraits`).
- `BeatPipeline` now tracks fire-and-forget tasks in a module-level `background_tasks` set (eliminates GC risk and the `# noqa: RUF006` suppression).
- `_migrate(data, from_version)` stub in `storage.save` for future `GameSave` schema migrations.
- `storage.app_state` now memoizes `read_app_state` with a (path, mtime) cache invalidated on write.
- `storage.tree.children_index(save)` helper for O(n) parent→children lookup.
- `WizardFlow.image_provider` public property; `WizardScreen` no longer reaches into `_flow._image_provider`.
- Parameterized `action_pick(n)` key binding in `PlayScreen` (replaces 9 identical methods).
- Tests: `test_library_edit_modal.py` (6 tests), expanded `test_story_import_modal.py` (+5), and `pending_ref_writes` coverage in `test_wizard_flow.py` (+2).
- Repo metadata: `LICENSE` (MIT), `CHANGELOG.md`, `.pre-commit-config.yaml`, `docs/README.md`.
- `make setup` and `make Checkall` Makefile targets.

### Changed

- TTS now targets `par-cli-tts` 0.5.1 and uses the library's async provider APIs when available. Cache writes use temporary files plus atomic replace, and stopping/cancelling generation no longer leaves partial cache files that can be replayed later.
- `BeatPipeline.advance` / `retry_scene` / `_stage_3_scene` now take an explicit `callbacks: PipelineCallbacks | None` parameter; `PlayScreen._pick` passes callbacks per-call instead of mutating a private field. Extracted shared `_render_scene` helper.
- Renamed `_StreamingBeatAgent` → `_BeatAgentAdapter`; renamed `BeatAgentLike.run_stream` → `run` (the implementation never actually streamed).
- `save_library_character` returns a new `LibraryCharacter` via `model_copy` instead of mutating its input.
- `WizardDefaults.reader_level` and related callsites now typed as `ReaderLevel` (previously `str`); added `coerce_reader_level` for legacy values.
- `StoryImportModal._do_import` now collects checked characters across all saves (previously silently dropped selections from non-first saves).
- Provider allow-lists in `config.py` now import from the factory modules that derive them from `Literal[...]` via `get_args()`.
- Replaced `getattr(screen, "_apply_header", None)` patterns with `@runtime_checkable` Protocols (`_HeaderUpdatable`, `_RenderCurrentable`).
- Moved deferred stdlib/`storygen` imports out of `@work` methods to the module top.
- Replaced `assert self._theme is not None` flow-control in `WizardScreen._advance_worker` with explicit `notify` + `return` guards (safe under `python -O`).
- `PortraitsScreen` now imports `ImageProvider` from `images.base` (removed duplicate local Protocol).
- Added `pipeline` to the layered module diagram; converted ARCHITECTURE.md layer diagram to Mermaid.
- Design spec at `docs/superpowers/specs/2026-04-18-storygen-design.md` now carries an explicit v1.0 historical banner.

### Removed

- Dead aliases `_PLACEHOLDER_PNG` and `LibraryBrowserScreen` in `library_browser.py`.
- Local `ImageProviderLike` Protocol in `portraits.py` (import the real one).
- Local `_ClickablePortrait` class in `portraits.py` (replaced by shared helper).
- `NarrationStyle = str` workaround in `llm/prompts.py`.
- `.env~` vim backup file (gitignored, but was still on disk).

### Security

- Exclude `api_key` from `GameSave` serialization (`Field(exclude=True)` on `ImageProviderConfig.api_key`); keys are re-resolved from env on load. Tighten permissions on saved games and library/cache files (`0o600` files, `0o700` directories).
- Disable Rich markup rendering on gameplay widgets (`StoryPanel`, `ChoiceList`, `CharacterSheet`) to prevent injection via LLM-authored narration or imported character fields.
- Add `paths.safe_join` helper and apply at every join of `game_dir` + persisted `portrait_path` / `image_path` to block path traversal from crafted save files.
- Log exception detail at DEBUG and present fixed user-facing messages in UI notifications (no more `str(exc)` leaking provider HTTP bodies).
- Remove unused `pyyaml` dependency.
- Resolve `.env` via `find_dotenv(usecwd=True)` instead of strict CWD-relative `Path(".env")`.

## [0.1.0] - 2026-04-23

### Added

- **3-stage beat pipeline** — cache-hit short-circuit, LLM beat generation, and concurrent scene illustration + portrait generation
- **Multi-provider text** — OpenAI, OpenRouter, and Ollama (all OpenAI-compatible via pydantic-ai) with per-save provider pinning
- **Multi-provider images** — OpenAI `gpt-image-2` (ref-aware), Google Gemini (ref-aware), Z.AI GLM-image (text-to-image), and Ollama (local) with automatic fallback via `RoutedImageProvider`
- **Interactive 8-step wizard** — theme, tone, narration style, art style, length (target major beats), reader level, characters, and confirmation; pre-filled from persisted `WizardDefaults`
- **Cross-game character library** — export characters from any story and re-import into new stories with optional AI-powered backstory adaptation; portrait PNG copied, no image-provider call
- **Branch prefetch (v2)** — background-generates pending choices while the player reads; configurable per-save; suppressed side-effects prevent narration bleeding into the current view
- **Character outfits (v2.2)** — multiple portrait variants per character; active outfit used as reference image for scene generation; revert-to-base preserves original portrait
- **Streaming image previews** — opt-in OpenAI `partial_images` previews during scene generation (adds ~5% cost; no-op for other providers)
- **Content-addressed tree persistence** — every node is frozen on commit; replaying the same choice sequence returns byte-for-byte identical results; atomic writes throughout
- **XDG-compliant data storage** — saves at `$XDG_DATA_HOME/storygen/games/`, library at `$XDG_DATA_HOME/storygen/library/`, config at `$XDG_CONFIG_HOME/storygen/state.json`
- **Story graph screen** — full tree view with marker legend, current-node arrow, and unexplored-choice leaves
- **Endings gallery** — card-based view of every ending reached, with jump-to-node navigation
- **Branch replay** — read-only slideshow of any path from root to an explored node; press `j` to jump to live play at any step
- **Reader levels** — vocabulary and complexity controls for ages 0-5, 6-10, 11-15, and 15+; steers beat system prompt vocabulary
- **Reference images** — supply your own character image as a portrait anchor; ref-aware providers (OpenAI, Gemini) use it; others silently ignore it
- **Cost and token tracking** — per-save image cost USD, input/output token counts, and per-model call counts; displayed in PlayScreen header
- **Settings screen** — persisted in-app configuration for provider defaults, art toggle, streaming, prefetch options, and wizard defaults
- **Save/resume** — `--resume` flag re-opens the last-played save; full game state persistence

<!-- NOTE: version tags may not yet be pushed; the compare links below
     will 404 until those tags exist on the remote. Do not push tags from
     docs work — tagging is a release-time, owner decision. -->

[Unreleased]: https://github.com/paulrobello/par-storygen/compare/v0.5.4...HEAD
[0.5.4]: https://github.com/paulrobello/par-storygen/compare/v0.5.3...v0.5.4
[0.5.3]: https://github.com/paulrobello/par-storygen/compare/v0.5.2...v0.5.3
[0.5.2]: https://github.com/paulrobello/par-storygen/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/paulrobello/par-storygen/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/paulrobello/par-storygen/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/paulrobello/par-storygen/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/paulrobello/par-storygen/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/paulrobello/par-storygen/compare/v0.2.2...v0.3.0
[0.2.2]: https://github.com/paulrobello/par-storygen/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/paulrobello/par-storygen/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/paulrobello/par-storygen/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/paulrobello/par-storygen/releases/tag/v0.1.0
