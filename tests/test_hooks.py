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


def fresh_duel(seed=2, opponent_first=False, **changes):
    return {
        "teams": [[{}, {}], [{}, {}]],
        "mode": "tag",
        "seed": seed,
        "responses": [],
        "passives": "-- SHADOW_RUN_RNG 2\n-- SHADOW_RUN_AI {\"firstPlayer\": "+str(int(opponent_first))+"}\n"+(hooks.SKIP+"\n" if opponent_first else "")+"-- synthetic fixture\n",
        **changes,
    }


def test_injection():
    for seed, opponent_first in ((2,False),(3,False),(2,True),(3,True)):
        duel = fresh_duel(seed,opponent_first)
        original = copy.deepcopy(duel)
        assert hooks.inject(duel)
        script = duel["passives"]
        assert script.startswith("-- SHADOW_RUN_RNG 2\n")
        assert script.count(hooks.MARKER) == 1
        assert f"local chosen={seed % 2}" in script
        assert f"local initial=(chosen+{int(opponent_first)})%2" in script
        assert "Duel.SelectOption(0,100,101)" in script
        assert "first==0 and 100 or 101,first==0 and 101 or 100" in script
        assert "local second=first==0 and encoded or 1-encoded" in script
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
        passives=fresh_duel()["passives"] + "local flag=0x74616731\n" + hooks.TEAMWORK_SEAT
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

        def view(self, seat):
            return {"phase": self.phase, "seat": seat, "run": {"untouched": True}}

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
            for seat in (0, 1):
                assert (hooks.VIEW_KEY in game.view(seat)["run"]) == expected
    finally:
        if previous is None:
            sys.modules.pop("tag_campaign", None)
        else:
            sys.modules["tag_campaign"] = previous


def test_views_and_unsupported_scripts():
    for first in (False, True):
        duel=fresh_duel(2,first)
        assert hooks.inject(duel)
        for seat in (0,1):
            view={"phase":"duel","seat":seat,"run":{"untouched":True}}
            original=copy.deepcopy(view)
            assert hooks.vote_view(view,duel)["run"][hooks.VIEW_KEY]=={"opponentFirst":first,"showHostVote":seat==1}
            assert view==original
        duel["responses"]=[{},{}]
        assert hooks.vote_view(view,duel)==view
    previous=fresh_duel(passives=fresh_duel()["passives"]+hooks.PREVIOUS_MARKER)
    view={"phase":"duel","seat":1,"run":{}}
    assert hooks.vote_view(view,previous)["run"][hooks.VIEW_KEY]=={"opponentFirst":False}
    for script in (
        "-- SHADOW_RUN_RNG 2\n",
        fresh_duel()["passives"] + hooks.OLD_MARKER,
        fresh_duel()["passives"] + hooks.PREVIOUS_MARKER,
        fresh_duel()["passives"].replace('"firstPlayer": 0','"firstPlayer": 1'),
        fresh_duel(2, True)["passives"].replace(hooks.SKIP,""),
    ):
        assert not hooks.inject(fresh_duel(passives=script))


def main():
    test_injection()
    test_exclusions()
    test_combined_strength()
    test_prepare_scope()
    test_views_and_unsupported_scripts()
    print("PASS: vote injection, tie seed, exclusions, compatibility, replay guard and room scope")


if __name__ == "__main__":
    main()
