# Proposed MIT license — review draft only

Status: historical proposal, **ADOPTED in Mission 03** after explicit Project
Owner rights confirmation and MIT approval. Root LICENSE is authoritative.

## Ownership and dependency review

| Material | Local finding | Required decision before publication |
|---|---|---|
| SeaGuardian C++/Python/JS/HTML/CSS, scripts and docs | Present in the preserved local baseline and Mission 02 commits | Owner confirms authorship, contributors and authority to license |
| QNX SDP, runtime libraries, boot components, mkifs output | External SDK; generated executables/images ignored | Remain under QNX terms; exclude proprietary components from source release |
| QEMU and bundled firmware/DLLs | External tool bundle in ignored .tools | Exclude binaries; retain upstream notices locally; re-review obligations if redistribution is proposed |
| Zig/compiler bundle, Python and Node | Build/test tools outside the proposed source release | Exclude tool bundles; document prerequisites rather than redistribute |
| Historical and new evidence | Text/JSON/log excerpts reviewed for credential patterns | Owner approves sharing host paths, platform metadata and simulated test positions |

No npm/pip application dependencies were added in Mission 02. Python uses its
standard library; the dashboard has no bundled third-party JS framework.
This inventory does not establish historical ownership or resolve all upstream
license obligations. The owner subsequently confirmed rights and approved MIT
in Mission 03; the root LICENSE has now been created.

## Proposed text after approval

Replace the owner placeholder only after confirmation:

```text
MIT License

Copyright (c) 2026 Arset Kusnadi

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Mission 03 review: Arset Kusnadi is the owner name supplied by the Project Owner.
The owner subsequently approved this text and confirmed contributor/employer
rights for the release scope in THIRD_PARTY_LICENSES.md. Root LICENSE is
authoritative. ARKUS is not treated as an incorporated entity.
