// Lightweight unit smoke test using a DOM/canvas stub; not a layout/browser test.
// Run: node tests/test_frontend.js
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const root=path.resolve(__dirname,'..');
class El {
 constructor(tag='div'){this.tagName=tag;this.children=[];this._text='';this.style={};this.dataset={};this.value='';this.events={};this.className='';this.hidden=false;this.classList={toggle(){},remove(){}};}
 appendChild(el){this.children.push(el);return el}
 replaceChildren(){this.children=[];this._text=''}
 set textContent(t){this._text=String(t);this.children=[]}
 get textContent(){return this._text+this.children.map(c=>c.textContent).join('')}
 addEventListener(t,fn){this.events[t]=fn}
 click(){this.events.click?.({target:this})}
 getBoundingClientRect(){return {width:620,height:280,left:0,top:0}}
 getContext(){return new Proxy({createLinearGradient:()=>({addColorStop(){}})},{get:(o,k)=>o[k]||(()=>{})})}
}
const ids=[...fs.readFileSync(path.join(root,'index.html'),'utf8').matchAll(/id="([^"]+)"/g)].map(m=>m[1]);
const el=Object.fromEntries(ids.map(id=>[id,new El()]));
const prompts=[new El('button')];prompts[0].dataset.prompt='Which model performed best?';
const ctx={console,window:{devicePixelRatio:1},document:{getElementById:id=>el[id],createElement:t=>new El(t),querySelectorAll:q=>q==='[data-prompt]'?prompts:[]},location:{hostname:''},ResizeObserver:class{observe(){}},Intl,Date,Map,Set,Blob,URL,AbortSignal,setTimeout};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(root,'assets/results.js'),'utf8'),ctx);
vm.runInContext(fs.readFileSync(path.join(root,'assets/app.js'),'utf8'),ctx);
assert.equal(el.r2.textContent,'0.944');
assert.equal(el.modelRows.children.length,3);
el.ticker.events.change({target:{value:'MSFT'}});
assert.equal(el.r2.textContent,'0.975');
el.model.events.change({target:{value:'linear'}});
assert.equal(el.r2.textContent,'0.963');
prompts[0].click();
assert.match(el.chat.textContent,/MSFT/);
assert.match(el.chat.textContent,/Highest price-level R²/);
assert.equal(el.llmToggle.disabled,true);
console.log('Frontend logic smoke test passed.');
