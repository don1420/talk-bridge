Implementation Plan: Real-Time Translation for NowCaption
1. Project Overview
Objective

Extend NowCaption https://github.com/Techlm77/NowCaption with an optional real-time machine translation feature.

The initial implementation must support translation from English to Ukrainian using Argos Translate https://github.com/argosopentech/argos-translate .

The primary goal is to display translated subtitles alongside or instead of the original recognized speech, without disrupting the existing speech recognition functionality.

Core Principles
Fully offline translation.
No cloud services or external translation APIs.
Preserve all existing NowCaption functionality.
Minimal impact on CPU and memory consumption.
Non-blocking user interface.
Modular architecture allowing alternative translation engines in the future.
Translation must remain optional.
Existing behavior must remain unchanged when translation is disabled.
2. Initial Scope

The first implementation focuses on:

Source language: English (en).
Target language: Ukrainian (uk).
Translation engine: Argos Translate.
Translation mode: Real-time.
User interface: Existing GTK4 interface.
Platform: Linux.

The architecture should allow additional source and target languages in the future.

3. Architecture
3.1. Processing Pipeline

The translation pipeline should be implemented as an independent processing layer between speech recognition and subtitle presentation.

text
                 AUDIO INPUT
                      |
                      v
              Speech Recognition
                (NowCaption)
                      |
                      v
                Recognized Text
                  (English)
                      |
                      v
                Text Buffer
                      |
                      v
              Translation Manager
                      |
                      v
              Translation Engine
                 (Argos)
                      |
                      v
               Translated Text
                  (Ukrainian)
                      |
                      v
                GTK4 Interface
                      |
             +--------+--------+
             |        |        |
             v        v        v
          Original Translation Both

3.2. Architectural Requirements
Do not modify the existing speech recognition engine unless strictly necessary.
Keep translation processing independent of audio capture and speech recognition.
Do not execute translation operations on the GTK main thread.
Preserve original recognized text.
Translation errors must never interrupt speech recognition.
The application must work normally when translation is disabled.
The translation subsystem must be replaceable without modifying the main application logic.
4. Translation Module

Create a dedicated translation module.

Suggested structure:

text
src/
    translation/
        __init__.py
        base.py
        manager.py
        argos_engine.py
        model_manager.py
        text_buffer.py


This is a suggested structure, not a mandatory one.

Before implementation, inspect the existing project structure and adapt the proposed organization to the established conventions.

Avoid unnecessary restructuring.

4.1. TranslationEngine Interface

Define a common interface for all translation engines.

Example:

python
from abc import ABC, abstractmethod


class TranslationEngine(ABC):

    @abstractmethod
    def initialize(self):
        pass

    @abstractmethod
    def translate(self, text, source_lang, target_lang):
        pass

    @abstractmethod
    def is_available(self):
        pass

    @abstractmethod
    def get_supported_languages(self):
        pass

4.2. Initial Engine: Argos Translate

Implement:

ArgosEngine

Requirements:

Use the Argos Translate Python library.
Support English-to-Ukrainian translation.
Work completely offline after model installation.
Detect missing translation packages.
Handle initialization and translation errors.
Avoid repeated model initialization for every text fragment.
Reuse initialized translation resources where possible.

Official project:

https://github.com/argosopentech/argos-translate/

4.3. Future Translation Engines

The architecture should allow future implementations such as:

QuickMT.
NLLB-200.
Other compatible offline translation engines.

Do not implement these engines in the initial development phase.

5. Text Buffer and Translation Processing

Real-time speech recognition produces incomplete and continuously changing text.

Translating every individual word would produce poor results and unnecessary processing overhead.

Implement a text buffering mechanism.

Requirements
Receive recognized text fragments from NowCaption.
Accumulate text until a suitable translation unit is available.
Prefer complete sentences or meaningful text segments.
Submit translation requests asynchronously.
Preserve the original text.
Deliver translated text to the presentation layer.
Avoid duplicate translation requests.
Prevent outdated translation results from overwriting newer results.
Important Considerations

Speech recognition may update previously recognized text.

The implementation must first determine whether NowCaption provides:

