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
        :host{display:block;container-type:inline-size}
        *{box-sizing:border-box}
        ha-card{
          --ink:#142e45;--line:#dce5ed;--surface:#fff;--field:#f1f6fa;--edge:#98aec1;
          --amber:#804600;--gold:#fff1cf;--teal:#005d59;--mint:#d7f5ef;
          --blue:#284e98;--sky:#e5efff;--violet:#54349b;--lilac:#f0eaff;
          --red:#9a233b;--rose:#ffe7eb;
          display:block;overflow:hidden;background:var(--surface);color:var(--ink);
          font-size:15px;line-height:1.35;container-type:inline-size;
        }
        ha-card[data-dark=true]{
          color-scheme:dark;--ink:#f1f6ff;--line:#36495a;--surface:#182431;--field:#233649;--edge:#72879d;
          --amber:#ffdb87;--gold:#46341b;--teal:#8befd9;--mint:#153e41;
          --blue:#b9d5ff;--sky:#213b60;--violet:#decaff;--lilac:#382b55;
          --red:#ffbdc7;--rose:#522935
        }
        header,nav,h2,h3,label,button{display:flex;align-items:center}
        header{background:linear-gradient(110deg,#102e4c,#14506a);color:white;gap:12px;padding:17px 18px;justify-content:space-between}
        h2{margin:0;gap:10px;font-size:20px;line-height:1.25;font-weight:600}
        ha-icon{--mdc-icon-size:20px;flex:none}
        h2 ha-icon{color:#ffcf60;--mdc-icon-size:29px}
        #status{font-size:13px;font-weight:600;border-radius:20px;padding:5px 10px;background:#dce8f4;color:#183852;white-space:nowrap}
        #status[data-active=true]{background:#99f2d5;color:#064c40}
        #general,#panel{padding:6px 16px}
        #panel{padding-bottom:14px}
        nav{gap:6px;padding:4px 16px 6px}
        button,select,input{font:inherit;color:inherit;cursor:pointer;margin:0}
        button{justify-content:center;gap:6px;min-height:44px;font-weight:600;border-radius:10px;border:1px solid transparent;flex:1;padding:8px 3px}
        nav button:first-child{--accent:#925000;color:var(--amber);background:var(--gold)}
        nav button:nth-child(2){--accent:#25529e;color:var(--blue);background:var(--sky)}
        nav button:last-child{--accent:#aa2943;color:var(--red);background:var(--rose)}
        nav button[aria-pressed=true]{color:white;background:var(--accent);box-shadow:0 2px 4px #07182e20}
        h3{gap:9px;font-size:15px;font-weight:650;margin:10px 0 2px;padding:9px 11px;border-radius:8px;color:var(--blue);background:var(--sky)}
        h3[data-tone=kitchen]{color:var(--amber);background:var(--gold)}
        h3[data-tone=evening]{color:var(--teal);background:var(--mint)}
        h3[data-tone=room]{color:var(--violet);background:var(--lilac)}
        h3[data-tone=alarm]{color:var(--ink);background:none;padding:0 0 5px;font-weight:500}
        h3[data-tone=alarm] ha-icon{display:none}
        #panel[data-page="2"] input[type=checkbox]{appearance:auto;width:22px;height:22px;accent-color:var(--primary-color,#008db9);border-radius:0}
        #panel[data-page="2"] input[type=checkbox]::before{display:none}
        #panel[data-page="2"] select{width:auto;border:none;font-weight:400}
        #panel[data-page="2"] label{border:0}
        label{min-height:46px;justify-content:space-between;gap:10px;padding:5px 3px;cursor:pointer}
        label+label{border-top:1px solid var(--line)}
        select,input[type=time]{flex:none;width:110px;max-width:45%;height:35px;padding:3px 8px;border-radius:8px;
          color:var(--ink);background:var(--field);border:1px solid var(--edge);font-weight:600;font-variant-numeric:tabular-nums}
        input[type=checkbox]{appearance:none;flex:none;width:44px;height:25px;border:0;border-radius:24px;padding:3px;background:#687b90}
        input[type=checkbox]::before{display:block;content:"";height:19px;width:19px;background:white;border-radius:50%;box-shadow:0 1px 3px #0004}
        input:checked{background:#007965}
        input:checked::before{transform:translateX(19px)}
        :focus-visible{outline:3px solid #2288dc;outline-offset:2px}
        #test{background:var(--primary-color,#007ea5);color:var(--text-primary-color,white);width:100%;margin-top:12px}
        :disabled{opacity:.55;cursor:default}
        p{font-size:14px;margin:12px 0 0}
        [role=alert]:not(:empty){background:var(--rose);color:var(--red);padding:10px;margin:8px 16px;border-radius:8px}
        @container(max-width:390px){
          nav button{flex-direction:column;gap:3px;font-size:13px}
          header{flex-wrap:wrap;padding:12px;gap:6px}
          h2{font-size:17px} #general,#panel,nav{padding-inline:10px}
          label{font-size:14px} select,input[type=time]{width:100px;padding-inline:4px}
        }
      </style>
      <ha-card id="surface"><header><h2><ha-icon icon="mdi:home-clock" aria-hidden="true"></ha-icon>Simulation de présence</h2>
      <span id="status" aria-live="polite"></span></header><div id="general"></div>
      <div role="alert" id="warning"></div><nav></nav><div id="panel"></div>
      <div role="alert" id="error"></div></ha-card>`;
    this.el = id => this.shadowRoot.getElementById(id);
    this.tabs = pages.map(([title],i)=>{
      const button = document.createElement("button");
      const icon=document.createElement("ha-icon");
      icon.setAttribute("icon",["mdi:lightbulb-group","mdi:window-shutter","mdi:alarm-light"][i]);
      icon.setAttribute("aria-hidden","true");
      button.append(icon,title);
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
    panel.dataset.page=String(this.page);
    panel.dataset.page=String(this.page);
    panel.replaceChildren();
    this.el("error").textContent="";
    this.tabs.forEach((b,i)=>b.setAttribute("aria-pressed",String(i===this.page)));
    const row=(parent,key,label)=>{
      const l=document.createElement("label");
      const toggle=["simulation_presence","avant_crepuscule","alerte","restaurer"].includes(key);
      const choice=["marge","intervalle","chambres_matin","chambres_soir","chambres_pas","duree_on","duree_off"].includes(key);
      const ctrl=document.createElement(choice?"select":"input");
      if(!choice) ctrl.type=toggle?"checkbox":"time";
      if(toggle && this.page!==2) ctrl.setAttribute("role","switch");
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
      const [tone,symbol]={
        sem_debut:["kitchen","silverware-fork-knife"],debut:["evening","weather-night"],
        chambres_matin:["room","bed"],sem_volets:["week","calendar-week"],
        we_volets:["week","calendar-weekend"],alerte:["alarm","alarm-light"]
      }[rows[0][0]];
      heading.dataset.tone=tone;
      const icon=document.createElement("ha-icon");
      icon.setAttribute("icon","mdi:"+symbol);
      icon.setAttribute("aria-hidden","true");
      heading.append(icon,title);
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
    this.el("surface").dataset.dark=String(this.ha.themes?.darkMode ?? window.matchMedia?.("(prefers-color-scheme: dark)")?.matches ?? false);
    const status=this.el("status");
    const enabled=get("simulation_presence")?.state==="on";
    const invalid=get("valid")?.state==="off";
    status.dataset.active=String(enabled&&!invalid);
    status.textContent=enabled?(invalid?"Suspendue":"Activée"):"Désactivée";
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
          ctrl.replaceChildren(...opts.map(v=>new Option(String(v).replace(".",",")+(k.startsWith("duree_")?" s":" min"),v)));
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
