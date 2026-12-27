"""Add a native, replayable opening-seat vote to new online Tag duels."""
from functools import wraps
from inspect import signature
import re

MARKER = "-- TAG_FIRST_VOTE_V1"
# OCGCore system text 100/101: Go first / Go second (relative to the voter).
# EVENT_STARTUP occurs before the opening hands/first turn are dealt.
# TagSwap emits the normal core message, so the game's existing active seat,
# response routing, journal and deck ownership all keep working.
VOTE = r"""
-- TAG_FIRST_VOTE_V1
do
 if Duel.TagSwap and Duel.GetPlayersCount and Duel.GetPlayersCount(0)==2 and Duel.GetPlayersCount(1)==2 then
  local vote=Effect.GlobalEffect()
  vote:SetType(EFFECT_TYPE_FIELD|EFFECT_TYPE_CONTINUOUS)
  vote:SetCode(EVENT_STARTUP)
  vote:SetOperation(function(e,tp)
   e:Reset()
   local first=Duel.SelectOption(0,100,101)
   Duel.TagSwap(0)
   local second=Duel.SelectOption(0,100,101)
   local chosen=__TIE_SEAT__
   if first==0 and second==1 then chosen=0
   elseif first==1 and second==0 then chosen=1 end
   __tag_first_vote_starter_v1=chosen
   if chosen==0 then Duel.TagSwap(0) end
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
        or MARKER in script or type(seed) is not int or duel.get("responses") != []):
        return False
    # If a future Combined Strength version changes its seat detection,
    # do not silently break that effect by guessing how to adapt it.
    if "0x74616731" in script:
        if TEAMWORK_SEAT not in script and TEAMWORK_FIXED not in script:
            return False
        script=script.replace(TEAMWORK_SEAT,TEAMWORK_FIXED)
    # Seed-derived tie break is deterministic across host, guest and replay;
    # does not consume the duel RNG or cause a coin-toss relic to trigger.
    vote=VOTE.replace("__TIE_SEAT__",str(seed%2))
    pos=script.index("\n")+1
    duel["passives"]=script[:pos]+vote+"\n"+script[pos:]
    return True

def _install():
    from tag_campaign import TagCampaign
    base=TagCampaign.prepare
    if getattr(base,"_tag_first_vote",False):
        return
    if tuple(signature(base).parameters)!=("self",):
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

def on_cards_installed(game):
    _install()
