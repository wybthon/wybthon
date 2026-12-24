---
description: What changed in each release of Wybthon, and where to read about breaking changes.
---

# Changelog

Wybthon follows [Semantic Versioning](https://semver.org/). Until 1.0, a minor release (0.45 to 0.46) can break existing code, and a patch release doesn't. To hear about new versions, choose **Watch > Custom > Releases** on [GitHub](https://github.com/wybthon/wybthon).

## Breaking changes

The large releases were designed in [RFCs](../rfcs/index.md), and each one lists what it removed or renamed:

| Release | What changed | Details |
| --- | --- | --- |
| 0.46 | A component's parameters are its props | [RFC 0011](../rfcs/0011-engine-v10.md#breaking-changes) |
| 0.45 | Faster components, control flow, and hydration | [RFC 0010](../rfcs/0010-engine-v9.md#breaking-changes) |
| 0.44 | HTML event names, `{Component(...)}` in markup, and a smaller API | [RFC 0009](../rfcs/0009-engine-v8.md#breaking-changes) |
| 0.43 | Server functions, form actions, and a new router | [RFC 0008](../rfcs/0008-full-stack.md#breaking-changes) |
| 0.42 | Stores typed by your own data | [RFC 0007](../rfcs/0007-engine-v7.md#breaking-changes) |
| 0.41 | Boot snapshots, faster server rendering, and updates in place | [RFC 0006](../rfcs/0006-engine-v6.md#breaking-changes) |
| 0.40 | Faster mounting and removal | [RFC 0005](../rfcs/0005-engine-v5.md#breaking-changes) |
| 0.39 | The compiler | [RFC 0004](../rfcs/0004-engine-v4.md#breaking-changes) |
| 0.38 | Templates compiled from t-strings | [RFC 0003](../rfcs/0003-engine-v3.md#breaking-changes) |
| 0.37 | Typed props | [RFC 0002](../rfcs/0002-engine-v2.md#breaking-changes) |
| 0.36 | Server rendering and hydration | [RFC 0001](../rfcs/0001-server-rendering-and-hydration.md#breaking-changes) |

## Releases

This list leaves out changes to the docs, tests, and tooling. [CHANGELOG.md](https://github.com/wybthon/wybthon/blob/main/CHANGELOG.md) has everything, and a pull request's page has the details.

<!-- releases -->

## Next steps

- [Troubleshooting](troubleshooting.md) lists error messages, including the ones that code for older versions gives.
- [Contributing](contributing.md) describes how a change gets into a release.
