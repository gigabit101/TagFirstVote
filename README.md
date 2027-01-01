# Tag First Vote 1.2.0

An online cooperative Tag Duel add-on for Yu-Gi-Oh! Rogue Duelist 0.2.69.

At the start of each **new** cooperative Tag Duel, before opening hands are drawn, the host and guest each receive a built-in **Go first / Go second** choice. These are relative to the person voting. If the votes agree, that person opens; if both players request the same position, a deterministic 50/50 tiebreak based on the duel seed decides.

The vote uses OCGCore's normal Tag Swap messages and duel selections rather than custom network messages. The game journals the votes along with ordinary duel responses, so resuming a voted duel replays the same choices. The chosen duelist receives the team's first playable turn with their own deck, hand and Extra Deck. When opponents start, the game inserts a skipped backend turn that automatically rotates the active teammate. The mod compensates for that rotation and displays the actual opening team above the vote on both clients. Normal Tag rotation continues; the original coin toss and relic turn-order rules are never changed.

- Online cooperative campaign only; no solo or PvP finale vote.
- Active duels started before installing the mod are untouched.
- Does not create a separate campaign save.
- Includes compatibility for the known Combined Strength relic from Tag Teamwork 1.1.0.
- Verified with Tag Packet Compact: compressed and uncompressed scripts produced identical native duel traces.
- Tested in the installed OCGCore engine: all vote combinations and both tie outcomes, correct opening hand/deck, subsequent Tag rotation, identical replay, and Combined Strength partner Tribute Summon. Live multiplayer UI testing is still required.

## Install

Install this ZIP through the in-game Mods menu, trust the Python code, enable it and restart both clients. Install the same version on both clients. At the opening vote, **Go first** means you want to be the first acting teammate on your team's playable turn; **Go second** means you want your partner to start. The opening-team banner distinguishes the two cases. The guest also sees the host’s vote and the complementary choice that would agree with it, before selecting their own vote. The host vote is encoded in the normal guest choice order and survives replay/resync without extra messages. If opponents go first, the teammate who was not selected is active for the opening opponent turn before rotation.

For a disagreement, the duel seed breaks the tie without consuming RNG or activating coin-toss effects. A game update or unknown Combined Strength script may cause the mod to skip injecting the vote rather than modifying unknown code.

## Compatibility

- Rogue Duelist 0.2.69 tested. Both clients should install the same version.
- Tags apply solely to newly prepared online cooperative campaign duels.
- No changes to existing duel journals, installed game files, or saved campaign progress.
- An unknown engine or Combined Strength implementation may cause the mod to skip the vote.

## In-game updates

Install 1.1.1 or later once from GitHub Releases. The game will then find newer tagged releases using the manifest's updateUrl. Open Mods and select Check for updates, or enable automatic updates. Restart after updating and approve any changed executable code when prompted. Both Tag players must use the same mod versions.

## Development

```text
mod.json                 Mod metadata and version
code/python/hooks.py     Online Tag hook and native Lua vote
code/main.js             Opening-team banner (native vote only)
tests/test_hooks.py      Dependency-free synthetic regression checks
tests/test_ui.mjs        Dependency-free UI decoration checks
build.ps1                Builds the installable mod ZIP
.github/workflows/       GitHub Actions tagged-release automation
```

Build locally with PowerShell 5.1 or 7:

```powershell
./build.ps1
```

The package is written to `dist/TagFirstVote-<version>.zip`. Only the manifest, README and runtime hooks are included.

Run the regression checks with Python 3:

```sh
python3 tests/test_hooks.py
```

The repository tests exercise injection, exclusions, tie selection, replay guards and the known relic compatibility rule without game assets. The original integration tests used the installed game's OCGCore and Python runtime locally; no private game files, save data or generated Lua fixtures are included here.

## Tagged releases

Update `mod.json` and the changelog, then commit and push the matching version tag:

```sh
git tag v1.1.1
git push origin v1.1.1
```

GitHub Actions runs on a hosted Ubuntu runner, validates the tag, runs regression and syntax checks, builds and verifies the ZIP, and publishes it to GitHub Releases. Tags with or without the leading `v` are supported. No personal access token or extra secrets are required. The workflow will not overwrite an existing release asset.

Download the named **TagFirstVote-<version>.zip** release asset, not GitHub's generated source archives.

## Reporting issues

Include both game and mod versions, whether you hosted or joined, your choices and what happened. Avoid posting room codes, personal information, save files or game/runtime dumps publicly.

## Changelog

- **1.2.0** - Guest sees the host’s opening preference and the choice needed to agree.

- **1.1.1** - Enable built-in GitHub update checks; no gameplay changes.

- **1.0.0** — Native opening-player vote with deterministic tie handling, supported Tag rotation and Combined Strength compatibility.

Created by **Gigabit101**. Unofficial fan-made mod, not affiliated with the game developers or Konami.

In the Mods menu, **Copy GitHub link** copies this mod’s latest GitHub release URL. If the clipboard is unavailable, select and copy the displayed link manually.
