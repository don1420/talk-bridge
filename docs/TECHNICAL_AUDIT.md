# Technical Audit

## Scope and repository identity

This audit covers the repository currently present at `/home/don/Documents/pet-projects/talk-bridge`.

The repository's application is named **NowCaption**, not Talk Bridge. Its Python package is
`nowcaption`, its application ID is `io.github.Techlm77.NowCaption`, and the project metadata,
README, and launcher all describe a Linux desktop live-caption application. The requested
"Talk Bridge" name and the proposed full bilingual application are therefore not present in the
repository. This audit describes only functionality that is actually implemented here.

No application code was changed during this audit. The only deliverable created by this phase is
this document.

## Executive findings

The current application already has an independent, background translation subsystem, but it does
not have the three logical text states required by the requested architecture:

1. The recognition output is a continuously rewritten **caption passage**, not a stable segment
   with explicit LIVE and FINAL states.
2. The translation manager has one latest request and a debounce, but it can deliver an old
   in-progress result after a newer recognition update has arrived.
3. The UI applies translation results using prefix matching against the current original text.
   That check is not a version check and can accept an outdated translation for a newer passage.
4. The UI clears the previous translation whenever recognition text changes in a way that does not
   start with the previous original text. This is a direct source of visible flickering.
5. Translation is only updated from recognition caption events. There is no explicit finalization
   event, segment ID, or translation-state indicator.

The most likely explanation for translations appearing only after playback pauses is a combination
of:

- recognition updates are debounced for 0.8 seconds and capped at a 1.5-second maximum wait;
- an in-progress Argos translation is processed serially by one translation thread, so newer
  updates wait for the old call to finish;
- pausing recognition stops audio/recognition updates and reduces CPU contention, allowing the
  in-flight translation call to complete and its callback to reach the GTK thread.

The repository has no timing instrumentation that proves this exact pause behavior, so the
last point is a code-based hypothesis rather than a measured result.

## Current application architecture

### Languages and frameworks

- Python 3.10 or newer.
- GTK 4 and libadwaita through PyGObject for the desktop UI.
- GStreamer for desktop/microphone capture.
- libpulse through `ctypes` for recording one application's playback streams.
- sherpa-onnx 2.0.1 for streaming speech recognition and optional punctuation.
- NumPy for audio processing and mixing.
- Argos Translate 1.9 or newer for offline English-to-Ukrainian translation.
- `threading.Condition` and daemon threads for recognition, capture, and translation.
- GLib idle callbacks to move worker-thread results onto the GTK main thread.

The project is packaged as a Linux desktop application through Flatpak, AppImage, distro
packages, and Nix.

### Main collaborators

- `src/nowcaption/app.py`: application owner and wiring between UI, listening, settings,
  history, saving, and translation.
- `src/nowcaption/control/listening.py`: recognition/capture lifecycle, pause, clear,
  retry, and recognition-event dispatch.
- `src/nowcaption/engine/capture.py`: GStreamer capture and per-app capture owner.
- `src/nowcaption/engine/app_audio.py`: per-app playback-stream follower and audio mixer.
- `src/nowcaption/engine/pulse.py`: direct libpulse connection, stream listing, and recording.
- `src/nowcaption/engine/worker.py`: the only thread that owns speech models and recognition
  state.
- `src/nowcaption/engine/captioner.py`: converts audio into the displayed caption passage,
  punctuation, line settlement, and transcript history.
- `src/nowcaption/translation/manager.py`: background translation scheduling and stale
  generation tracking.
- `src/nowcaption/translation/text_buffer.py`: whitespace normalization, deduplication,
  sentence/length hints.
- `src/nowcaption/translation/argos_engine.py`: lazy Argos Translate adapter.
- `src/nowcaption/ui/caption_window/window.py`: current floating original/translation UI.
- `src/nowcaption/ui/transcript_window.py`: separate transcript-history window.
- `src/nowcaption/ui/options/translation.py`: translation enablement, display mode, and
  model management.

## Audio data processing flow

### Desktop and microphone capture

`Capture.start()` creates a capture owner thread. The thread:

1. Resolves the selected source (`@DEFAULT_MONITOR@`, `@DEFAULT_SOURCE@`, or a named source).
2. Creates a GStreamer pipeline:
   `pulsesrc -> audioconvert -> audioresample -> S16LE/16 kHz/mono -> appsink`.
3. Cuts the captured PCM bytes into 40 ms blocks (`1280` bytes).
4. Calls `on_audio(gen, pcm)` for each block.

The capture generation identifies the requested audio source. Older generations are ignored by
the recognition worker.

