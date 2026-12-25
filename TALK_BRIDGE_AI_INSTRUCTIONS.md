Talk Bridge — AI Agent Development Instructions

1\. Role and Objective



You are a Senior Software Engineer, UI/UX Designer, and Real-Time Audio Processing Specialist.



Your task is to audit, improve, and modernize the Talk Bridge project:



Repository: https://github.com/don1420/talk-bridge



Talk Bridge is an application designed to capture English-language audio, transcribe spoken English, and simultaneously translate it into Ukrainian.



The primary objective is to transform Talk Bridge into a modern, reliable, user-friendly real-time bilingual transcription and translation application.



The user should be able to listen to English-language content while comfortably reading its Ukrainian translation with minimal delay and without unnecessary interaction with the application.



IMPORTANT: Do not start by rewriting the entire application. First investigate the existing implementation, identify the actual problems, and prepare a technical improvement plan.

2\. Main Problems to Solve



The current application has several issues that need to be investigated and addressed:



&#x20;   Ukrainian translations sometimes flicker.

&#x20;   Translations occasionally appear only after the audio or video playback is paused.

&#x20;   Transcription and translation updates are not sufficiently synchronized.

&#x20;   The user interface is not sufficiently informative or convenient.

&#x20;   Users cannot always understand the current audio processing status.

&#x20;   The overall reading experience needs improvement.



The goal is to identify the actual technical causes rather than simply hide the symptoms through visual changes.

3\. Phase A — Technical Audit



Before making any modifications:



&#x20;   Analyze the repository structure.

&#x20;   Identify the programming languages, frameworks, and libraries used.

&#x20;   Investigate the audio capture mechanism.

&#x20;   Identify the speech recognition tools and services.

&#x20;   Investigate the translation engine.

&#x20;   Analyze communication between the transcription and translation components.

&#x20;   Determine how transcription and translation results are delivered to the UI.

&#x20;   Investigate asynchronous operations, message queues, and error handling.

&#x20;   Identify the causes of translation flickering and delays.

&#x20;   Review existing tests and application startup procedures.



Pay particular attention to:



&#x20;   Partial transcription results.

&#x20;   Final transcription results.

&#x20;   Debouncing and batching.

&#x20;   Asynchronous request handling.

&#x20;   Race conditions.

&#x20;   State management.

&#x20;   Repeated translation requests.

&#x20;   UI component updates and text replacement.

&#x20;   Audio stream lifecycle management.



Audit Deliverable



Create:



docs/TECHNICAL\_AUDIT.md



The document must contain:



&#x20;   Current application architecture.

&#x20;   Audio data processing flow.

&#x20;   Identified technical problems.

&#x20;   Root causes of translation instability.

&#x20;   Recommended technical solutions.

&#x20;   Potential risks associated with the proposed changes.



Do not make assumptions about technologies or functionality that are not actually present in the repository.

4\. Phase B — Improve Real-Time Transcription and Translation



This is the highest-priority development phase.



The objective is to provide smooth, continuous, and synchronized English transcription and Ukrainian translation.

4.1. Separate Text States



Implement three logical text states.

LIVE



Text currently being recognized.



Requirements:



&#x20;   Display text as soon as intermediate recognition results become available.

&#x20;   Visually distinguish live text from finalized text.

&#x20;   Allow the text to change as additional recognition results arrive.

&#x20;   Avoid unnecessary UI updates.



TRANSLATING



Text currently being translated.



Requirements:



&#x20;   Never clear the previous translation while waiting for an updated result.

&#x20;   Display a subtle translation status indicator.

&#x20;   Do not block transcription while translation is processing.

&#x20;   Preserve the previous valid translation until a newer result is ready.



FINAL



Completed transcription segment and its corresponding translation.



Requirements:



&#x20;   Remain unchanged while subsequent segments are processed.

&#x20;   Be preserved in the session history.

