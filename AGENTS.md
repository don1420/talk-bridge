# AGENTS.md

This file gives coding agents the repository-specific context needed to change NowCaption safely.

## Project identity

- The repository and application are **NowCaption**, not Talk Bridge.
- Python package: `nowcaption`
- Application ID: `io.github.Techlm77.NowCaption`
- Supported Python: 3.10+
- Platform: Linux desktop
- Primary UI: GTK 4 + libadwaita
- Speech recognition: sherpa-onnx streaming transducer, with optional punctuation
- Translation: offline Argos Translate, currently English -> Ukrainian
- The repository's task-specific phase instructions are in `TALK_BRIDGE_AI_INSTRUCTIONS.md`.
  They are not a substitute for the package rules in `CONTRIBUTING.md`.

## Start here

Before editing:

1. Read `CONTRIBUTING.md`, especially **Package layout**, **Conventions**, **Running the tests**, and
   **Lint**.
2. Check `git status` and preserve unrelated work.
3. Locate the narrowest existing test module for the behavior.
4. Reproduce the behavior with a focused test or a small runtime probe before changing code.
5. Run the smallest relevant test command, then the full core suite and lint when the change is broad.

Do not weaken tests, delete assertions, or loosen test expectations to make a change pass.

## Repository map

```text
src/nowcaption/
  __init__.py              package version only
  __main__.py              module entry point
  launch.py                layer-shell preload and launcher
  app.py                   Adw.Application; wiring and GTK-thread orchestration
  settings.py              persistent key-file settings
  style.py                 shared dimensions and colours
  words.py                 word splitting and language text helpers
  control/                 app collaborators: listening, saving, history, languages, actions
  engine/                  capture, speech recognition, caption text, transcript, models
  translation/             Argos engine, background manager, model manager, text buffering
  ui/                      GTK widgets and windows
  desktop/                 portals, autostart, KDE Plasma/KWin integration

tests/
  run.py                   isolated test runner
  support/                 fakes, GTK helpers, private XDG state, app_loader
  app/                     app.py, control/, settings.py
  engine/                  engine/ and words.py
  ui/                      windows and widgets
  desktop/                 desktop integration
  layout/                  package dependency rules
  packaging/               package and release checks
  tools/                   scripts and benchmark helpers
  translation/             translation subsystem

docs/
  TECHNICAL_AUDIT.md       current streaming/translation audit
  LINUX_SETUP.md           Linux development setup

tools/
  run-dev.sh               development launcher and environment repair
  fetch-models.sh          speech model download
```

## Dependency rules

The package layout is enforced by `tests/layout/test_architecture.py`.

- `app` may use `control`, `ui`, `desktop`, `engine`, `translation`, `settings`, and `words`.
- `control` may use `engine`, `words`, and `style`.
- `ui` may use `engine`, `desktop`, `settings`, `style`, and `words`; it must not use `control` or
  `app`.
- `engine` may use `words` only and must not import GTK/Adw at module level.
- `translation` uses no other NowCaption package part.
- `desktop` uses no other NowCaption package part.
- `settings` may use `style` and `engine`.
- `style` and `words` use no other NowCaption package part.
- Only `launch` imports `app`, inside `main()`.
- Imports inside functions run and therefore still obey these rules.
- `TYPE_CHECKING` imports may name types across the dependency directions.

When adding a top-level package or module, update `CONTRIBUTING.md` and
`tests/layout/test_architecture.py`'s `MAY_USE` table.

## Runtime architecture

### Startup

1. `nowcaption.launch:main` runs `preload_layer_shell()`.
2. `launch.py` imports `nowcaption.app.main` only after layer-shell preload.
3. `NowCaption.__init__()` creates settings, translation manager, model manager, control
   collaborators, desktop integrations, and actions.
4. `NowCaption.on_activate()` creates `CaptionWindow`, starts listening, and starts desktop
   integration.
5. `tools/run-dev.sh` repairs `.venv`, checks dependencies and models, and runs
   `PYTHONPATH=src .venv/bin/python -m nowcaption`.

### Audio and recognition

- `control/listening.py` owns the capture and recognition worker lifecycle.
- `engine/capture.py` captures desktop/microphone audio through GStreamer or delegates one-app
  capture to `engine/app_audio.py`.
- `engine/pulse.py` provides direct libpulse access for one-app capture.
- `engine/worker.py` is the only thread that touches speech models.
- `engine/captioner.py` converts PCM16 audio into the displayed caption passage, punctuation,
  settled lines, and transcript text.
- `RecognitionWorker` uses a bounded `Condition` queue and source/UI generations to reject stale
  audio and stale UI events.
- Capture and recognition callbacks enter the GTK thread through `GLib.idle_add`.

Do not move model calls onto the GTK thread. Preserve generation checks when changing capture,
pause, clear, source switching, or recovery behavior.

### Stable caption segments and translation

The current translation path uses `CaptionUpdate` segment metadata:

- `CaptionUpdate.segment_id` stays stable while one recognition segment changes.
- `CaptionUpdate.revision` identifies a live-text version.
- `state` is `live` or `final`.
- `RecognitionWorker` emits `segment` events through `Listening`.
- `Listening` sends only `final` segment text to `TranslationManager`.
- `TranslationManager` gives each request a generation and rejects stale results before callback.
- `CaptionWindow` stores translations by segment ID and generation.
- A final translation remains visible when the next live segment starts.

