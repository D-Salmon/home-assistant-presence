const fs=require('fs'),assert=require('assert/strict')
class Element {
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
let info;card.dispatchEvent=e=>info=e;
await card.el('off').onclick();assert.equal(info.detail.entityId,id);assert.equal(calls.length,0);
p.attributes.code_format=null;await card.el('off').onclick();assert.equal(calls.pop()[1],'alarm_disarm');
p.state='triggered';card.sync();assert(card.el('night').disabled);assert(!card.el('off').disabled);
p.state='unavailable';card.sync();assert(card.modes.every(([key])=>card.el(key).disabled));
const localId='alarm_control_panel.local';
states['select.fake'].attributes.local_panel=localId;
states['select.fake'].state='Somfy + locale';
states[localId]={state:'armed_night',attributes:{code_format:'number',supported_features:14}};
card.sync();assert.equal(card.el('localArea').hidden,false);assert.equal(card.el('localState').textContent,'Mode nuit');
card.el('localControl').onclick();assert.equal(info.detail.entityId,localId);assert.equal(calls.length,0);
p.state='armed_away';card.sync();assert(card.el('localNote').textContent.includes('différents'));
const dlg=card.el('joint');
dlg.showModal=()=>dlg.open=true;dlg.close=()=>dlg.open=false;
const submit=()=>card.el('jointForm').onsubmit({preventDefault(){}});
p.attributes.code_format='number';
await card.el('off').onclick();
assert.equal(calls.length,0);
const inputs=card.el('jointFields').children.map(l=>l.children[1]);
assert.equal(inputs.length,2);
inputs[0].value='0012';inputs[1].value='9876';await submit();
assert.deepEqual(calls.splice(0),[['alarm_control_panel','alarm_disarm',{entity_id:id,code:'0012'}],['alarm_control_panel','alarm_disarm',{entity_id:localId,code:'9876'}]]);
assert(inputs.every(i=>!i.value));
p.state='disarmed';states[localId].state='disarmed';card.sync();
await card.el('away').onclick();card.el('jointFields').children[0].children[1].value='2222';await submit();
assert.equal(calls.length,2);assert.equal(calls[0][2].code,undefined);assert.equal(calls[1][2].code,'2222');calls.length=0;
await card.el('night').onclick();p.state='unavailable';await submit();assert.equal(calls.length,0);
await card.el('night').onclick();card.el('jointFields').children[0].children[1].value='2222';await submit();
assert.equal(calls.length,1);assert.equal(calls.pop()[2].entity_id,localId);
p.state='armed_night';states[localId].state='armed_night';card.sync();assert(card.el('night').disabled);
await card.el('off').onclick();card.el('jointCancel').onclick();assert(!dlg.open);assert.equal(calls.length,0);
hass.callService=async(domain,svc,data)=>{if(data.entity_id===id)throw Error('refus');states[localId].state='disarmed';};
await card.el('off').onclick();await submit();
assert(card.el('alarmError').textContent.includes('Somfy'));
assert(card.el('jointResult').textContent.includes('Somfy'));
assert.equal(card.el('off').disabled,false);
p.state='disarmed';card.sync();assert.equal(card.el('jointResult').textContent,'');
states['select.fake'].attributes.master_enabled=true;
states['select.fake'].attributes.master_configured=true;
hass.callService=async(...args)=>calls.push(args);
card.sync();
assert(card.el('localNote').textContent.includes('Somfy maître'));
await card.el('away').onclick();
assert.equal(calls.length,1);
assert.equal(calls.pop()[2].entity_id,id);
assert.equal(dlg.open,false);
console.log('OK commandes groupées et Somfy maître');
})().catch(e=>{console.error(e);process.exitCode=1})
