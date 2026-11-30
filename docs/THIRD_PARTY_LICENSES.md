# Ownership and third-party inventory

Review date: 30 November 2026. Intended release: source only. No SDK, emulator,
compiler, runtime image or private recording is part of the release candidate.

## Project ownership

The Project Owner identified **Arset Kusnadi** as the intended copyright holder
in Mission 03. This identifies the nominated owner; it does not establish that
all contributor, employer or third-party rights have been cleared. The preserved
Git history begins with a recovery snapshot, not the original creation of each
file. Its author metadata is evidence of commits, not proof of legal ownership.
ARKUS is not represented as an incorporated company or separate legal owner.

| Project material | Provenance finding | Approval needed |
|---|---|---|
| `engine/`, `app/`, `tests/`, `scripts/`, `CMakeLists.txt` | Existing SeaGuardian work preserved in recovery baseline; subsequent changes made with AI coding assistance under the owner's direction | Owner confirms authorship/rights, all human contributors and any employer obligations |
| `qnx/*.build`, guest scripts | Project configuration using QNX tools and documented boot conventions; historical QNX_RUN cites the official minimal image example | Confirm any copied sample snippets and their applicable terms; no SDK implementation files included |
| HTML inline shield/check, illustrative test-area SVG, CSS | Inline project assets; no external icon/font/map package or image download found | Owner confirms these are project-owned or identifies their source |
| Mission 03 architecture/benchmark SVGs | Generated from project architecture and validated numeric data; editable source graphics | Covered by the proposed project license only after owner approval |
| Actual dashboard PNG captures | Captures of this project's simulated UI; no stock imagery, music or official logo artwork added | Owner approves public use; simulated coordinates must not be described as real vessel locations |
| Docs, concept brief and validation data | Project-authored/AI-assisted material and software output; original raw evidence remains private | Owner confirms rights and approves sanitized excerpts |

No vendored application library, package lockfile, remote font, analytics script,
paid API or external map tile service was found in the application. Python uses
its standard library (including sqlite3); the browser uses native DOM/fetch/SVG.
This review cannot detect undisclosed copying. The owner must resolve the above
attestations before a license grant is adopted.

## Dependency and tool inventory

| Component | Role / observed version | License / obligations | Release treatment |
|---|---|---|---|
| QNX SDP / OS 8.0, GCC 12.2 target toolchain, mkifs | Cross compiler, image builder, target OS | QNX development/runtime agreements and component-specific third-party terms; an SDK access license is not assumed to authorize redistribution | Obtain independently through QNX; exclude SDK, compiler and all generated binaries/images |
| QNX boot/runtime content | `multiboot.boot`, startup-x86, procnto-smp-instr, ldqnx, libc, libc++, libgcc_s, libm, libsecpol, libfsnotify, libz, pipe, devc-ser8250, ksh, toybox | Mixed proprietary and third-party component terms within the SDK; do not relicense as MIT | Build locally only; exclude even components that may separately have open-source upstreams because this bundled form was not cleared |
| QEMU 11.0.0 Windows bundle | TCG x86_64 emulator | GPL version 2; individual parts/firmware/libraries have other notices. Local COPYING and COPYING.LIB inspected | External prerequisite; no executable, firmware or DLL redistributed |
| Zig 0.17.1 bundle | Optional Windows host C++ compiler | Zig MIT; bundled LLVM/libc/toolchain pieces have separate terms. Local Zig LICENSE inspected | External prerequisite; no tool bundle or host binary redistributed |
| Python 3.13.15 | Host server, SQLite access, test/build helpers | PSF license and bundled third-party notices | External prerequisite; no Python runtime or SQLite binary vendored |
| Node.js v24.18.0 | JavaScript syntax and DOM regression harness | Node MIT plus bundled third-party notices | Optional external test prerequisite; not an application dependency |
| CMake 3.16+ | Optional portable host build configuration | BSD 3-Clause; not needed by the verified PowerShell route | External prerequisite; no CMake distribution included |
| Browser, Windows PowerShell, Git | UI, build orchestration and source retrieval | Respective vendor/open-source terms | External tools; no installers or binaries included |