Incremental text fragments.
Complete sentence events.
Partial recognition updates.
Finalized recognition results.

Adapt the buffering strategy to the actual recognition behavior.

Do not assume that every incoming recognition update represents new text.

Threading

Translation must run outside the GTK main thread.

Use Python threading or another mechanism compatible with the existing application architecture.

GTK interface updates must be scheduled through the appropriate GLib main-loop mechanisms.

The translation subsystem must not block:

Audio capture.
Speech recognition.
GTK event processing.
Queue Management

Prevent unlimited accumulation of pending translation tasks.

Requirements:

Limit pending translation requests.
Avoid translating obsolete partial text.
Prioritize the latest finalized text.
Handle slow translation operations gracefully.
Preserve the original subtitle display even when translation is delayed.
6. Subtitle Display Modes

Add three display modes.

6.1. Original

Display only the original recognized text.

6.2. Translation

Display only the translated Ukrainian text.

6.3. Both

Display original and translated text simultaneously.

Suggested layout:

text
---------------------------------
       Original subtitle

       How are you today?

---------------------------------
       Ukrainian translation

       Як ти сьогодні?
---------------------------------

Requirements
Preserve existing subtitle styling.
Maintain readability.
Handle different text lengths.
Avoid unnecessary interface flickering.
Ensure that changing display modes does not restart speech recognition.

Default mode: Original.

7. User Interface Integration

Add a Translation section to the existing settings menu.

Suggested settings:

text
Translation
    Enable Translation              [OFF]

    Source Language                 English
    Target Language                 Ukrainian

    Translation Engine              Argos Translate

    Display Mode                    Original

    Language Model
        Status                      Not Installed
        [Download]
        [Remove]

Requirements
Follow existing GTK4 interface conventions.
Reuse existing settings and configuration mechanisms.
Persist user preferences.
Display translation engine status.
Display language model installation status.
Provide meaningful error messages.
Do not introduce unnecessary UI complexity.

The translation settings must not affect existing NowCaption settings.

8. Language Model Management

Argos Translate uses separately installed translation packages.

Implement a model management component.

Required Features
Check whether the required language package is installed.
Identify the English-to-Ukrainian translation package.
Download the package only after explicit user action.
Display download progress where supported.
Validate downloaded package integrity.
Install the package.
Detect installation errors.
Allow removal of installed packages.
Display the current installation status.
Offline Operation

After installation:

Translation must work without internet access.
No external translation APIs may be used.
No audio or recognized text may be transmitted to remote services.

Do not download translation models automatically without user consent.

9. Configuration and Persistence

Integrate translation settings into the existing configuration system.

Suggested configuration:

json
{
    "translation_enabled": false,
    "translation_source_language": "en",
    "translation_target_language": "uk",
    "translation_engine": "argos",
    "translation_display_mode": "original"
}


This is an illustrative configuration.

Use the existing NowCaption configuration format and storage mechanisms rather than introducing a separate configuration system.

10. Error Handling

The translation subsystem must fail independently of the main application.

Handle at least the following situations:

Argos Translate is not installed.
Translation package is missing.
Translation package installation fails.
Translation initialization fails.
Translation operation fails.
Invalid or empty text is received.
Network connection is unavailable during model download.
Translation takes too long.
Application is shutting down while translation is running.

In all cases, the original speech recognition functionality must remain operational.

Do not expose technical stack traces directly to ordinary users.

Provide useful diagnostic information in application logs.

11. Performance Requirements

The translation subsystem should:

Avoid blocking the GTK main loop.
Avoid blocking audio processing.
Reuse initialized translation resources.
Minimize unnecessary translation operations.
Limit pending requests.
Avoid excessive memory consumption.
Handle long-running sessions.
Remain responsive on typical Linux desktop hardware without a dedicated GPU.

Measure actual translation latency and resource consumption during testing.

Do not introduce arbitrary performance assumptions without measurement.

12. Privacy and Security

The initial implementation must be fully local.

Requirements:

No cloud translation services.
No external translation APIs.
No telemetry related to translated content.
No transmission of recognized speech to third-party services.
Translation models must be downloaded only with user consent.

