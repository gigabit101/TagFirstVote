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
    const normal = label(buttons[0]).includes("Go first") && label(buttons[1]).includes("Go second");
    const reversed = label(buttons[0]).includes("Go second") && label(buttons[1]).includes("Go first");
    if (!normal && !(info.showHostVote === true && reversed)) continue;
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
    if (info.showHostVote === true) {
      const host = doc.createElement("p");
      host.setAttribute("data-tag-first-vote-host", "true");
      host.style.cssText = "margin:8px 0 0;padding-top:8px;border-top:1px solid #5da3cf;color:#ffe4a6;font-weight:600";
      host.textContent = normal
        ? "Host chose Go first. Choose Go second to agree."
        : "Host chose Go second. Choose Go first to agree.";
      note.append(host);
    }
    choices.insertAdjacentElement("beforebegin", note);
  }
}

export default function install(api) {
  installGithubReleaseLink(globalThis.document);
  const apply = () => decorateVote(api);
  const observer = new MutationObserver(apply);
  observer.observe(document.body, {childList:true,subtree:true});
  addEventListener("pagehide", () => observer.disconnect(), {once:true});
  apply();
}
/* Mod-menu share link (UI only; no automatic clipboard or network access). */
export function installGithubReleaseLink(doc=globalThis.document) {
  const id="tag-first-vote", repository="https://github.com/gigabit101/TagFirstVote";
  const link=repository.replace(/\/+$/,"")+"/releases/latest";
  const noop=()=>{};
  if(!doc?.body||!doc.querySelectorAll||!doc.createElement)return noop;
  const view=doc.defaultView||globalThis;
  const Observer=view.MutationObserver;
  if(typeof Observer!=="function")return noop;
  const toggleSelector='.mod-manager [data-mod-do="auto-update"][data-mod="'+id+'"]';
  const controlSelector='[data-gigabit-copy-release="'+id+'"]';
  let stopped=false;
  function add(toggle){
    const row=toggle.closest(".mod-update");
    if(!row||row.querySelector(controlSelector))return;
    const group=doc.createElement("span");
    group.setAttribute("data-gigabit-copy-release",id);
    group.setAttribute("data-no-i18n","");
    group.style.cssText="display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px;max-width:100%;margin-inline-start:6px;vertical-align:middle";
    const button=doc.createElement("button");
    button.type="button";
    button.textContent="Copy GitHub link";
    button.title=link;
    button.setAttribute("aria-label","Copy GitHub link for "+"Tag First Vote");
    button.style.cssText="max-width:100%;white-space:normal;overflow-wrap:anywhere";
    const status=doc.createElement("span");
    status.className="mod-update-note";
    status.setAttribute("role","status");
    status.hidden=true;
    const manual=doc.createElement("input");
    manual.type="text";
    manual.readOnly=true;
    manual.value=link;
    manual.hidden=true;
    manual.setAttribute("aria-label","GitHub release link");
    manual.style.cssText="flex:1 0 100%;max-width:100%;min-width:0;box-sizing:border-box";
    manual.addEventListener("click",()=>manual.select());
    button.addEventListener("click",async event=>{
      event.preventDefault();
      event.stopPropagation();
      manual.hidden=true;
      status.hidden=true;
      try {
        await view.navigator.clipboard.writeText(link);
        if(stopped||!group.isConnected)return;
        status.textContent="Copied!";
      } catch {
        if(stopped||!group.isConnected)return;
        status.textContent="Copy this link:";
        manual.hidden=false;
        manual.focus();
        manual.select();
      }
      status.hidden=false;
    });
    group.append(button,status,manual);
    toggle.after(group);
  }
  function inspect(node){
    if(stopped||!node||!node.querySelectorAll)return;
    if(node.matches?.(toggleSelector))add(node);
    for(const toggle of node.querySelectorAll(toggleSelector))add(toggle);
  }
  const observer=new Observer(records=>{
    for(const record of records){
      // Native menu rerenders replace the row or button. Ignore unrelated
      // game mutations and never scan the full duel/shop on each update.
      if(record.target.nodeType===1&&record.target.closest?.(".mod-update")){
        inspect(record.target.closest(".mod-update"));
      }
      for(const node of record.addedNodes)if(node.nodeType===1)inspect(node);
    }
  });
  const host=doc.getElementById?.("modal")||doc.body;
  observer.observe(host,{childList:true,subtree:true});
  inspect(host);
  function cleanup(){
    if(stopped)return;
    stopped=true;
    observer.disconnect();
    view.removeEventListener?.("pagehide",cleanup);
    for(const node of doc.querySelectorAll(controlSelector))node.remove();
  }
  view.addEventListener?.("pagehide",cleanup,{once:true});
  return cleanup;
}
