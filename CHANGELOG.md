# Changelog

All notable changes to Sushi are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## Unreleased

### Added

- When Insane Mode cannot switch on, a toast says why and offers the way to
  fix it.
- Scanned PDF CVs, and CVs saved as PNG, JPG or WEBP, are read with OCR on your
  computer (#1). A picture CV is attached to applications as a PDF.

### Fixed

- Form filling now handles web-component (shadow DOM) fields, fields with no id
  or name, hidden upload boxes, Yes/No buttons, rich-text boxes, multi-step
  forms, embedded forms on other servers and phone country code lists.
- The company list that scans add to is kept with your data, not inside the
  program folder, which installed apps cannot write to.
- macOS and Linux: the window can be resized and uses the system frame,
  sign-in terminals open reliably, Ollama installs with Homebrew on macOS, tools
  installed through nvm, Volta, bun or pnpm are found, and shortcuts and fonts
  match the system.
- Sidebar: Settings is highlighted when open, long names are shortened cleanly,
  the Home alert is labelled and stays visible when folded, rows work from the
  keyboard, and the folded state is remembered.

## [Unreleased]

### Added

- Contributing guide, code of conduct, security policy, and issue and pull
  request templates.
- Licence files for the bundled Bricolage Grotesque and Hanken Grotesk fonts.

### Fixed

- README links now point to the `getsushi/sushi` repository.

## [0.1.0] - 2026-11-19

First public release.

### Added

- CV reading from PDF, DOCX and TXT, with a profile you can correct.
- Job discovery from 13 ATS platforms and eight job-feed sites, with match
  scores and reasons.
- Browser form filling, Insane Mode with a daily limit, and review before
  submit.
- Answer memory that learns from your corrections.
- Cover letters, resume builder, application tracking with CSV export, and an
  assistant panel.
- Support for Claude Code, Groq, Gemini, OpenAI, Anthropic and Ollama models.
- Released under the MIT License.

[Unreleased]: https://github.com/getsushi/sushi/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/getsushi/sushi/releases/tag/v0.1.0
