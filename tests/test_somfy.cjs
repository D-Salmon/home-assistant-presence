const fs=require('fs'),assert=require('assert/strict')
class Element {
 showModal(){this.open=true}
 close(){this.open=false}
 constructor(tag=''){this.tagName=tag.toUpperCase();this.dataset={};this.children=[]}
 attachShadow(){this.shadowRoot=new Element()}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this[k]=v}
 set innerHTML(html){this.append(...[...html.matchAll(/id="(.*?)"/g)].map(m=>Object.assign(new Element(),{id:m[1]})),new Element('nav'))}
 getElementById(id){if(this.id===id)return this;for(const child of this.children){const found=child.getElementById?.(id);if(found)return found}return null}
 querySelector(tag){return this.children.find(x=>x.tagName===tag.toUpperCase())}
}
global.HTMLElement=Element;global.document={createElement:t=>new Element(t)};global.window={};global.Option=class {constructor(text){this.text=text}};
global.customElements=new Map();customElements.define=customElements.set;
require('../custom_components/simulation_presence/presence-card.js')
const tag=window.customCards[0].type;
const Card=customElements.get(tag);const card=new Card();card.setConfig(Card.getStubConfig());
const states={};
const calls=[];const hass={states,callService:async(...a)=>calls.push(a)};
card.hass=hass;

;(async()=>{
let id='alarm_control_panel.somfy_mock';
states['select.fake']={entity_id:'select.fake',state:'off',attributes:{simulation_presence_key:'detectors',panel:id}};
card.ids.set('detectors','select.fake');
const Mini=customElements.get(window.customCards.find(c=>c.name==='Alarme Somfy').type);
const mini=new Mini();mini.setConfig(Mini.getStubConfig());
mini.hass=hass;assert(mini.el('away').disabled);
assert.equal(mini.el('simulation'),null);
assert.equal(mini.el('settings'),null);
const p=states[id]={entity_id:id,state:'disarmed',attributes:{supported_features:14,code_arm_required:false,code_format:'number'}};
card.sync();
assert.equal(card.el('off').disabled,true);
assert.equal(card.el('panelName').textContent,'Somfy Home Alarm');
for(const [btn,action] of [['night','alarm_arm_night'],['away','alarm_arm_away']]){
 await card.el(btn).onclick();
 assert.deepEqual(calls.pop(),['alarm_control_panel',action,{entity_id:id}]);
 assert.equal(card.el('central').textContent,'Désactivée');
}
p.state='armed_away';card.sync();
mini.hass=hass;assert(mini.el('away').disabled);assert(!mini.el('night').disabled);
await mini.el('off').onclick();assert(mini.el('pin').open);
mini.disconnectedCallback();assert.equal(calls.length,0);
await mini.el('night').onclick();
assert.deepEqual(calls.pop(),['alarm_control_panel','alarm_arm_night',{entity_id:id}]);
let info;card.dispatchEvent=e=>info=e;
const press=id=>card.el(id).onclick();
await press('off');assert(card.el('pin').open);
press('digit0');press('digit1');press('erasePin');press('digit2');
assert.equal(card.el('mask').textContent,'••');assert.equal(calls.length,0);
await press('disarm');assert.deepEqual(calls.pop(),['alarm_control_panel','alarm_disarm',{entity_id:id,code:'02'}]);
assert.equal(card.el('mask').textContent,'');
for(const cancel of [()=>press('pinClose'),()=>card.disconnectedCallback(),()=>{p.state='armed_night';card.sync()}]){
 await press('off');press('digit3');cancel();await press('disarm');
 assert(!card.el('pin').open);assert.equal(calls.length,0);
}
p.attributes.code_format='text';
await card.el('off').onclick();assert.equal(info.detail.entityId,id);assert.equal(calls.length,0);
p.attributes.code_format=null;await card.el('off').onclick();assert.equal(calls.pop()[1],'alarm_disarm');
p.state='triggered';card.sync();assert(card.el('night').disabled);assert(!card.el('off').disabled);
p.state='unavailable';card.sync();assert(card.modes.every(([key])=>card.el(key).disabled));
assert.equal(card.el('localControl'),null);
const sw=states['switch.manual']={state:'off',attributes:{simulation_active:true}};
card.ids.set('simulation_presence','switch.manual');
card.sync();
assert.equal(card.controls.get('simulation_presence').checked,false);
assert.equal(card.el('status').textContent,'Active · Auto');
sw.attributes.simulation_active=false;card.sync();
assert.equal(card.el('status').textContent,'Inactive');
sw.state='on';sw.attributes.simulation_active=true;card.sync();
assert.equal(card.el('status').textContent,'Active');
assert.equal(card.controls.get('simulation_presence').checked,true);
console.log("OK Somfy, simulation automatique et interrupteur manuel");
})().catch(e=>{console.error(e);process.exitCode=1})
