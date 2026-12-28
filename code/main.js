// Presentation only: no changes to engine responses or native button order.
export function decorateVote(api, doc = document) {
  if (api.screen() !== "duel") return;
  const info = api.state()?.run?.tagFirstVote;
  if (typeof info?.opponentFirst !== "boolean") return;
  for (const choices of doc.querySelectorAll(".prompt .option-choices")) {
    const buttons = [...choices.querySelectorAll("button[data-response]")];
    if (buttons.length !== 2 || buttons[0].dataset.response !== "0" || buttons[1].dataset.response !== "1") continue;
    // Only the exact native opening-vote labels. Never modify other card prompts.
    const label = b => [...b.querySelectorAll("b,span")].map(x => x.textContent.trim()).concat(b.textContent.trim());
    if (!label(buttons[0]).includes("Go first") || !label(buttons[1]).includes("Go second")) continue;
    const prompt = choices.closest(".prompt");
    if (!prompt || prompt.querySelector("[data-tag-first-vote]")) continue;
    const note = doc.createElement("div");
    note.dataset.tagFirstVote = "true";
    note.setAttribute("role", "status");
    note.style.cssText = "padding:10px 12px;margin:8px 0;border:1px solid #5da3cf;border-radius:7px;background:#102735;color:#def3ff;line-height:1.4;text-align:center";
    const title = doc.createElement("strong");
    title.textContent = info.opponentFirst ? "Opponents go first" : "Your team goes first";
    const detail = doc.createElement("p");
    detail.style.cssText = "margin:4px 0 0;font-size:0.9em";
    detail.textContent = info.opponentFirst
      ? "Vote who takes your team's first playable turn, after the opponents. Go first = you; Go second = your partner."
      : "Vote who takes turn one. Go first = you; Go second = your partner.";
    note.append(title, detail);
    choices.insertAdjacentElement("beforebegin", note);
  }
}

export default function install(api) {
  const apply = () => decorateVote(api);
  const observer = new MutationObserver(apply);
  observer.observe(document.body, {childList:true,subtree:true});
  addEventListener("pagehide", () => observer.disconnect(), {once:true});
  apply();
}
