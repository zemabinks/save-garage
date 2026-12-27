# Save Garage development standards

Apply these rules to every change on the maintained fork. Start with [current state](fork/STATUS.md), [branch workflow](fork/README.md) and relevant upstream instructions in [CONTRIBUTING.md](CONTRIBUTING.md). Verify the checkout, remote heads, active work and existing evidence before editing.

## Priorities, highest first

1. Save integrity, security and privacy
2. Reliability and correctness
3. Maintainability and upstream compatibility
4. Usability and accessibility
5. Responsiveness and performance
6. Resource efficiency
7. Visual and interaction refinement

Protect higher priorities. Preserve originals, backups, recoverable edits, settings, credentials, models and isolated profiles. Use disposable profiles and synthetic saves. Keep private data, signing keys and local evidence out of Git. Preserve direct PS5 and Xbox transfers and optional export.

## Engineering and review

- For the fork's optional interface follow [Zema Design visual guidance](fork/ZEMA-DESIGN.md), including the owner's in-game menu references. Keep the references private. Recheck every affected page and fallback in both designs.

- Understand the existing flow, dependencies and failure modes. Reproduce problems, measure the baseline and fix the cause. Choose the smallest maintainable change. Keep working APIs, formats and architecture. Avoid parallel implementations, speculative redesigns, unrelated churn and dependencies without clear benefit.
- Preserve NotHGM’s identity, typography, colours, layouts, components and tokens. Make the next action clear for beginners and efficient for regular users. Check control states, rapid input, stale replies, duplicate actions, focus, scroll and selection. Keep warnings and recovery paths. Use brief, interruptible motion only when useful.
- Exercise the actual interface, including keyboard, accessible names, reduced motion, narrow windows, scaling, translation and RTL where relevant. Supply before and after images for meaningful visual fixes.
- Target immediate feedback and ordinary local interactions around 100 ms or less where practical on modest hardware. Compare equivalent workloads and quality, separating cold and warm starts. Measure slower cases, frames, idle CPU, memory and GPU lifetime as relevant. Keep 3D optional. Never trade safety, features or fidelity for speed.
- Add focused regression coverage. Review the full diff, failure paths and actual user experience. Revisit uncertain results. Never weaken a test to pass. Distinguish measurements, simulations, packaged runs, physical consoles and human review. Document skips and limits.

## Integration and continuity

- Every HGM sync must pass the [Default and Zema Design compatibility gate](fork/UI-COMPATIBILITY.md) before the candidate can replace the last working build. Compare new, renamed, moved, changed and removed controls, sections, settings, dialogs, shortcuts and conditional or generated actions against the last reviewed upstream and fork revisions. Preserve fork-only features. Reuse the original controls, handlers and state, keep an in-context path to unfamiliar controls in Zema and test both designs for the same effects, visibility, labels, translations, keyboard operation and safeguards. Fix missing or unreachable actions and add coverage before accepting an update. A difference report or switching to Default does not satisfy this gate.

- Keep main a clean upstream mirror. Isolate contributions on clean upstream bases. Keep these instructions, fork identity, packaging, signing and distribution changes out of those branches. Compare upstream updates, retire superseded patches and test merges. Preserve open contributions including PR #391. Follow [NOTICE](NOTICE), attribution, support, current contribution and AI disclosure requirements. Obtain owner approval before any upstream submission.
- While an authorized goal is active, continue through testing, review, verified commits and focused pushes. Update the short checkpoint at milestones and interruptions. Avoid unrelated work, repeated builds and low-value polishing. Escalate real authorization, design, signing, human review and hardware needs. Finish when acceptance is demonstrated or record the precise blocker.
- Check the latest official release immediately before publishing, including after any wait for signing. Report a newer version separately and keep the approved build intact.
- Before integration or publication run the applicable full suite, JavaScript checks, graphical journeys and [native package checks](fork/desktop/README.md). Check save safety, visual and performance regressions and upstream compatibility. Keep a last-known-working version. Only publish authorized, clearly unofficial builds after the gates pass. Keep automatic installation off without independent pinned fork trust, consent, safe staging and tested recovery.
