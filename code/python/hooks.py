"""Add a native, replayable opening-seat vote to new online Tag duels."""
from functools import wraps
from inspect import signature
import re
import json

MARKER = "-- TAG_FIRST_VOTE_V3"
PREVIOUS_MARKER = "-- TAG_FIRST_VOTE_V2"
OLD_MARKER = "-- TAG_FIRST_VOTE_V1"
VIEW_KEY = "tagFirstVote"
SKIP = """-- Coin toss: opponent starts
Duel.SkipPhase(0,PHASE_DRAW,RESET_PHASE+PHASE_END,1)
Duel.SkipPhase(0,PHASE_STANDBY,RESET_PHASE+PHASE_END,1)
Duel.SkipPhase(0,PHASE_END,RESET_PHASE+PHASE_END,1)
Duel.SkipPhase(0,PHASE_MAIN1,RESET_PHASE+PHASE_END,1)
Duel.SkipPhase(1,PHASE_BATTLE,RESET_PHASE+PHASE_END,1)"""
# OCGCore system text 100/101: Go first / Go second (relative to the voter).
# EVENT_STARTUP occurs before the opening hands/first turn are dealt.
# TagSwap emits the normal core message, so the game's existing active seat,
# response routing, journal and deck ownership all keep working.
VOTE = r"""
-- TAG_FIRST_VOTE_V3
do
 if Duel.TagSwap and Duel.GetPlayersCount and Duel.GetPlayersCount(0)==2 and Duel.GetPlayersCount(1)==2 then
  local vote=Effect.GlobalEffect()
  vote:SetType(EFFECT_TYPE_FIELD|EFFECT_TYPE_CONTINUOUS)
  vote:SetCode(EVENT_STARTUP)
  vote:SetOperation(function(e,tp)
   e:Reset()
   local first=Duel.SelectOption(0,100,101)
   Duel.TagSwap(0)
   -- The peer receives the same native options after replaying the host response.
   -- Order encodes the host vote; translate the guest's index back to its semantic choice.
   local encoded=Duel.SelectOption(0,first==0 and 100 or 101,first==0 and 101 or 100)
   local second=first==0 and encoded or 1-encoded
   local chosen=__TIE_SEAT__
   if first==0 and second==1 then chosen=0
   elseif first==1 and second==0 then chosen=1 end
   -- When opponents start, backend turn 1 is skipped and our next turn rotates.
   local initial=(chosen+__OPPONENT_FIRST__)%2
   __tag_first_vote_starter_v1=initial
   if initial==0 then Duel.TagSwap(0) end
  end)
  Duel.RegisterEffect(vote,0)
 end
end
"""

# Compatibility with the original Tag Teamwork 1.1.0 Combined Strength relic.
# Its stable card-ID ownership map remains correct, but the expected active
# seat parity needs an offset when the guest opens. Change only the exact
# known expression in the generated script, not the installed relic file.
TEAMWORK_SEAT = """local function seat_of(p)
  -- The core starts team 0 in seat 0 and swaps the active duelist at the start
  -- of every subsequent turn, including team 1's first turn.
  local turns=Duel.GetTurnCount(p)
  if turns==0 then return 0 end
  return (turns - (p==0 and 1 or 0)) % 2
 end"""
TEAMWORK_FIXED = """local function seat_of(p)
  local offset = p==0 and (__tag_first_vote_starter_v1 or 0) or 0
  local turns=Duel.GetTurnCount(p)
  if turns==0 then return offset end
  return (turns - (p==0 and 1 or 0) + offset) % 2
 end"""

def opening_team(script):
    """Read the native duel metadata and cross-check the known skipped-turn implementation."""
    if not isinstance(script, str):
        return None
    matches = re.findall(r"^-- SHADOW_RUN_AI (.+)$", script, re.M)
    if len(matches) != 1:
        return None
    try:
        first = json.loads(matches[0]).get("firstPlayer")
    except (TypeError, ValueError, AttributeError):
        return None
    if type(first) is not int or first not in (0, 1):
        return None
    if first == 1 and script.count(SKIP) != 1:
        return None
    if first == 0 and "-- Coin toss: opponent starts" in script:
        return None
    return first


def vote_view(view, duel):
    """Decorate only detached host/guest run views during the two native votes."""
    if not isinstance(view, dict) or view.get("phase") != "duel" or not isinstance(duel, dict):
        return view
    script = duel.get("passives")
    responses = duel.get("responses")
    run = view.get("run")
    if not isinstance(script, str) or (MARKER not in script and PREVIOUS_MARKER not in script) or not isinstance(responses, list) or len(responses) >= 2 or not isinstance(run, dict):
        return view
    first = opening_team(script)
    if first is None:
        return view
    info = {"opponentFirst": bool(first)}
    if MARKER in script:
        # The guest decodes the current native option order. We never rely on a
        # mid-duel view refresh (the normal peer step journal supplies the vote).
        info["showHostVote"] = type(view.get("seat")) is int and view["seat"] == 1
    return dict(view, run=dict(run, **{VIEW_KEY: info}))


def inject(duel):
    if not isinstance(duel, dict) or duel.get("mode", "tag") != "tag":
        return False
    teams = duel.get("teams")
    if (not isinstance(teams,list) or len(teams)!=2 or
        any(not isinstance(team,list) or len(team)!=2 for team in teams)):
        return False
    script = duel.get("passives")
    seed = duel.get("seed")
    if (not isinstance(script,str) or not script.startswith("-- SHADOW_RUN_RNG 2\n")
        or MARKER in script or PREVIOUS_MARKER in script or OLD_MARKER in script or type(seed) is not int or duel.get("responses") != []):
        return False
    first = opening_team(script)
    if first is None:
        return False
    # If a future Combined Strength version changes its seat detection,
    # do not silently break that effect by guessing how to adapt it.
    if "0x74616731" in script:
        if TEAMWORK_SEAT not in script and TEAMWORK_FIXED not in script:
            return False
        script=script.replace(TEAMWORK_SEAT,TEAMWORK_FIXED)
    # Seed-derived tie break is deterministic across host, guest and replay;
    # does not consume the duel RNG or cause a coin-toss relic to trigger.
    vote=VOTE.replace("__TIE_SEAT__",str(seed%2)).replace("__OPPONENT_FIRST__",str(first))
    pos=script.index("\n")+1
    duel["passives"]=script[:pos]+vote+"\n"+script[pos:]
    return True

def _install():
    from tag_campaign import TagCampaign
    base=TagCampaign.prepare
    if getattr(base,"_tag_first_vote",False):
        return
    base_view=TagCampaign.view
    if tuple(signature(base).parameters)!=("self",) or tuple(signature(base_view).parameters)!=("self","seat"):
        return
    @wraps(base)
    def prepare(self):
        result=base(self)
        room=getattr(self,"room_code",None)
        if (isinstance(room,str) and re.fullmatch(r"[A-Z2-9]{5}",room)
            and getattr(self,"phase",None)=="duel"):
            inject(getattr(self,"duel",None))
        return result
    prepare._tag_first_vote=True
    TagCampaign.prepare=prepare
    @wraps(base_view)
    def view(self, seat):
        return vote_view(base_view(self, seat), getattr(self, "duel", None))
    view._tag_first_vote=True
    TagCampaign.view=view

def on_cards_installed(game):
    _install()
