# Smart Retail Inventory workspace

Read [the eight-day project roadmap](Reference/AGENTS.md) in full before starting project work. Follow its workspace boundaries, checkpoints, approval requirements, and verification steps.

Read [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md) if present and verify the current checkpoint against the workspace. Keep `Reference/AGENTS.md` as the canonical roadmap and include it in the review of the Day 1 baseline so this link works in future checkouts.

## Maintain the project pipeline

Read [PROJECT_PIPELINE.md](PROJECT_PIPELINE.md) before planning a major feature. Before implementing it, update the relevant section with what will be built, why it is needed, and how it is intended to work. After implementation and verification, update the same section with what was actually built and any important decisions. Record development status and verification evidence in `PROJECT_PROGRESS.md`.

## One action at a time

Use simple English and follow this sequence for every project action, including reading, editing, running commands, and verifying results.

1. Before acting, briefly explain the single action and why it is needed.
2. Perform exactly one action.
3. Immediately tell the user where to go, what to open or run, what to check, and what result to expect.
4. Stop and wait for the user's explicit confirmation before taking another action.

Apply this rule to setup, coding, datasets, training, testing, GitHub, documentation, and deployment.

## Continuous GitHub maintenance

Keep GitHub current alongside development. Use the existing numbered work branches and one relevant issue and pull request per outcome. Reuse existing branches and reviews when possible. Review the changes, then commit and push meaningful updates regularly. Check GitHub Actions and resolve failures before requesting merge approval.

After passing checks, merge into main only when the user has explicitly authorized that merge. Verify the remote main SHA and synchronize local main using a fast-forward from a clean checkout. Preserve pending reviews and existing working changes. Keep README.md, PROJECT_PROGRESS.md and PROJECT_PIPELINE.md current. Keep credentials, datasets, reviewer information and model weights out of Git.

At the end of each major task, report the branch, commit SHA, pull request and actual CI results. Continue authorized maintenance and preparation without asking for separate approval for routine steps. Keep merge, deployment permissions, publication rights and paid services at their existing approval boundaries.