No binary redistribution obligations are resolved by calling this project MIT.
Any later release of linked executables, QNX images or bundled tools requires a
new artifact-specific review, including runtime library obligations.

## Sources and review boundary

- [QNX license options](https://qnx.software/en/developers/get-started/qnx-everywhere/licensing): the relevant QNX Development License controls; distribution/production use requires separate authorization.
- [QNX Everywhere license acquisition](https://www.qnx.com/developers/docs/qnxeverywhere/introduction.html): each developer requests, accepts and deploys their own license.
- [Official QNX minimal configuration example](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.building/topic/config/minimal_configuration.html): design reference already acknowledged in the project.
- [QEMU licensing](https://www.qemu.org/docs/master/about/license.html), plus local COPYING/COPYING.LIB.
- [Zig license](https://github.com/ziglang/zig/blob/master/LICENSE), plus local Zig LICENSE.
- [Python license](https://docs.python.org/3/license.html), [Node notices](https://github.com/nodejs/node/blob/main/LICENSE), [CMake license](https://cmake.org/licensing/).
- [OSI MIT text](https://opensource.org/license/mit): permissive source license with retention of its copyright/permission notice and warranty disclaimer.

The account-specific accepted QNX agreement and any private employment contracts
were not retrieved. The owner must confirm their rights; engineering inspection
alone cannot settle ownership. Proposed MIT adoption applies only to material
the owner is entitled to license and never supersedes third-party terms.

## Decision record

Copyright holder: **Arset Kusnadi**. During Mission 03 the Project Owner explicitly
confirmed rights over the release material (including contributor/employer
permissions where applicable) and approved finalizing MIT. Root LICENSE is now
adopted for project-owned material. This attestation resolves the approval rows
above; undisclosed third-party material would require another review.
Publication remains a separate, unapproved decision.

## Mission 04 media-production tooling

These are local production prerequisites, not SeaGuardian runtime dependencies.
No tool/model/voice-bank binary is included in the source release candidate.

| Tool/material | Use and license finding | Treatment |
|---|---|---|
| Existing Playwright Core 1.64.0 / Chromium 156 | Actual isolated 1920×1080 browser capture; Playwright Apache-2.0, Chromium/parts retain upstream notices | Reused locally; no package/browser redistributed |
| Existing FFmpeg 9.0 full build | H.264/AAC editing, captions and media QA; configured GPL build with third-party libraries | Executed locally; no encoder/runtime bundle redistributed |
| Kokoro-82M model and voice bank | Offline generic synthetic English Michael (`am_michael`) narration; Adam preview (`am_adam`); upstream model card specifies Apache-2.0 | Official model artifacts downloaded and SHA256-verified; weights/voice bank stay ignored/private |
| kokoro-onnx 0.6.1 / ONNX Runtime 1.32.0 | Local CPU speech inference; package MIT notices retained in local installation | Installed only in ignored project tooling; no server/API receives narration |
| Phonemizer / eSpeak NG loader | Local pronunciation frontend; GPL notices for phonemizer/eSpeak retained in tooling | No library/data bundle redistributed; not a safety-engine dependency |
| Windows Zira first take | Existing offline Windows voice, later rejected as too mechanical | Superseded local master kept privately; not the selected narration |

Voice names are generic model presets, not a claim that a named real person
narrated the video. No voice cloning, stock music or purchased media is used.
The selected generated audio is disclosed in the video metadata. Owner must
review final media/attribution before publication; the source MIT license does
not replace any upstream tool/model terms.

References: [Kokoro model/license](https://huggingface.co/hexgrad/Kokoro-82M),
[voice presets](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md),
[kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx).