Review third-party dependencies and model distribution licenses before including them in application packages.

13. Testing

Implement appropriate tests for the following scenarios.

Functional Tests
Application starts with translation disabled.
Existing subtitle functionality remains unchanged.
Argos Translate initializes successfully.
English-to-Ukrainian translation works.
Original mode works.
Translation mode works.
Both mode works.
Display mode can be changed without restarting the application.
Error Handling Tests
Translation library is unavailable.
Language package is missing.
Model installation fails.
Translation fails.
Empty text is received.
Internet connection is unavailable.
Application shuts down during translation.
Performance Tests
Continuous speech recognition.
Rapid recognition updates.
Long sentences.
Long-running sessions.
Slow translation operations.
Large amounts of incoming text.
Offline Tests

After installing the translation package:

Disconnect from the internet.
Start NowCaption.
Enable translation.
Verify English-to-Ukrainian translation.
Verify that no external services are required.
14. Development Phases

Implement the feature incrementally.

Phase 1: Project Analysis

Before modifying any files:

Inspect the complete NowCaption source code.
Identify the speech recognition output interface.
Identify subtitle rendering components.
Identify GTK4 threading and event-loop conventions.
Identify configuration storage mechanisms.
Identify dependency management conventions.
Identify existing testing infrastructure.

Deliverable:

A short technical analysis describing where and how translation should be integrated.

Do not modify application code during this phase.

Phase 2: Translation Core

Implement:

TranslationEngine interface.
ArgosEngine.
TranslationManager.
Basic English-to-Ukrainian translation.

Test the translation independently of the GTK interface.

Phase 3: Integration

Connect the translation subsystem to the existing speech recognition output.

Implement:

Text buffering.
Translation task processing.
Background execution.
Result delivery.
Error isolation.

Verify that existing speech recognition remains unaffected.

Phase 4: GTK4 Interface

Implement:

Translation settings.
Enable/disable functionality.
Display modes.
Model installation status.
User feedback and error messages.
Phase 5: Testing and Optimization

Perform functional, performance, and offline tests.

Fix issues without introducing unnecessary architectural changes.

15. Acceptance Criteria

The implementation is considered complete when:

Existing NowCaption functionality is preserved.
Translation is optional.
English-to-Ukrainian translation works offline.
Argos Translate is integrated as an independent engine.
Translation does not block the GTK main thread.
Translation does not interrupt speech recognition.
Original mode works.
Translation mode works.
Both mode works.
User settings persist after application restart.
Language models can be installed and removed.
Missing models are handled correctly.
Translation errors do not crash the application.
The application works without internet access after model installation.
Relevant automated tests pass.
16. Instructions for the AI Coding Agent
Mandatory Rules
Analyze the existing codebase before making changes.
Do not assume the repository structure matches this document.
Follow existing coding conventions.
Preserve existing application behavior.
Avoid unnecessary refactoring.
Do not replace existing speech recognition functionality.
Do not introduce cloud dependencies.
Do not block the GTK main loop.
Implement functionality incrementally.
Test each development phase.
Important

This document describes the desired architecture and behavior, not permission to rewrite the application.

If the existing NowCaption architecture suggests a simpler or more appropriate implementation:

Explain the proposed deviation.
Describe its advantages and disadvantages.
Wait for approval before making substantial architectural changes.
Final Deliverables

Upon completion, provide:

List of modified files.
List of newly created files.
Description of architectural changes.
Dependency changes.
Installation instructions.
Translation model installation instructions.
Test results.
Known limitations.
17. Out of Scope for Initial Release

Do not implement the following features in the first development phase:

Cloud translation providers.
Automatic language detection.
Voice synthesis.
Speech dubbing.
Translation history.
Multiple simultaneous translation engines.
Advanced translation customization.
Additional translation models.

These features may be considered in future releases.

18. Project Philosophy

The primary objective is to extend NowCaption, not to create a completely new application.

The implementation should remain lightweight, modular, maintainable, privacy-friendly, and fully compatible with the original project's purpose.

Preserve what already works. Add translation as an independent capability.