### One application's audio

For a source prefixed by `app:`, `Capture` uses `engine/app_audio.py` and direct libpulse:

1. Connect to the sound server.
2. List playback streams.
3. Record the streams belonging to the selected application.
4. Mix their PCM16 audio.
5. Send 16 kHz mono blocks to the recognition worker.

The app-specific follower can recover from stream changes and sends digital silence when the
application stops playing, allowing the recognizer to finalize the last words.

### Capture lifecycle

`Listening` starts capture only after the recognition model is ready. Pause stops capture and
calls `RecognitionWorker.set_source()`, which flushes the words being spoken into a finished
line. Clear increments the UI generation, clears recognition state, and restarts capture.

Capture and recognition shutdown are designed to be asynchronous at UI actions. `stop()` does
not wait; `threads_finished()` performs bounded joins during application shutdown.

## Speech recognition flow

`RecognitionWorker` owns the sherpa-onnx recognizer and `Captioner`. It receives audio and
commands through a bounded `Condition` queue. It:

1. Loads the speech model on its own thread.
2. Creates a `Captioner`.
3. Feeds 40 ms audio blocks.
4. Gets streaming recognizer text.
5. Updates `Captioner`'s partial text.
6. Calls `on_update` whenever the caption passage changes.

The worker reports events to `Listening` through `GLib.idle_add`, then `Listening` dispatches
the caption to:

- `TranslationManager.update(text)`
- `CaptionWindow.show_text(text)`
- transcript change notification

### What recognition actually exposes

`Captioner.caption_text()` returns a **single passage** containing:

- settled lines that have already left the live passage;
- the newest live lines;
- the words still being spoken;
- optional sound labels.

It deliberately re-punctuates a small live region and freezes older settled lines. The UI
receives this whole passage after changes. It does not receive:

- a stable segment ID;
- an explicit LIVE state;
- an explicit FINAL state;
- a segment-specific finalization event;
- a version for the recognition passage.

The current UI therefore cannot preserve completed segments independently from the current live
text. The application instead uses the current passage and a prefix check.

## Translation flow

### Translation manager

`TranslationManager` runs one daemon thread and uses `threading.Condition`.

- `set_enabled()` enables/disables translation and increments the generation.
- `update(text)` increments the generation and stores only the latest `(generation, text)`.
- The worker waits for the debounce:
  - default debounce: 0.8 seconds;
  - default maximum wait: 1.5 seconds;
  - complete sentences and text of at least 120 characters use a 0.15-second delay.
- `TextBuffer.update()` normalizes whitespace and removes identical text.
- The translation engine call runs on the translation thread.
- A result is reported as `TranslationResult(original, translated, generation)`.
- A failure is reported as `TranslationError(message, generation)`.

Only errors check whether the generation is still current. Translation results are delivered
without a manager-side current-generation check.

### Slow-result behavior

The translation thread processes one engine call at a time. If "old" is in progress and "new"
arrives:

1. "old" finishes and is delivered to the callback.
2. The thread then processes "new".
3. "new" replaces "old" in the UI.

The existing test `test_slow_old_translation_is_delivered_then_latest_replaces_it` explicitly
expects this behavior. It is a stale-result delivery path, not a stale-result rejection path.

The manager's generation is therefore not sufficient to prevent flickering. It identifies a
request generation, but the callback and UI do not reject old result generations.

### Argos Translate adapter

`ArgosEngine` lazily imports and initializes Argos Translate and reuses initialized resources.
It calls `translate.translate(text, source_lang, target_lang)` synchronously.

The application creates `TranslationManager(ArgosEngine(), ...)` with the defaults `en` and
`uk`. The settings keys `translation_source_language` and `translation_target_language` exist,
but the current `NowCaption` wiring does not read them when constructing or updating the manager.
The current supported behavior is therefore English-to-Ukrainian.

Argos model download/removal runs on worker threads and reports status back to the GTK thread.
The user explicitly enables translation and model download.

## UI delivery and state management

### GTK thread handoff

`NowCaption.on_translation()` receives a worker-thread event and calls
`GLib.idle_add(self.apply_translation, event)`.

`apply_translation()`:

- shows errors in the status message;
- otherwise calls `CaptionWindow.show_translation(original, translated)`.

It does not compare `event.generation` with a current translation generation.

### Current caption window behavior

`CaptionWindow.show_text(text)`:

1. Saves the previous original and translation.
2. Sets `self.original = text`.
3. Clears `self.translation` unless the new text starts with the previous original.
4. Re-renders the caption.

