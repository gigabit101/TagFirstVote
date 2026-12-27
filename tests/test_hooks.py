"""Dependency-free regression checks for the Tag First Vote hook."""
import copy
import importlib.util
from pathlib import Path
import sys
import types

path = Path(__file__).resolve().parents[1] / "code" / "python" / "hooks.py"
spec = importlib.util.spec_from_file_location("first_vote_hooks", path)
hooks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hooks)


def fresh_duel(seed=2, **changes):
    return {
        "teams": [[{}, {}], [{}, {}]],
        "mode": "tag",
        "seed": seed,
        "responses": [],
        "passives": "-- SHADOW_RUN_RNG 2\n-- synthetic fixture\n",
        **changes,
    }


def test_injection():
    for seed in (2, 3):
        duel = fresh_duel(seed)
        original = copy.deepcopy(duel)
        assert hooks.inject(duel)
        script = duel["passives"]
        assert script.startswith("-- SHADOW_RUN_RNG 2\n")
        assert script.count(hooks.MARKER) == 1
        assert f"local chosen={seed % 2}" in script
        assert "Duel.SelectOption(0,100,101)" in script
        assert script.endswith("-- synthetic fixture\n")
        assert {**duel, "passives": original["passives"]} == original
        snapshot = copy.deepcopy(duel)
        assert not hooks.inject(duel)
        assert duel == snapshot


def test_exclusions():
    for duel in (
        None,
        fresh_duel(mode="pvp"),
        fresh_duel(mode="team"),
        fresh_duel(teams=[[{}], [{}]]),
        fresh_duel(responses=[{"seat": 0}]),
        fresh_duel(passives="unsupported script"),
        fresh_duel(seed="2"),
        fresh_duel(passives="-- SHADOW_RUN_RNG 2\nlocal flag=0x74616731"),
    ):
        before = copy.deepcopy(duel)
        assert not hooks.inject(duel)
        assert duel == before


def test_combined_strength():
    duel = fresh_duel(
        passives="-- SHADOW_RUN_RNG 2\nlocal flag=0x74616731\n" + hooks.TEAMWORK_SEAT
    )
    assert hooks.inject(duel)
    assert hooks.TEAMWORK_FIXED in duel["passives"]
    assert hooks.TEAMWORK_SEAT not in duel["passives"]


def test_prepare_scope():
    # No game files needed: exercise the real wrapper with a synthetic campaign.
    class TagCampaign:
        def __init__(self, room_code, mode="tag"):
            self.room_code = room_code
            self.mode = mode
            self.phase = "draft"
            self.duel = None

        def prepare(self):
            self.phase = "duel"
            self.duel = fresh_duel(mode=self.mode)
            return "prepared"

    original = TagCampaign.prepare
    module = types.ModuleType("tag_campaign")
    module.TagCampaign = TagCampaign
    previous = sys.modules.get("tag_campaign")
    sys.modules["tag_campaign"] = module
    try:
        hooks._install()
        wrapped = TagCampaign.prepare
        assert wrapped.__wrapped__ is original
        hooks._install()
        assert TagCampaign.prepare is wrapped
        for room, mode, expected in (
            ("ABCDE", "tag", True),
            (None, "tag", False),
            ("local", "tag", False),
            ("ABCDE", "pvp", False),
        ):
            game = TagCampaign(room, mode)
            assert game.prepare() == "prepared"
            assert (hooks.MARKER in game.duel["passives"]) == expected
    finally:
        if previous is None:
            sys.modules.pop("tag_campaign", None)
        else:
            sys.modules["tag_campaign"] = previous


def main():
    test_injection()
    test_exclusions()
    test_combined_strength()
    test_prepare_scope()
    print("PASS: vote injection, tie seed, exclusions, compatibility, replay guard and room scope")


if __name__ == "__main__":
    main()