&#x20;   Avoid being unnecessarily recreated or replaced during subsequent UI updates.

&#x20;   Maintain synchronization between the original text and its translation.



4.2. Streaming Processing Architecture



Implement or improve the following processing logic:



&#x20;   Receive an intermediate speech recognition result.

&#x20;   Display the available English text immediately.

&#x20;   Start translation of the available text asynchronously.

&#x20;   Receive the translation result.

&#x20;   Update only the corresponding text segment.

&#x20;   Receive the final transcription result.

&#x20;   Finalize the English transcription segment.

&#x20;   Update and finalize its Ukrainian translation.

&#x20;   Continue processing the next segment.



Translation must run asynchronously and independently of the speech recognition process.

4.3. Prevent Translation Flickering



Implement the following principles:



&#x20;   Never clear the translation while waiting for new results.

&#x20;   Do not replace the entire text container when updating an individual segment.

&#x20;   Avoid unnecessary repeated translation requests.

&#x20;   Use stable identifiers for transcription segments.

&#x20;   Implement version control for asynchronous responses.

&#x20;   Ignore outdated translation responses when a newer version of the same segment already exists.

&#x20;   Preserve finalized segments independently of the current LIVE segment.

&#x20;   Avoid resetting UI state during routine updates.



An important requirement is preventing slower responses from overwriting newer translations.

4.4. Partial Translation



Investigate the possibility of translating incomplete sentences.



Find an appropriate balance between:



&#x20;   Translation speed.

&#x20;   Grammatical correctness.

&#x20;   Contextual accuracy.

&#x20;   Number of translation requests.



Do not send a separate translation request for every individual token.



Use small text chunks and adaptive debouncing.



As an initial experimental configuration, consider a 300–500 ms delay after text updates.



The translation should progressively improve as more context becomes available without producing visible flickering.



Do not present an incomplete translation as final when its meaning may change significantly.

5\. Phase C — Redesign the User Interface



Create a modern, minimalistic, functional interface.

Design Direction



&#x20;   Modern desktop application.

&#x20;   Dark theme by default.

&#x20;   Clear typography.

&#x20;   Excellent text readability.

&#x20;   Minimal unnecessary elements.

&#x20;   Smooth and subtle transitions.

&#x20;   Visually stable text rendering.

&#x20;   Consistent spacing and layout.



Avoid excessive animations and decorative elements.

5.1. Main Application Screen



Implement the following components.

Top Navigation Bar



Include:



&#x20;   Talk Bridge application name.

&#x20;   Connection status indicator.

&#x20;   Audio capture status.

&#x20;   Source language selection.

&#x20;   Target language selection.

&#x20;   Settings access.



Main Content Area



Provide two primary content panels.



ENGLISH — ORIGINAL



&#x20;   English transcription.

&#x20;   Current LIVE segment.

&#x20;   History of completed segments.



UKRAINIAN — TRANSLATION



&#x20;   Ukrainian translation.

&#x20;   Corresponding transcription segments.

&#x20;   Translation status indicator for the current segment.



English transcription and Ukrainian translation must be visually associated with each other.

Bottom Control Panel



Include:



&#x20;   Start / Stop.

&#x20;   Pause / Resume.

&#x20;   Clear current session.

&#x20;   Copy text.

&#x20;   Export transcript.

&#x20;   Automatic scrolling toggle.



5.2. Processing Status Indicators



Implement clear status indicators:



&#x20;   Ready — application is ready.

&#x20;   Listening — audio is being captured.

&#x20;   Transcribing — speech recognition is running.

&#x20;   Translating — translation is in progress.

&#x20;   Paused — processing is paused.

&#x20;   Error — an error occurred.

&#x20;   Reconnecting — connection recovery is in progress.



Users must always understand what the application is doing.

5.3. Three Display Modes



Implement three interface modes.

Mode 1 — Dual Captions



This should be the primary mode.



Requirements:



&#x20;   English text displayed above or to the left.