This means a recognition rewrite that changes the beginning of the passage clears the translation,
even if a valid previous translation exists. It also means a growing passage preserves the old
translation, although that translation may correspond to a shorter original.

`CaptionWindow.show_translation(original, translated)`:

- accepts the result if `original == self.original`, or if `self.original.startswith(original)`;
- otherwise rejects it.

This is a prefix compatibility check, not a generation/version check. It can accept an old
translation for a newer passage because a newer passage often starts with the old original.

### Resulting instability

The current behavior can produce:

1. A translation for "Hello" is shown.
2. Recognition grows the passage to "Hello world".
3. The UI preserves the "Hello" translation.
4. A slow result for "Hello" arrives after recognition has moved to "Hello world".
5. The prefix check accepts it and may replace a newer translation.
6. A recognition rewrite that does not preserve the previous prefix clears the translation.

The existing manager test confirms that the slow old result is delivered before the latest
result. The UI has no test that verifies generation ordering or stable segment preservation.

## Identified technical problems

### 1. No explicit segment model

The recognition subsystem emits one whole passage. It does not identify a segment or distinguish
live text from finalized text.

### 2. Stale translation result is not rejected

`TranslationResult.generation` is present, but `apply_translation()` ignores it. The UI uses
prefix matching instead.

### 3. Translation is cleared on recognition rewrites

`show_text()` clears the translation when the new text does not start with the previous original.
This is an intentional fallback in the current code, but it creates visible flicker.

### 4. Old and new translation versions can overwrite in either order

The translation thread serializes calls, but it delivers an old result before the latest one.
The UI has no mechanism to ignore the old result once a newer request exists.

### 5. Translation has no explicit translating status

The UI only shows a status message for errors. It does not expose a subtle translating state or
distinguish live/translation/final states.

### 6. Partial translation is not a separate quality state

The current translation is a full call for the whole current passage. The UI cannot indicate
that a translation is provisional and may improve with more context.

### 7. Recognition and translation are coupled through a single current passage

The UI receives recognition text and sends the same text to translation. A translation result
then uses original-text prefix matching to decide whether it belongs. There is no stable
identity between original and translation.

### 8. Error handling is incomplete at the UI boundary

The manager catches arbitrary translation exceptions, but the UI only displays a generic status.
It does not retain a translation-state indicator or an error per segment.

### 9. No measured translation latency

The repository contains speech-recognition benchmarks, but there is no measured translation
latency, repeated-request count, or UI responsiveness metric for the current translation path.

## Root causes of translation instability

### Verified in code

1. **The UI has no result version check.** `event.generation` is ignored.
2. **The manager delivers slow old results.** The existing test codifies this behavior.
3. **The UI uses prefix matching.** A newer passage can accept an older original.
4. **The UI clears a valid translation on a rewrite.** `show_text()` does so when the new
   original does not start with the previous original.
5. **The recognition output has no stable segment identity.** It is a whole passage.
6. **The translation manager is single-threaded and serial.** A slow current call blocks newer
   translation work.

### Reasonable but not measured explanation for pause-only visibility

The translation manager debounces for 0.8 seconds and waits up to 1.5 seconds before translating.
The current recognition passage changes continuously, and a slow Argos call blocks the only
translation worker. Pausing recognition stops new caption updates and reduces recognition CPU
work. The in-flight translation call can then finish and its callback can reach the GTK thread.

This is consistent with the code, but the repository does not record timestamps for:

- audio capture;
- recognition update;
- translation request start;
- translation result;
- GTK application.

Without those timestamps, the exact pause-only behavior cannot be proven.

## Recommended technical solution

### 1. Introduce a stable caption update model

Add a small data type, for example:

```text
CaptionUpdate(
    segment_id,
    source_generation,
    recognition_generation,
    text,
    state = LIVE | FINAL
)
```

The ID must remain stable while a segment changes. A final update must carry the same ID and
final original text.

This requires the recognition layer to expose finalization information. The existing
`Captioner` already has internal settled lines and `settle()`, but that information is currently
collapsed into `caption_text()`. The audit recommends extending the existing callback rather than
rewriting the recognizer.

### 2. Separate LIVE, TRANSLATING, and FINAL state

Keep three logical states:

- **LIVE**: current recognition text, visually distinct and allowed to change.
- **TRANSLATING**: translation request in progress; keep the previous valid translation visible.
- **FINAL**: finalized original and translation, preserved in session history.

The UI state should be keyed by `segment_id`, not by string prefix.

### 3. Add generation/version control to translation

The translation manager should accept:

- `segment_id`;
- `recognition_generation`;
- `text`.

