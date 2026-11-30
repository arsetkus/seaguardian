# Public repository readiness review

Target: https://github.com/arsetkus/seaguardian. This is a preparation review,
not permission to create, push or expose a repository. No GitHub mutation or
history rewrite is performed in Mission 03.

## Ownership and license

Arset Kusnadi explicitly confirmed rights over the release material, including
contributor/employer permissions where applicable, and approved MIT adoption.
The root LICENSE now carries that name. ARKUS is not represented as an
incorporated company. Third-party SDK/runtime/tools remain excluded; see
[THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

## Original repository and history findings

The accepted Mission 02 head `f6192d8` had eight reachable commits, 105 historical
file blobs, 78 tracked files and 1,143,298 tracked bytes. Git reported 244.47 KiB
of loose object storage. Every reachable blob and commit identity was inspected
with bounded credential/path patterns, and tracked paths were checked for SDK,
binary, database and cache artifacts. This is a pattern review, not a secret
scanner certification or proof that no undisclosed copied code exists.

| Item | Finding | Publication treatment |
|---|---|---|
| API keys/private keys | No matching live credential patterns found in reachable blobs | Recheck final candidate; known test-only secrets are not production credentials |
| Commit contact information | Existing Git author/committer metadata contains a personal email | Do not push original history without a separate explicit contact/history decision |
| Private laptop paths | Found in 13 historical blobs, especially build logs/provenance and QNX_RUN | Preserve privately; publish derived sanitized evidence instead |
| Proprietary SDK / binaries / IFS | No such tracked artifact found; generated images remain ignored | Exclude all from source candidate; reviewers obtain tools/build locally |
| Runtime DB/private logs | Top-level runtime logs/database ignored; selected validation logs were intentionally tracked previously | Do not equate all tracked evidence with public-safe evidence |
| Dependencies/caches/builds | Not tracked; large local .tools directory is not repository source size | Exclude .tools, build, logs, .recovery and SDK/license folders |
| Project graphics | Inline/generated project SVG and actual UI capture, owner rights confirmed | Include selected assets and provenance; no stock/trademark artwork added |

`.gitignore` protects SDK/tool/build/runtime data and now ignores newly created
raw Mission 02 run directories. Already-tracked historical evidence stays
tracked/private; ignore rules do not remove old Git objects. There is no claim
that adding a .gitignore rule sanitizes history.

## Recommended release route

Prepare a separate **source-only candidate without .git**, containing the
reviewed current application/configuration, tests, build scripts, approved
LICENSE, English guides, assets and `docs/evidence/public/`. Keep this original
repository, its backups and Mission 02 raw evidence intact.

The candidate is a release snapshot, not a fictional reconstruction of prior
development. Its manifest identifies the original validated runtime commit and
hashes every included file. Owner approval is required before initializing a
new public history and publishing that exact candidate. This does not rewrite
or delete any original history. Do not use `git push --mirror`, publish this
original worktree wholesale or expose its .git directory.

Alternative: publishing original recovery history would require explicit owner
approval of the contact/path exposure or a separately approved sanitization
strategy. Mission 03 does not perform that alternative.

## Candidate contents and exclusions

Include `app/`, `engine/`, `qnx/`, `scripts/`, `tests/`, CMakeLists.txt,
.gitignore/.gitattributes, LICENSE, README and the selected English docs/assets.
Exclude original raw Mission 02/baseline/final evidence, private reports with
machine paths, concept-history material not needed to run the app, runtime
SQLite/serial captures, SDKs, tools, binaries and all Git identities/history.

The public evidence consists of:

- A derived Mission 02 summary with actual per-trial timing and test counts.
- A selected actual QNX console excerpt; omitted lines are disclosed.
- A sanitized Mission 03 clean-source reproduction summary and artifact hashes.
- Actual dashboard images plus a capture/asset provenance manifest.

Original evidence is unchanged. Sanitized summaries are labeled derivatives;
their hashes and original-source hashes support traceability without asserting
that all raw files are published. A candidate-local manifest records file size
and SHA256 and must be checked again after any edit.

## Approval/release checklist

- [x] Owner rights and MIT grant approved; root LICENSE created.
- [x] Source/history inventory and sensitive-path findings documented.
- [x] Source-only candidate policy and sanitized evidence prepared.
- [ ] Owner approves fresh public snapshot history and public attribution/contact choices.
- [ ] Owner approves exact candidate manifest and repository publication.
- [ ] Verify target repository access/visibility at publication time; this review
  does not claim it was created, inspected with account access or made public.
- [ ] Record public release commit, rerun candidate checks and verify links signed out.

See [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md). Video publication and
Devpost submission need their own approval. Publication readiness remains
**PARTIAL** until those source/publication decisions are made.