&#x20;   Ukrainian translation displayed below or to the right.

&#x20;   Current segment visually highlighted.

&#x20;   Completed segments preserved in history.

&#x20;   Original and translated segments remain synchronized.



Mode 2 — Floating Overlay



A compact window displayed over other applications.



Requirements:



&#x20;   Semi-transparent background.

&#x20;   Large, readable subtitles.

&#x20;   English original and Ukrainian translation.

&#x20;   Adjustable window size.

&#x20;   Transparency settings.

&#x20;   Minimal controls.

&#x20;   Always-on-top support where technically possible.



Before implementation, investigate the capabilities of the existing platform and framework.

Mode 3 — Transcript History



A complete session history interface.



Requirements:



&#x20;   English original.

&#x20;   Ukrainian translation.

&#x20;   Segment-based organization.

&#x20;   Search functionality.

&#x20;   Copy functionality.

&#x20;   Export to TXT and Markdown.



6\. Phase D — UX Improvements and Additional Features



Implement the following capabilities:



&#x20;   Adjustable font size.

&#x20;   Customizable original and translation colors.

&#x20;   Adjustable text panel widths.

&#x20;   Automatic scrolling.

&#x20;   Ability to temporarily disable automatic scrolling.

&#x20;   Copy individual segments.

&#x20;   Copy the complete transcript.

&#x20;   Export transcription and translation.

&#x20;   Save session history.

&#x20;   Configure LIVE text display behavior.

&#x20;   Configure the number of visible text lines.

&#x20;   Provide convenient session controls.



Do not overload the main application screen.



Move rarely used configuration options into a separate settings window or panel.

7\. Phase E — Performance and Stability



Investigate and optimize:



&#x20;   CPU and RAM consumption.

&#x20;   Performance during long transcription sessions.

&#x20;   Memory leaks and unnecessary object retention.

&#x20;   Excessive translation requests.

&#x20;   Proper audio stream termination.

&#x20;   Recovery after temporary connection loss.

&#x20;   API error handling.

&#x20;   Fast speech recognition scenarios.

&#x20;   Long pauses in speech.

&#x20;   UI responsiveness.



The interface must remain responsive during extended usage.



Never block the UI thread with network requests or audio processing.

8\. Phase F — Testing



Create test scenarios covering:



&#x20;   Continuous English speech.

&#x20;   English speech with short pauses.

&#x20;   English speech with long pauses.

&#x20;   Fast speech.

&#x20;   Multiple speakers.

&#x20;   Long sentences.

&#x20;   Short individual phrases.

&#x20;   Temporary internet connection loss.

&#x20;   Connection recovery.

&#x20;   Continuous operation for 30–60 minutes.



Pay special attention to:



&#x20;   No translation flickering.

&#x20;   No loss of finalized segments.

&#x20;   Correct segment ordering.

&#x20;   No outdated translation overwriting newer results.

&#x20;   Synchronization between original and translated text.

&#x20;   UI responsiveness.



Performance Metrics



Measure:



&#x20;   Time between audio capture and transcription display.

&#x20;   Time between English transcription and Ukrainian translation display.

&#x20;   Number of repeated translation requests.

&#x20;   Number of processing errors.

&#x20;   UI responsiveness and stability.



Do not establish unrealistic latency targets without measuring actual performance using the existing services and hardware.



Document the measured results.

9\. Development Rules and Constraints



Follow these rules throughout development:



&#x20;   Do not rewrite the entire project without a justified technical reason.

&#x20;   Preserve existing functionality that already works correctly.

&#x20;   Do not replace existing transcription or translation tools without technical justification.

&#x20;   Avoid unnecessary new dependencies.

&#x20;   Do not modify APIs or configurations without checking compatibility.

&#x20;   Do not leave incomplete functionality undocumented.

&#x20;   Implement proper error handling.

&#x20;   Write clean, maintainable, and understandable code.