Every request and result should carry:

- `segment_id`;
- `translation_generation`;
- `original`;
- `status`.

The UI should reject a result unless:

1. its segment ID is still current;
2. its generation is the latest generation for that segment;
3. the result's original text matches the segment version that was requested.

The manager should also reject stale results before callback, not only stale errors.

### 4. Preserve the previous translation

Never clear a translation merely because a new recognition update is waiting. Update only the
segment with the new request/version. Show a subtle translating indicator while preserving the
last valid translation.

When a segment becomes final:

- finalize the original text;
- translate the final text with higher priority or a final request;
- preserve the finalized segment independently of subsequent live segments;
- do not replace the segment during later UI updates.

### 5. Avoid repeated translation requests

Keep adaptive debouncing, but move from a single "latest text" to per-segment latest versions.

Suggested initial behavior:

- 300–500 ms debounce for partial text;
- shorter delay for a complete sentence or long text;
- no request for unchanged normalized text;
- one in-flight request per active segment;
- a final request on finalization;
- discard/ignore stale callbacks.

Do not send a request for every token. Keep the existing `TextBuffer` concept, but make its
deduplication segment-aware.

### 6. Decouple recognition and translation more clearly

The translation manager already runs independently, but the UI currently uses recognition text
as translation identity. Introduce a narrow update interface:

```text
Recognition -> CaptionUpdate(segment_id, state, text)
CaptionUpdate -> TranslationManager.update(segment_id, version, text)
TranslationResult -> UI.apply(segment_id, version, translation)
```

Keep the existing GLib idle callback for GTK thread safety.

### 7. Add explicit UI status

The current status system is for failures and temporary messages. Add a small state indicator
for:

- Ready;
- Listening;
- Transcribing;
- Translating;
- Paused;
- Error;
- Reconnecting.

The indicator should be derived from the actual capture/recognition/translation state and should
not rely on a generic status message.

### 8. Retain the existing platform where practical

The application currently uses GTK 4/libadwaita and a floating caption window. The recommended
incremental change is:

- keep the existing capture, recognition, and Argos engine;
- add segment/state metadata at the recognition boundary;
- replace prefix-based UI matching with segment/version state;
- then redesign the UI after the streaming behavior is verified.

This is preferable to rewriting the application or replacing the speech or translation engine.

## Proposed user interface

The requested primary interface should be implemented only after the streaming architecture is
stable.

### Primary Dual Captions mode

Use a modern desktop window with:

- a compact top bar for application name, connection/capture status, source/target language,
  and settings;
- two synchronized panels:
  - English original;
  - Ukrainian translation;
- a highlighted current segment;
- completed segment history;
- a subtle translation status for the current segment;
- a bottom control row for start/stop, pause/resume, clear, copy, export, and auto-scroll.

The original and translated segment should share a stable `segment_id` and be rendered together,
not by replacing an entire text container.

### Floating Overlay mode

The current `CaptionWindow` is already a floating, semi-transparent overlay. It can be evolved
into the requested overlay mode, but only after stable segment state exists.

Keep:

- existing layer-shell/X11 behavior;
- existing opacity and text-size settings;
- always-on-top behavior where the platform supports it.

Do not add a second independent caption pipeline.

### Transcript History mode

The repository already has a separate `TranscriptWindow`. The requested history mode should
reuse the transcript store and add:

- segment-based original/translation pairs;
- search;
- copy;
- TXT and Markdown export;
- session persistence.

The current transcript window stores recognition text only; translation history is not present.

## Files likely to require modification

The following list is based on the current implementation. Exact edits should be decided during
Phase B design review.

### Recognition and segment state

- `src/nowcaption/engine/captioner.py`
  - expose finalization/segment metadata without changing existing caption text behavior.
- `src/nowcaption/engine/worker.py`
  - pass segment metadata through recognition callbacks.
- `src/nowcaption/control/listening.py`
  - dispatch a typed caption update and generation.
- `tests/engine/test_captioner.py`
  - verify live/final boundaries and stable text.
- `tests/app/test_listening.py`
  - verify callback ordering and clear/source generations.

### Translation

- `src/nowcaption/translation/manager.py`
  - segment-aware generation, stale-result rejection, per-segment latest state.
- `src/nowcaption/translation/text_buffer.py`
  - segment-aware deduplication and adaptive unit selection.
- `src/nowcaption/app.py`
  - apply typed translation results and generation checks on the GTK thread.
- `tests/translation/test_manager.py`
  - replace the old-result-delivery expectation with stale-result rejection tests.
