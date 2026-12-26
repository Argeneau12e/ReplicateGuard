/* Actual local UI render function executed with a simple in-memory DOM stub. Not browser visual QA. */
const vm=require('node:vm'),fs=require('node:fs');
const path=process.argv[2], fixture=JSON.parse(fs.readFileSync(process.argv[3],'utf8').split('\n')[0]);
class Node{constructor(){this.children=[];this.dataset={};this.textContent='';} append(...a){this.children.push(...a)} replaceChildren(...a){this.children=a} addEventListener(){}}
const nodes=new Map();
const document={getElementById:id=>{if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id)},createElement:()=>new Node(),readyState:'loading',addEventListener(){}};
const ctx=vm.createContext({document,console});
vm.runInContext(fs.readFileSync(path,'utf8'),ctx);
function all(n){return [n.textContent,...n.children.flatMap(all)].filter(Boolean)}
function render(r){ctx.incoming=r;vm.runInContext("render('fixed',incoming)",ctx);const x=all(nodes.get("fixed-content"));return {visible:x.filter(v=>!v.startsWith('{')&&!v.startsWith('[')),raw_disclosure:x.some(v=>v.includes('"result"'))};}
const error={...fixture,summary:null,error:"RuntimeError: synthetic test",decision:"not_significant"};
const incomplete={...error,decision:"incomplete"};
const result={scope:"Actual static/app.js function; simple DOM stub; no visual testing or networking",normal:render(fixture),oldErrorDecision:render(error),candidateIncomplete:render(incomplete)};
console.log(JSON.stringify(result,null,2))