&#x20;   Follow the existing project coding conventions.

&#x20;   Run relevant tests after every significant development phase.

&#x20;   Keep the application compatible with its existing supported platforms.

&#x20;   Preserve existing user settings and configuration formats whenever possible.

&#x20;   Do not expose API keys, credentials, or sensitive configuration values.

&#x20;   Do not claim that functionality works unless it has actually been tested.



If a problem requires architectural changes, explain the reason and proposed solution before implementing major modifications.



Do not hide limitations imposed by external services.

10\. Implementation Roadmap



Work incrementally.

Phase A — Audit



&#x20;   Investigate the repository.

&#x20;   Identify the actual causes of existing problems.

&#x20;   Create TECHNICAL\_AUDIT.md.

&#x20;   Prepare an implementation plan.



Phase B — Streaming Stability



&#x20;   Eliminate translation flickering.

&#x20;   Implement stable transcription segments.

&#x20;   Separate LIVE and FINAL states.

&#x20;   Improve asynchronous translation handling.

&#x20;   Resolve race conditions.

&#x20;   Preserve completed translations.



Phase C — Interface Redesign



&#x20;   Create a modern main screen.

&#x20;   Implement Dual Captions.

&#x20;   Add processing status indicators.

&#x20;   Improve text readability.

&#x20;   Add basic interface settings.



Phase D — Additional Display Modes



&#x20;   Implement Floating Overlay.

&#x20;   Implement Transcript History.

&#x20;   Add export functionality.

&#x20;   Add advanced configuration options.



Phase E — Testing and Optimization



&#x20;   Test all major scenarios.

&#x20;   Measure processing latency.

&#x20;   Verify application stability.

&#x20;   Fix identified issues.

&#x20;   Update documentation.



Do not move to the next major phase until the current phase has been reviewed and its critical requirements have been verified.

11\. Expected Final Result



Talk Bridge should become an application that:



&#x20;   Captures English-language audio in real time.

&#x20;   Displays English transcription with minimal delay.

&#x20;   Provides Ukrainian translation as quickly as technically possible.

&#x20;   Does not flicker or lose text.

&#x20;   Preserves synchronization between original and translated segments.

&#x20;   Provides a modern and intuitive interface.

&#x20;   Allows users to review transcription history.

&#x20;   Supports convenient reading while watching videos.

&#x20;   Remains stable during extended usage.

&#x20;   Provides clear feedback about processing status.



Primary Quality Goal



The user must be able to watch English-language videos without constantly interacting with the application and comfortably read the Ukrainian translation with minimal delay.



The application should feel like a reliable real-time bilingual subtitle system rather than a traditional transcription tool.

12\. First Task — Start with the Audit



Begin with Phase A only.



Do not modify any application code before completing the initial audit.



Your first tasks are:



&#x20;   Investigate the repository.

&#x20;   Identify the actual reason for translation flickering.

&#x20;   Determine why translations sometimes appear only after playback pauses.

&#x20;   Analyze the current transcription and translation pipeline.

&#x20;   Propose a concrete architecture for fixing the identified problems.

&#x20;   Describe the proposed user interface.

&#x20;   Prepare a list of files that will need modification.

&#x20;   Identify potential risks and compatibility concerns.

&#x20;   Create docs/TECHNICAL\_AUDIT.md.



After completing the audit:



&#x20;   Present your findings.

&#x20;   Explain the root causes.

&#x20;   Provide the proposed implementation plan.

&#x20;   Identify the expected benefits and risks of each major change.



Wait for user approval before starting large-scale modifications.



Do not invent test results, repository functionality, or technical capabilities that have not been verified.

Final Development Principle



Prioritize functional correctness, translation stability, and low latency before visual polish.



A beautiful interface with unstable translation is not a successful result.



The ultimate goal is to make Talk Bridge a dependable, comfortable, and intelligent real-time English-to-Ukrainian translation companion.