- `tests/translation/test_text_buffer.py`
  - verify deduplication and partial-unit behavior.

### UI

- `src/nowcaption/ui/caption_window/window.py`
  - segment-based state, preserve previous translation, translating indicator.
- `src/nowcaption/ui/caption_window/*`
  - only if the existing overlay layout needs a status or segment renderer.
- `src/nowcaption/ui/transcript_window.py`
  - translation history and segment-pair rendering.
- `src/nowcaption/ui/options/translation.py`
  - status/settings updates.
- `src/nowcaption/settings.py`
  - only if new settings are required; preserve existing keys and formats.
- `tests/ui/test_caption_window.py`
  - UI generation and translation-preservation tests.
- `tests/ui/test_transcript_window.py`
  - translation-history behavior.

### Documentation and tests

- `docs/TECHNICAL_AUDIT.md`
  - this audit.
- `README.md`
  - update only after behavior and supported platform are verified.
- `tests/app/test_app.py`
  - GTK-thread application wiring.
- `tests/run.py`
  - only if new test grouping or startup procedures require it.

## Potential risks and compatibility concerns

### Recognition compatibility

Adding segment metadata to `Captioner` can affect punctuation, line settlement, transcript
history, and language packs. The existing live text must remain unchanged unless a behavior
change is explicitly approved.

### Translation latency and CPU

Argos Translate runs synchronously in the translation thread. A slow call can block newer
translation work. Running multiple concurrent calls may improve freshness but increase CPU and
memory contention with speech recognition.

### UI thread safety

Translation callbacks must stay on the GTK thread. Generation checks should occur before UI
mutation, and state updates should not block the main loop.

### Settings compatibility

The existing settings keys and key-file format should remain compatible. New settings should
have defaults and must not change behavior when translation is disabled.

### Platform compatibility

The current app supports Linux desktop environments and several packaging formats. Any UI
change must preserve GTK 4/libadwaita, layer-shell, X11 fallback, and Wayland behavior.

### External service limitations

Argos Translate is offline. Translation package availability and quality depend on the installed
package. Missing packages, initialization failure, and unsupported language pairs must remain
explicit errors.

### Session history

The existing transcript store is recognition-only. Adding translation history requires a
compatible persistence format and must not corrupt existing transcript files.

### Test environment

The repository's full test runner separates core and GUI tests. GUI tests require `xvfb-run`
and system PyGObject. Translation tests are core tests.

## Existing tests and startup procedures

### Startup

The executable entry point is `nowcaption` from `pyproject.toml`, which launches
`nowcaption.launch:main`. The launcher:

1. preloads `gtk4-layer-shell` when available;
2. suppresses known non-actionable graphics logs;
3. selects X11 on GNOME when appropriate;
4. imports and runs `nowcaption.app.main`.

`NowCaption.__init__()` creates `TranslationManager` and `ArgosModelManager`, then applies the
saved translation-enabled setting.

### Test runner

`python3 tests/run.py` runs core tests.

`python3 tests/run.py --gui` runs GUI tests under `xvfb-run`.

`python3 tests/run.py --all` runs both groups.

`python3 tests/run.py PATH ...` runs selected test modules/folders.

### Audit validation

The targeted translation tests were run with:

```text
python3 tests/run.py tests/translation
```

Result:

- 2 modules;
- 8 tests;
- 0 failures;
- 0 errors;
- 0 skipped.

The test suite currently verifies:

- disabled translation does not translate;
- latest text wins before translation starts;
- user-friendly error isolation;
- max-wait behavior;
- slow old result delivery followed by latest replacement;
- text normalization/deduplication;
- complete-sentence and long-text hints.

It does **not** currently verify:

- UI stale-result rejection;
- segment-level translation state;
- live/final recognition boundaries;
- translation history;
- actual translation latency;
- pause/resume behavior;
- 30–60 minute stability;
- CPU/RAM consumption.

## Phase A conclusion

The current repository has a usable independent translation worker, but the requested real-time
bilingual behavior requires a segment-aware architecture. The immediate technical fix is not a
visual redesign: it is to give recognition and translation stable IDs and versions, reject stale
responses, and preserve the prior valid translation while a newer result is pending.

The recommended implementation order is:

1. Add segment and version metadata to recognition updates.
2. Add stale-result rejection in `TranslationManager` and the GTK application boundary.
3. Preserve previous translations and add a translating indicator.
4. Add focused tests for stale ordering, rewrites, clear, pause, and finalization.
5. Only after those tests pass, redesign the UI and add history/export modes.

No implementation should begin until the user approves this audit and the proposed Phase B
architecture.
