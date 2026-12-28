import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../code/main.js',import.meta.url),'utf8');
const {decorateVote}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
function fixture(labels=['Go first','Go second'], info={opponentFirst:false}, screen='duel'){
 const note=[];
 const prompt={querySelector:()=>note[0]||null};
 const buttons=labels.map((text,i)=>({dataset:{response:String(i)},textContent:text,querySelectorAll:()=>[{textContent:text}]}));
 const choices={querySelectorAll:()=>buttons,closest:()=>prompt,insertAdjacentElement:(_,n)=>note.push(n)};
 const doc={querySelectorAll:()=>[choices],createElement:()=>({dataset:{},style:{},setAttribute(){},append(...children){this.children=[...(this.children||[]),...children]}})};
 const api={screen:()=>screen,state:()=>({run:{tagFirstVote:info}})};
 return {note,doc,api};
}
for(const opponentFirst of [false,true]){
 const f=fixture(undefined,{opponentFirst});decorateVote(f.api,f.doc);decorateVote(f.api,f.doc);
 assert.equal(f.note.length,1);
 assert.equal(f.note[0].children[0].textContent,opponentFirst?'Opponents go first':'Your team goes first');
 assert.match(f.note[0].children[1].textContent,/Go first = you; Go second = your partner/);
}
for(const f of [fixture(['Effect A','Effect B']),fixture(undefined,{}),fixture(undefined,{opponentFirst:true},'shop'),fixture(['Go first']),fixture(['Go second','Go first'])]){
 decorateVote(f.api,f.doc);assert.equal(f.note.length,0);
}
for (const opponentFirst of [false,true]) {
  for (const hostFirst of [false,true]) {
    const f=fixture(hostFirst?['Go first','Go second']:['Go second','Go first'],{opponentFirst,showHostVote:true});
    decorateVote(f.api,f.doc);decorateVote(f.api,f.doc);
    assert.equal(f.note.length,1);
    assert.equal(f.note[0].children[2].textContent, hostFirst ? 'Host chose Go first. Choose Go second to agree.' : 'Host chose Go second. Choose Go first to agree.');
  }
}
const host=fixture(undefined,{opponentFirst:true,showHostVote:false});decorateVote(host.api,host.doc);assert.equal(host.note[0].children.length,2);
console.log('PASS: both opening-team banners, host preference signal, isolation and idempotence');