Do not translate every token or every live recognition update. The current design waits for a
finalized segment, preserving the more reliable transcript-chain behavior.

Translation callbacks must remain on the GTK thread. `TranslationManager` owns its worker thread,
and `NowCaption.on_translation()` uses `GLib.idle_add`.

### UI

- `ui/caption_window/window.py` is the floating overlay.
- `ui/transcript_window.py` is session history.
- `ui/options/translation.py` configures translation enablement and display mode.
- Display modes:
  - `original`: original text only
  - `translation`: translated text only
  - `both`: original and translated text
- `translation_waiting` is a transient processing state. `Translating…` is a footer, not a
  permanent placeholder.
- `translation_display_mode` is read from `Settings` and persists in
  `~/.config/nowcaption/settings.ini`.

When changing overlay layout, verify both the GTK widget state and the actual window allocation.
The footer is a separate row and participates in window height/clamping.

## Threading and callback rules

- `NowCaption` methods are GTK-thread methods.
- `RecognitionWorker` owns speech models and recognition state.
- `Capture` owns native GStreamer/PulseAudio capture on a background thread.
- `TranslationManager` owns a background translation thread.
- Worker and translation callbacks must use `GLib.idle_add` before touching GTK objects.
- Never block the GTK thread with model loading, translation, network, or native capture shutdown.
- Preserve bounded queues and source/UI generation checks.
- UI state should be keyed by stable segment IDs and generations, not by string prefix matching.

## Settings and external data

- Settings are stored in `~/.config/nowcaption/settings.ini`.
- The English-to-Ukrainian Argos package is stored in the Argos data directory.
- Model download/removal is explicit; it must not happen automatically at startup.
- No recognized text or audio is sent to a remote translation service.
- Only `engine/installer.py` performs network downloads for language packs.
- `control/media.py` reads local files and rejects remote playlist elements.

Do not expose API keys, credentials, model URLs, or sensitive settings in code or logs.

## Testing

Tests are isolated in separate processes.

```sh
# Core tests: Python 3.10+ and NumPy
python3 tests/run.py

# A folder or exact test module
python3 tests/run.py tests/translation
python3 tests/run.py tests/engine/test_captioner.py

# GUI tests under Xvfb
/usr/bin/python3 tests/run.py --gui

# Core + GUI
/usr/bin/python3 tests/run.py --all
```

`tests/run.py` identifies GUI modules by imports of `gi`, `cairo`, or `yaml`. GUI tests require
system PyGObject and `xvfb-run`; `NOWCAPTION_REQUIRE_GUI_TESTS=1` makes missing GTK fail instead of
skip.

Test conventions:

- Put tests in the module matching the source area.
- Import `support.sandbox` early to isolate XDG settings/history.
- Use `tests/support/` for shared fakes and helpers.
- Tests needing only NumPy use `support.app_loader` to load selected methods without GTK.
- Tests using real GTK use `support.gtk` and `support.windows`.
- Test modules never import each other.
- Real model/audio/live scripts at the top of `tests/` are manual checks, not normal CI.

Useful focused checks:

```sh
python3 tests/run.py tests/translation
python3 tests/run.py tests/engine/test_captioner.py
python3 tests/run.py tests/app/test_app.py
python3 tests/run.py tests/app/test_status_messages.py
python3 tests/run.py tests/app/test_settings.py
```

For a single GUI test:

```sh
PYTHONPATH=src:tests NOWCAPTION_REQUIRE_GUI_TESTS=1 GDK_BACKEND=x11 \
  xvfb-run -a -s '-screen 0 1920x1080x24' \
  /usr/bin/python3 tests/ui/test_caption_window.py \
  WindowTests.test_segment_translation_preserves_previous_text_and_rejects_stale_generation
```

## Lint and compile checks

Ruff rules are in `pyproject.toml`. CI uses Ruff 0.17.4.

```sh
ruff check src benchmark tools tests
python3 -m compileall -q src tests benchmark tools
```

There is no formatter. Do not reformat unrelated code.

## Development launcher

`./tools/run-dev.sh`:

- creates or repairs `.venv`;
- checks Python package imports;
- checks/fetches required speech models;
- runs the checkout through `PYTHONPATH=src`.

Use it for real application checks. It can remove/recreate `.venv` when the interpreter or
requirements hash changes. Do not run it with a destructive cleanup expectation; inspect first if
the environment is shared.

## Documentation

- `CONTRIBUTING.md` is the source of truth for package dependencies and conventions.
- `docs/TECHNICAL_AUDIT.md` documents the current streaming/translation audit.
- `IMPLEMENTATION_PLAN.md` describes the original translation integration plan.
- `TALK_BRIDGE_AI_INSTRUCTIONS.md` is task-specific phase guidance; do not assume it is current
  implementation documentation.
- Update directly related documentation when behavior or configuration changes.
- Do not claim a behavior works unless it has been exercised by a test or a real runtime check.

## Change discipline

- Prefer surgical changes over rewrites.
- Preserve existing behavior when translation is disabled.
- Keep the existing speech recognizer and Argos engine unless a technical reason requires replacing
  one.
- Avoid unnecessary dependencies.
- Preserve settings keys and formats when possible.
- Add focused tests for introduced behavior and race/error edges.
- For a translation change, verify:
  - final segment ordering;
  - stale response rejection;
  - no translation request for live text;
  - original/translation/both mode behavior;
  - processing indicator lifecycle;
  - clear/pause/source-generation behavior.
