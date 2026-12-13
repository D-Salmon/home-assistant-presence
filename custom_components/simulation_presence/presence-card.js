// Standalone Home Assistant card. Entity keys survive entity renaming.
const tag = "simulation-presence-card";
const pages = [
  ["Éclairage",
    ["Cuisine", ["sem_debut","Semaine · allumer à"], ["sem_fin","Semaine · éteindre à"],
      ["we_debut","Week-end · allumer à"], ["we_fin","Week-end · éteindre à"],
      ["repas","Soir · éclairage continu de"], ["apres","Soir · jusqu’à"]],
    ["Éclairage du soir", ["debut","Début au plus tôt"], ["avant_crepuscule","Autoriser avant le coucher du soleil"],
      ["fin","Extinction générale"], ["intervalle","Intervalle des changements"]],
    ["Chambres · 0 à 2 allumées", ["chambres_matin","Durée après ouverture"],
      ["chambres_soir","Minimum avant fermeture"], ["chambres_pas","Intervalle des changements"]]],
  ["Volets", ["Semaine", ["sem_volets","Ouverture au plus tôt"], ["fermeture","Fermeture au plus tôt"]],
    ["Week-end", ["we_volets","Ouverture au plus tôt"], ["we_fermeture","Fermeture au plus tôt"]]],
  ["Alarme", ["Alerte lumineuse", ["alerte","Clignoter en cas d’alarme"], ["duree_on","Durée allumée"],
    ["duree_off","Durée éteinte"], ["restaurer","Restaurer les lumières après l’alerte"]]]
];

