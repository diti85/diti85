<a href="https://github.com/diti85">← Back to my profile</a>

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="../assets/how-i-ship-m.svg">
    <img src="../assets/how-i-ship.svg" width="100%" alt="How I ship">
  </picture>
</p>

# How I ship

I build with AI coding agents. In the two products on my profile, most commits were written by an agent working to my direction. My part is the design, the decisions, and the gate every change has to pass before it reaches production.

## The setup

**One task, one worktree.** Each agent works in its own git worktree, so several can run at once without touching each other's files. Dependencies are shared copy-on-write, so a new worktree is ready in seconds. At its peak one repository had more than 60.

**Hooks instead of reminders.** Claude Code hooks block edits and builds in the shared checkout, lint on every edit, and stop a command that would print a secret. A rule that matters is enforced by a script, not written in a prompt.

**One gate to production.** A single ship script rebases on main, runs the checks and the full test suite, applies database migrations, pushes, waits for the deploy, and then checks the health of the live site. For the larger product the tests are split across 16 runners. If any step fails, nothing ships.

**Cleanup by patch, not by hash.** A worktree is removed once its changes are on main, compared by content, so a rebase or a squash does not leave strays behind.

**Decisions on file.** Each product keeps its rules and decisions in the repository, more than 300 decision records in one of them, so a new agent session starts with the same context I have.

## What it adds up to

About 3,900 contributions in the last twelve months, two products in production, and more than 8,000 automated tests guarding them.