class PresenceCard extends HTMLElement {
  static getStubConfig() { return {type: "custom:" + tag}; }
  static getConfigElement() {
    const editor = document.createElement("simulation-presence-editor");
    return editor;
  }
  getCardSize() { return this.page === 0 ? 17 : 9; }
  setConfig(config) { this.config = config; }
  constructor() {
    super();
    this.page = 0;
    this.ids = new Map();
    this.controls = new Map();
    this.attachShadow({mode:"open"});
    this.shadowRoot.innerHTML = `
      <style>
        ha-card{display:block;padding:18px;color:var(--primary-text-color)}
        h2{font:var(--ha-card-header-font-size,21px) var(--primary-font-family,sans-serif);margin:0 0 12px}
        h3{font-size:14px;font-weight:500;margin:14px 0 5px;color:var(--secondary-text-color)}
        nav{display:flex;margin-top:12px;border-bottom:1px solid var(--divider-color)}
        button,select,input{font:inherit;color:inherit;cursor:pointer}
        button{background:transparent;border:0;padding:12px 4px;flex:1}
        button[aria-pressed=true]{color:var(--primary-color);box-shadow:inset 0 -3px var(--primary-color)}
        label{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:44px}
        select,input{background:var(--secondary-background-color);border:0;border-radius:6px;padding:7px;max-width:48%}
        input[type=checkbox]{width:22px;height:22px;accent-color:var(--primary-color)}
        #test{background:var(--primary-color);color:var(--text-primary-color,white);border-radius:10px;width:100%;margin-top:12px}
        button:disabled{opacity:.55}
        p{font-size:14px;color:var(--secondary-text-color)}
        [role=alert]{color:var(--error-color)}
      </style>
      <ha-card><h2>Simulation de présence</h2><div id="general"></div>
      <div role="alert" id="warning"></div><nav></nav><div id="panel"></div>
      <div role="alert" id="error"></div></ha-card>`;
    this.el = id => this.shadowRoot.getElementById(id);
    this.tabs = pages.map(([title],i)=>{
      const button = document.createElement("button");
      button.textContent = title;
      button.onclick = ()=>{this.page=i;this.build();this.sync();};
      this.shadowRoot.querySelector("nav").append(button);
      return button;
    });
    this.build();
  }
  build(){
    this.controls.clear();
    this.el("general").replaceChildren();
    const panel=this.el("panel");
    panel.replaceChildren();
    this.el("error").textContent="";
    this.tabs.forEach((b,i)=>b.setAttribute("aria-pressed",String(i===this.page)));
    const row=(parent,key,label)=>{
      const l=document.createElement("label");
      const toggle=["simulation_presence","avant_crepuscule","alerte","restaurer"].includes(key);
      const choice=["marge","intervalle","chambres_matin","chambres_soir","chambres_pas","duree_on","duree_off"].includes(key);
      const ctrl=document.createElement(choice?"select":"input");
      if(!choice) ctrl.type=toggle?"checkbox":"time";
      ctrl.disabled=true;
      ctrl.onchange=()=>this.send(key,ctrl);
      l.append(label,ctrl);
      parent.append(l);
      this.controls.set(key,ctrl);
    };
    row(this.el("general"),"simulation_presence","Activer la simulation");
    row(this.el("general"),"marge","Marge aléatoire");
    for(const [title,...rows] of pages[this.page].slice(1)){
      const heading=document.createElement("h3");
      heading.textContent=title;
      panel.append(heading);
      for(const [key,label] of rows) row(panel,key,label);
    }
    if(this.page===2){
      const test=document.createElement("button");
      test.id="test";
      test.disabled=true;
      test.onclick=()=>this.send("test",test);
      const note=document.createElement("p");
      note.textContent="Le test fait clignoter les éclairages sélectionnés sans activer la sirène. Un second appui l’arrête.";
      panel.append(test,note);
    }
  }
  set hass(hass){
    this.ha=hass;
    if(!this.ids.size || [...this.ids].some(([k,id])=>hass.states[id]?.attributes.simulation_presence_key!==k)
       || this.ids.size<26){
      this.ids.clear();
      for(const state of Object.values(hass.states)){
        const key=state.attributes.simulation_presence_key;
        if(key) this.ids.set(key,state.entity_id);
      }
    }
    this.sync();
  }
  sync(){
    if(!this.ha) return;
    const get=k=>this.ha.states[this.ids.get(k)];
    this.el("warning").textContent=!get("simulation_presence")?"Configurez l’intégration Simulation de présence.":
      get("valid")?.state==="off"?"Horaires incompatibles · simulation suspendue":"";
    for(const [k,ctrl] of this.controls){
      const s=get(k);
      ctrl.disabled=!s || ["unavailable","unknown"].includes(s.state);
      if(ctrl.disabled) continue;
      if(ctrl.type==="checkbox") ctrl.checked=s.state==="on";
      else if(ctrl.tagName==="SELECT"){
        const opts=s.attributes.options||[];
        if(ctrl.dataset.list!==opts.join(",")){
          ctrl.dataset.list=opts.join(",");
          ctrl.replaceChildren(...opts.map(v=>new Option(v+(k.startsWith("duree_")?" s":" min"),v)));
        }
        ctrl.value=s.state;
      }else if(this.shadowRoot.activeElement!==ctrl) ctrl.value=s.state.slice(0,5);
    }
    const test=this.el("test");
    if(test){
      const s=get("test");
      test.disabled=!s || s.state==="unavailable";
      test.textContent=s?.attributes.test_active?"Arrêter le test":"Tester les lumières · 6 s";
    }
  }
  async send(key,ctrl){
    const id=this.ids.get(key);
    if(!id) return;
    const domain=id.split(".")[0];
    const data={entity_id:id};
    let action="press";
    if(domain==="select"){action="select_option";data.option=ctrl.value;}
    if(domain==="switch") action=ctrl.checked?"turn_on":"turn_off";
    if(domain==="time"){
      if(!ctrl.value){ctrl.blur();this.sync();return;}
      action="set_value";data.time=ctrl.value.slice(0,5)+":00";
    }
    this.el("error").textContent="";
    try {await this.ha.callService(domain,action,data);}
    catch(err){ctrl.blur();this.sync();this.el("error").textContent=err.message||"Commande impossible";}
  }
}
class PresenceEditor extends HTMLElement {
  setConfig(){this.textContent="Les réglages sont accessibles directement sur la carte après enregistrement.";}
}
if(!customElements.get(tag)){
  customElements.define("simulation-presence-editor",PresenceEditor);
  customElements.define(tag,PresenceCard);
}
window.customCards=window.customCards||[];
if(!window.customCards.some(card=>card.type===tag)){
  window.customCards.push({type:tag,name:"Simulation de présence",preview:true,
    description:"Éclairage, volets et test lumineux de l’alarme."});
}
