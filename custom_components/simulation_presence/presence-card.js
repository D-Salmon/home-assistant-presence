// Standalone Home Assistant card. Entity keys survive entity renaming.
const tag = "simulation-presence-card";
const pages = [
  ["Éclairage",
    ["Cuisine", ["sem_debut","Semaine · allumer à"], ["sem_fin","Semaine · éteindre à"],
      ["we_debut","Week-end · allumer à"], ["we_fin","Week-end · éteindre à"],
      ["repas","Soir · éclairage continu de"], ["apres","Soir · jusqu’à"]],
    ["Éclairage du soir", ["debut","Début au plus tôt"], ["avant_crepuscule","Autoriser avant le coucher du soleil"],
      ["fin","Extinction · semaine"], ["fin_weekend","Extinction · week-end"], ["intervalle","Intervalle des changements"]],
    ["Chambres · 0 à 2 allumées", ["chambres_matin","Durée après ouverture"],
      ["chambres_soir","Minimum avant fermeture"], ["chambres_pas","Intervalle des changements"]]],
  ["Volets", ["Semaine", ["sem_volets","Ouverture au plus tôt"], ["fermeture","Fermeture au plus tôt"]],
    ["Week-end", ["we_volets","Ouverture au plus tôt"], ["we_fermeture","Fermeture au plus tôt"]]],
  ["Alarme", ["Alerte lumineuse", ["alerte","Clignoter en cas d’alarme"], ["duree_on","Durée allumée"],
    ["duree_off","Durée éteinte"], ["restaurer","Restaurer les lumières après l’alerte"]], ["Volets", ["fermer_alarme","Fermer les volets en cas d’alarme"]]],
  ["Détecteurs", ["Détection supplémentaire", ["detectors","Fonctionnement"], ["detector_delay","Délai avant alarme"]]]
];

class PresenceCard extends HTMLElement {
  static getStubConfig() { return {type: "custom:" + tag}; }
  static getConfigElement() {
    const editor = document.createElement("simulation-presence-editor");
    return editor;
  }
  getCardSize() { return this.page === 0 ? 20 : 12; }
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
        #central{padding:5px 10px;background:white;color:#314960;border-radius:20px;font-size:12px;font-weight:600;white-space:nowrap}
        #central::before{content:"";display:inline-block;background:currentColor;width:8px;height:8px;border-radius:50%;margin-right:6px}
        #central[data-state=disarmed]{color:#087956}
        #central[data-state=armed_night]{color:#6138a5}
        #central:is([data-state=armed_away],[data-state=triggered],[data-state=pending]){color:#ac2944}
        #modes,#simulation{display:flex;gap:7px;margin:0 16px;padding:14px 0}
        #modes button{min-width:0;flex-direction:column;min-height:66px;font-size:13px;background:var(--mint);color:var(--teal);--mode:#087956}
        #modes button:nth-child(2){background:var(--lilac);color:var(--violet);--mode:#6138a5}
        #modes button:nth-child(3){background:var(--rose);color:var(--red);--mode:#ac2944}
        #modes button[aria-pressed=true]:disabled{background:var(--mode);color:white;opacity:1;cursor:default}
        #jointFields input,#inputs input[type=password]{width:100%;margin-top:5px;padding:10px;border:1px solid var(--edge);background:var(--field);color:var(--ink);border-radius:8px;font-size:16px}
        #joint{overflow:auto}
        #jointResult:not(:empty){margin:0 16px 10px;color:var(--amber);font-size:14px}
        #localArea[hidden]{display:none}
        #localArea{margin:0 16px 12px}
        #localControl{width:100%;padding:10px 12px;background:var(--sky);color:var(--blue)}
        #localState{margin-left:auto}
        #localNote{font-size:13px;margin:6px 0 0}
        #localNote[data-warn=true]{color:var(--red);font-weight:600}
        #simulation{align-items:center;justify-content:space-between;border-top:1px solid var(--line);padding-bottom:4px}
        #simulation h2{font-size:16px}
        #simulation ha-icon{color:var(--blue);--mdc-icon-size:22px}
        @container(max-width:390px){#simulation,#modes{margin:0 10px}#modes button{font-size:12px}}
        #general,#panel{padding:6px 16px}
        #panel{padding-bottom:14px}
        nav{gap:6px;padding:4px 16px 6px}
        button,select,input{font:inherit;color:inherit;cursor:pointer;margin:0}
        button{justify-content:center;gap:6px;min-height:44px;font-weight:600;border-radius:10px;border:1px solid transparent;flex:1;padding:8px 3px}
        nav button:first-child{--accent:#925000;color:var(--amber);background:var(--gold)}
        nav button:nth-child(2){--accent:#25529e;color:var(--blue);background:var(--sky)}
        nav button:last-child{--accent:#5836a2;color:var(--violet);background:var(--lilac)}
        nav button:nth-child(3){--accent:#aa2943;color:var(--red);background:var(--rose)}
        nav button[aria-pressed=true]{color:white;background:var(--accent);box-shadow:0 2px 4px #07182e20}
        h3{gap:9px;font-size:15px;font-weight:650;margin:10px 0 2px;padding:9px 11px;border-radius:8px;color:var(--blue);background:var(--sky)}
        h3[data-tone=kitchen]{color:var(--amber);background:var(--gold)}
        h3[data-tone=evening]{color:var(--teal);background:var(--mint)}
        h3[data-tone=room]{color:var(--violet);background:var(--lilac)}
        h3[data-tone=alarm]{color:var(--red);background:var(--rose)}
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
        #phone_test,#test{background:var(--primary-color,#007ea5);color:var(--text-primary-color,white);width:100%;margin-top:12px}
        :disabled{opacity:.55;cursor:default}
        p{font-size:14px;margin:12px 0 0}
        [role=alert]:not(:empty){background:var(--rose);color:var(--red);padding:10px;margin:8px 16px;border-radius:8px}
        #panel select[data-key=detectors]{width:165px;max-width:60%}
        .sensors{padding:10px;width:100%;margin-top:10px;background:var(--lilac);color:var(--violet);text-align:left;overflow-wrap:anywhere}
        @container(max-width:560px){
          nav button{flex-direction:column;gap:3px;font-size:13px;min-width:0}
        }
        @container(max-width:358px){
          nav{display:grid;grid-template-columns:1fr 1fr}
        }
        @container(max-width:390px){
          nav button{flex-direction:column;gap:3px;font-size:13px}
          header{flex-wrap:wrap;padding:12px;gap:6px}
          h2{font-size:17px} #general,#panel,nav{padding-inline:10px}
          label{font-size:14px} select,input[type=time]{width:100px;padding-inline:4px}
        }
        #configure{margin:4px auto 12px;color:var(--blue);background:var(--sky);gap:8px;display:flex;padding-inline:20px}
        #configure[hidden]{display:none}
        dialog{background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:16px;padding:18px;width:min(94vw,540px);max-height:85dvh}
        dialog::backdrop{background:#10203088}
        dialog{overflow:hidden}
        dialog[open]{display:flex;flex-direction:column}
        #form{display:flex;flex-direction:column;min-height:0}
        #inputs{overflow:auto;overscroll-behavior:contain;padding-right:5px}
        dialog section label{display:flex;justify-content:start;overflow-wrap:anywhere;gap:10px}
        dialog section strong{display:block;color:var(--violet);padding-top:12px}
        dialog .actions{display:flex;gap:8px;background:var(--surface);padding:10px 0}
        dialog button{color:var(--blue);background:var(--sky)}
        dialog button[type=submit]{background:#205499;color:white}
        dialog select{width:100%;max-width:100%;height:40px}
        dialog label{display:block;padding:7px 0}
        dialog label span{display:block;font-weight:600;margin-bottom:5px}
        dialog details{padding:10px 0;border-top:1px solid var(--line)}
        dialog summary{cursor:pointer;font-weight:600}
        dialog details label{display:flex;justify-content:start;overflow-wrap:anywhere;gap:10px}
        dialog :is(section,details) input[type=checkbox]{flex-shrink:0;appearance:auto!important;width:20px!important;height:20px!important}
        dialog :is(section,details) input[type=checkbox]::before{display:none!important}
        dialog input[type=search]{display:block;width:100%;height:42px;font:inherit;color:inherit;padding:10px;border:1px solid var(--edge);background:var(--field);border-radius:8px;margin:10px 0}
        dialog [hidden]{display:none!important}
        #recipients{font-weight:500;color:var(--ink)}
      </style>
      <ha-card id="surface"><header><h2><ha-icon icon="mdi:shield-home-outline" aria-hidden="true"></ha-icon><span id="panelName">Alarme</span></h2>
      <span id="central" aria-live="polite">Indisponible</span></header>
      <div id="modes" role="group" aria-label="Mode de l’alarme">
        <button id="off" disabled><ha-icon icon="mdi:shield-off-outline"></ha-icon>Désactivée</button>
        <button id="night" disabled><ha-icon icon="mdi:weather-night"></ha-icon>Nuit</button>
        <button id="away" disabled><ha-icon icon="mdi:lock-outline"></ha-icon>Absence</button>
      </div>
      <div id="localArea" hidden>
        <button id="localControl" type="button" aria-label="Piloter la centrale locale">
          <ha-icon icon="mdi:shield-home-outline"></ha-icon>Centrale locale
          <span id="localState" aria-live="polite"></span><ha-icon icon="mdi:chevron-right"></ha-icon>
        </button>
        <div id="localNote" role="status"></div>
      </div>
      <div id="jointResult" role="status" aria-live="polite"></div>
      <div id="alarmError" role="alert"></div>
      <div id="simulation"><h2><ha-icon icon="mdi:home-clock" aria-hidden="true"></ha-icon>Simulation de présence</h2>
      <span id="status" aria-live="polite"></span></div><div id="general"></div>
      <div role="alert" id="warning"></div><nav></nav><div id="panel"></div>
      <button id="configure" hidden><ha-icon icon="mdi:cog"></ha-icon>Reconfigurer</button>
      <dialog id="joint" aria-labelledby="jointTitle">
        <form id="jointForm" autocomplete="off">
          <h2 id="jointTitle"></h2><p id="jointSummary"></p>
          <div id="jointFields"></div>
          <div class="actions"><button type="button" id="jointCancel">Annuler</button>
          <button type="submit" id="jointSubmit">Confirmer</button></div>
        </form>
      </dialog>
      <dialog id="settings" aria-labelledby="heading"><h2 id="heading">Reconfigurer les équipements</h2>
      <form id="form"><div id="inputs"></div><div role="alert" id="message"></div>
      <div class="actions"><button type="button" id="dismiss">Annuler</button><button type="submit" id="save">Valider</button></div></form></dialog>
      <div role="alert" id="error"></div></ha-card>`;
    this.el = id => this.shadowRoot.getElementById(id);
    this.el("localControl").onclick=()=>{
      const entityId=this.ha.states[this.ids.get("detectors")]?.attributes.local_panel;
      if(entityId && !this.el("localControl").disabled)
        this.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId},bubbles:true,composed:true}));
    };
    this.modes=[
      ["off","disarmed","alarm_disarm",0],
      ["night","armed_night","alarm_arm_night",4],
      ["away","armed_away","alarm_arm_away",2]
    ];
    for(const [id,,service] of this.modes)
      this.el(id).onclick=()=>this.commandAlarm(id,service);
    this.el("configure").onclick=()=>this.configure();
    this.el("dismiss").onclick=()=>this.el("settings").close();
    this.el("settings").onclose=()=>{
      if(this.pinInput)this.pinInput.value="";
      this.pinInput=null;
      this.cancelFlow();
    };
    this.tabs = pages.map(([title],i)=>{
      const button = document.createElement("button");
      const icon=document.createElement("ha-icon");
      icon.setAttribute("icon",["mdi:lightbulb-group","mdi:window-shutter","mdi:alarm-light","mdi:motion-sensor"][i]);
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
    panel.replaceChildren();
    this.el("error").textContent="";
    this.tabs.forEach((b,i)=>b.setAttribute("aria-pressed",String(i===this.page)));
    const row=(parent,key,label)=>{
      const l=document.createElement("label");
      const toggle=["simulation_presence","auto_absence","avant_crepuscule","alerte","restaurer","fermer_alarme"].includes(key);
      const choice=["marge","intervalle","chambres_matin","chambres_soir","chambres_pas","duree_on","duree_off","detectors","detector_delay"].includes(key);
      const ctrl=document.createElement(choice?"select":"input");
      if(!choice) ctrl.type=toggle?"checkbox":"time";
      if(toggle && this.page!==2) ctrl.setAttribute("role","switch");
      ctrl.dataset.key=key;
      ctrl.disabled=true;
      ctrl.onchange=()=>this.send(key,ctrl);
      l.append(label,ctrl);
      parent.append(l);
      this.controls.set(key,ctrl);
    };
    row(this.el("general"),"simulation_presence","Activation manuelle de la simulation");
    row(this.el("general"),"auto_absence","Activation automatique avec l'alarme");
    row(this.el("general"),"marge","Marge aléatoire");
    for(const [title,...rows] of pages[this.page].slice(1)){
      const heading=document.createElement("h3");
      const [tone,symbol]={
        sem_debut:["kitchen","silverware-fork-knife"],debut:["evening","weather-night"],
        chambres_matin:["room","bed"],sem_volets:["week","calendar-week"],
        fermer_alarme:["week","window-shutter"],we_volets:["week","calendar-weekend"],alerte:["alarm","alarm-light"],detectors:["room","motion-sensor"]
      }[rows[0][0]];
      heading.dataset.tone=tone;
      const icon=document.createElement("ha-icon");
      icon.setAttribute("icon","mdi:"+symbol);
      icon.setAttribute("aria-hidden","true");
      heading.append(icon,title);
      panel.append(heading);
      for(const [key,label] of rows) row(panel,key,label);
    }
    if(this.page===3){
      for(const [key,title] of [["sensors_night","Nuit"],["sensors_away","Absence"]]){
        const b=document.createElement("button");
        b.id=key;
        b.className="sensors";
        b.textContent=title;
        b.onclick=()=>this.configure(key);
        panel.append(b);
      }
      const note=document.createElement("p");
      note.textContent="Liste vide : aucune détection dans ce mode. Les tests fonctionnent centrale désarmée, sans sirène. En mode Somfy + locale, chaque centrale surveille les détecteurs de son propre mode. Avec Somfy maître, la centrale locale suit les changements de mode reçus de Somfy.";
      const result=document.createElement("p");
      result.id="detector_result";
      result.setAttribute("aria-live","polite");
      const phone=document.createElement("button");
      phone.id="phone_test";
      phone.disabled=true;
      phone.onclick=()=>this.testPhone();
      const feedback=document.createElement("p");
      feedback.id="phone_feedback";
      feedback.setAttribute("role","status");
      panel.append(note,result,phone,feedback);
    }
    if(this.page===2){
      const test=document.createElement("button");
      test.id="test";
      test.disabled=true;
      test.onclick=()=>this.send("test",test);
      const note=document.createElement("p");
      note.textContent="Le test fait clignoter les éclairages sélectionnés sans activer la sirène. Un second appui l’arrête.";
      const recipients=document.createElement("p");
      recipients.id="recipients";
      const extra=document.createElement("button");
      extra.id="sirens";
      extra.className="sensors";
      extra.onclick=()=>this.configure("sirens");
      const help=document.createElement("p");
      help.textContent="Sirènes d’intrusion uniquement. Déclenchement avec la centrale, même si le clignotement est désactivé. Arrêt demandé après 60 s au plus tard.";
      panel.append(recipients,test,note,extra,help);
    }
  }
  set hass(hass){
    this.ha=hass;
    if(!this.ids.size || [...this.ids].some(([k,id])=>hass.states[id]?.attributes.simulation_presence_key!==k)
       || this.ids.size<30){
      this.ids.clear();
      for(const state of Object.values(hass.states)){
        const key=state.attributes.simulation_presence_key;
        if(key) this.ids.set(key,state.entity_id);
      }
    }
    this.sync();
  }
  syncAlarm(){
    const entity=this.ha.states[this.ids.get("detectors")]?.attributes.panel;
    const panel=this.ha.states[entity];
    const state=panel?.state;
    const attrs=panel?.attributes||{};
    const labels={disarmed:"Désactivée",armed_night:"Mode nuit",armed_away:"Mode absence",
      armed_home:"À domicile",armed_vacation:"Vacances",armed_custom_bypass:"Personnalisé",
      arming:"Armement…",disarming:"Désarmement…",pending:"Préalerte",triggered:"Déclenchée"};
    const detector=this.ha.states[this.ids.get("detectors")];
    const localId=detector?.attributes.local_panel;
    const local=this.ha.states[localId];
    const parallel=detector?.state==="Somfy + locale";
    const master=parallel && detector?.attributes.master_enabled;
    const mismatch=parallel && detector?.attributes.master_configured && !master;
    this.el("localArea").hidden=!localId&&!parallel;
    this.el("localState").textContent=labels[local?.state]||"Indisponible";
    this.el("localControl").disabled=!localId||!labels[local?.state];
    const notes=[];
    if(mismatch)notes.push("Somfy maître inactif. Vérifiez les identifiants configurés.");
    if(master && detector.attributes.master_issue && state!==local?.state)notes.push(detector.attributes.master_issue);
    if(!localId)notes.push("Sélectionnez une centrale locale dans Reconfigurer.");
    else if(!labels[local?.state])notes.push("Centrale locale indisponible.");
    else {
      if(!local.attributes.code_format)notes.push("Code de désarmement local à vérifier.");
      if(!labels[state])notes.push("État Somfy indisponible.");
      else if(state!==local.state)notes.push("États différents.");
    }
    if(!parallel)notes.push("Détecteurs locaux inactifs. Choisissez Somfy + locale.");
    const alert=[state,local?.state].includes("triggered");
    if(alert)notes.unshift("Alarme déclenchée.");
    this.el("localNote").dataset.warn=String(!!notes.length);
    this.el("localNote").textContent=[...notes,master ?
      (["armed_away","armed_night","disarmed"].includes(state) && state===local?.state ?
        "Somfy maître · Centrales synchronisées" : "Somfy maître") : parallel && localId && !mismatch ?
      (["armed_away","armed_night","disarmed"].includes(state) && state===local?.state ?
        "Centrales synchronisées · Commande groupée" : "Commande groupée") : ""].filter(Boolean).join(" ");
    const badge=this.el("central");
    badge.dataset.state=state||"unavailable";
    badge.textContent=this.sendingAlarm?"Envoi…":labels[state]||"Indisponible";
    this.el("panelName").textContent=/somfy/i.test(entity+" "+attrs.friendly_name)?"Somfy Home Alarm":attrs.friendly_name||"Alarme";
    this.jointPanels=parallel && !master && !mismatch && localId && localId!==entity ?
      [{id:entity,name:"Somfy",panel},{id:localId,name:local?.attributes.friendly_name||"Centrale locale",panel:local}] : null;
    for(const [id,target,,flag] of this.modes){
      const button=this.el(id);
      if(this.jointPanels){
        button.setAttribute("aria-pressed",String(this.jointPanels.every(p=>p.panel?.state===target)));
        button.disabled=!!this.sendingAlarm || !this.jointPlan(id).some(p=>p.send);
        continue;
      }
      button.setAttribute("aria-pressed",String(state===target));
      button.disabled=!!this.sendingAlarm || !labels[state] || state===target ||
        state==="disarming" || (!!flag && (!(attrs.supported_features & flag)
          || ["arming","pending","triggered"].includes(state)));
    }
    if(this.jointGoal){
      const {target,ids}=this.jointGoal;
      if(!this.jointPanels || ids.some(id=>!this.jointPanels.some(p=>p.id===id))){
        this.jointGoal=null;
        this.el("jointResult").textContent="";
      }else{
        const pending=this.jointPanels.filter(p=>ids.includes(p.id)&&p.panel?.state!==target);
        this.el("jointResult").textContent=pending.length ?
          "État demandé non confirmé · "+pending.map(p=>p.name).join(", ") : "";
        if(!pending.length)this.jointGoal=null;
      }
    }
    return panel;
  }
  jointPlan(id){
    const [,target,,flag]=this.modes.find(m=>m[0]===id);
    return this.jointPanels.map(({id:entity,name,panel})=>{
      const state=panel?.state;
      const attrs=panel?.attributes||{};
      const already=state===target;
      const ready=["armed_away","armed_night","armed_home","armed_vacation","armed_custom_bypass","disarmed"].includes(state);
      const send=!already && (flag ? ready && !!(attrs.supported_features & flag) :
        ready || ["arming","pending","triggered"].includes(state));
      const format=send && (!flag || attrs.code_arm_required!==false) ? attrs.code_format : null;
      return {entity,name,state,send,already,format};
    });
  }
  clearJoint(){
    this.el("jointFields").replaceChildren();
    this.el("jointForm").onsubmit=null;
  }
  openJoint(id,service){
    const plan=this.jointPlan(id);
    const dialog=this.el("joint");
    if(dialog.open)return;
    const action={off:"Désarmer",night:"Armer en mode Nuit",away:"Armer en mode Absence"}[id];
    this.el("jointTitle").textContent=action;
    this.el("jointSummary").textContent=plan.map(p=>p.name+(p.send?" · commande prévue":
      p.already?" · déjà dans ce mode":" · commande impossible")).join(" / ");
    this.el("jointSubmit").textContent=id==="off"?"Désarmer":"Armer";
    this.clearJoint();
    const codes=new Map();
    for(const p of plan.filter(p=>p.format)){
      const label=document.createElement("label");
      const input=document.createElement("input");
      input.type="password";
      input.autocomplete="off";
      input.inputMode=p.format==="number"?"numeric":"text";
      input.required=true;
      label.append("Code · "+p.name,input);
      this.el("jointFields").append(label);
      codes.set(p.entity,input);
    }
    const close=()=>{this.clearJoint();dialog.close();};
    this.el("jointCancel").onclick=close;
    dialog.oncancel=()=>this.clearJoint();
    this.el("jointForm").onsubmit=async event=>{
      event.preventDefault();
      if(this.sendingAlarm||!dialog.open)return;
      this.syncAlarm();
      const error=this.el("alarmError");
      if(!this.jointPanels || JSON.stringify(this.jointPlan(id))!==JSON.stringify(plan)){
        close();
        error.textContent="L’état des centrales a changé. Vérifiez les deux états et recommencez.";
        return;
      }
      const targets=plan.filter(p=>p.send);
      this.sendingAlarm=true;
      this.syncAlarm();
      this.jointGoal={target:this.modes.find(m=>m[0]===id)[1],ids:targets.map(p=>p.entity)};
      const calls=targets.map(async p=>{
        const data={entity_id:p.entity};
        const field=codes.get(p.entity);
        if(field){data.code=field.value;field.value="";}
        return this.ha.callService("alarm_control_panel",service,data);
      });
      close();
      let timer;
      const results=await Promise.race([Promise.allSettled(calls),
        new Promise(resolve=>{timer=setTimeout(()=>resolve(null),15000);})]);
      clearTimeout(timer);
      if(!results){
        this.sendingAlarm=false;
        this.syncAlarm();
        error.textContent="Réponse tardive. Vérifiez les deux états avant de réessayer.";
        return;
      }
      const failed=targets.filter((p,i)=>results[i].status==="rejected").map(p=>p.name);
      this.sendingAlarm=false;
      this.syncAlarm();
      if(failed.length)error.textContent="Échec · "+failed.join(", ")+". Vérifiez les deux états.";
    };
    dialog.showModal();
  }
  async commandAlarm(id,service){
    const panel=this.syncAlarm();
    if(this.el(id).disabled) return;
    const error=this.el("alarmError");
    error.textContent="";
    if(this.jointPanels)return this.openJoint(id,service);
    if(!panel)return;
    const entityId=panel.entity_id;
    if(panel.attributes.code_format && (id==="off" || panel.attributes.code_arm_required!==false)){
      this.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId},bubbles:true,composed:true}));
      return;
    }
    this.sendingAlarm=true;
    this.syncAlarm();
    try{
      await this.ha.callService("alarm_control_panel",service,{entity_id:entityId});
    }catch{
      error.textContent="Commande refusée. Vérifiez la centrale dans Home Assistant.";
    }finally{
      this.sendingAlarm=false;
      this.syncAlarm();
    }
  }
  sync(){
    if(!this.ha) return;
    this.syncAlarm();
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
      ctrl.disabled=(this.page===3 && ["detectors","detector_delay"].includes(k) && !this.ha.user?.is_admin) || !s || ["unavailable","unknown"].includes(s.state);
      if(ctrl.disabled) continue;
      if(ctrl.type==="checkbox") ctrl.checked=s.state==="on";
      else if(ctrl.tagName==="SELECT"){
        const opts=s.attributes.options||[];
        if(ctrl.dataset.list!==opts.join(",")){
          ctrl.dataset.list=opts.join(",");
          ctrl.replaceChildren(...opts.map(v=>new Option(k==="detectors"?v:String(v).replace(".",",")+(k.startsWith("duree_")||k==="detector_delay"?" s":" min"),v)));
        }
        ctrl.value=s.state;
      }else if(this.shadowRoot.activeElement!==ctrl) ctrl.value=s.state.slice(0,5);
    }
    this.el("configure").hidden=!(this.ha.user?.is_admin && get("simulation_presence")?.attributes.presence_entry_id);
    if(this.page===3){
      const target=get("phone_test");
      const configured=target?.attributes.phone_configured;
      const phone=this.el("phone_test");
      phone.disabled=!configured || target.state==="unavailable" || !!this.testingPhone;
      phone.textContent=this.testingPhone?"Envoi en cours…":"Tester la notification";
      this.el("phone_feedback").textContent=configured?(this.phoneFeedback||""):
        "Choisissez un téléphone dans Reconfigurer → Téléphones à notifier.";
      const attrs=get("detectors")?.attributes||{};
      for(const [mode,title] of [["night","Nuit"],["away","Absence"]]){
        const b=this.el("sensors_"+mode);
        const count=attrs[mode+"_count"]||0;
        b.disabled=this.el("configure").hidden;
        b.textContent=title+" · "+count+" détecteur"+(count>1?"s":"")+(b.disabled?"":" · Modifier");
      }
      const state=this.ha.states[attrs.panel]?.state;
      const label={armed_away:"Absence",armed_night:"Nuit",disarmed:"Désarmée",triggered:"Alarme déclenchée"}[state];
      this.el("detector_result").textContent="Centrale : "+(label||"hors des modes surveillés")+(attrs.last_detection?" — "+attrs.last_detection:"")+(attrs.local_detection?" · "+attrs.local_detection:"");
    }
    const test=this.el("test");
    if(test){
      const s=get("test");
      const extra=this.el("sirens");
      const n=s?.attributes.siren_count||0;
      extra.disabled=this.el("configure").hidden || s?.attributes.siren_count==null;
      extra.textContent="Sirènes supplémentaires · "+n+(extra.disabled?"":" · Modifier");
      const count=s?.attributes.explicit_lights;
      this.el("recipients").textContent=count ? (count===1?"1 lumière sélectionnée":count+" lumières sélectionnées") :
        "Liste vide : les 6 lumières de la simulation seront utilisées pour le test et l’alerte.";
      test.disabled=!s || s.state==="unavailable";
      test.textContent=s?.attributes.test_active?"Arrêter le test":"Tester les lumières · 6 s";
    }
  }
  disconnectedCallback(){
    if(this.el("joint").open){this.clearJoint();this.el("joint").close();}
    if(this.el("settings")?.open) this.el("settings").close();
    this.cancelFlow();
  }
  cancelFlow(){
    if(!this.flow || this.saving) return;
    const path=this.flow;
    this.flow=null;
    this.ha.callApi("DELETE",path).catch(()=>{});
  }
  async configure(focusKey=null){
    const ha=this.ha;
    const entry_id=ha.states[this.ids.get("simulation_presence")]?.attributes.presence_entry_id;
    if(!ha.user?.is_admin || !entry_id || this.flow || this.el("configure").disabled) return;
    const trigger=this.el("configure"), dialog=this.el("settings");
    const api="config/config_entries/flow";
    const headers={"HA-Frontend-Base":location.origin};
    trigger.disabled=true;
    this.el("error").textContent="";
    try{
      const step=await ha.callApi("POST",api,{handler:"simulation_presence",entry_id},headers);
      if(step.type!=="form" || step.step_id!=="reconfigure") throw Error("Reconfiguration indisponible.");
      this.flow=api+"/"+step.flow_id;
      if(!this.isConnected){this.cancelFlow();return;}
      this.renderSettings(step,focusKey);
      this.el("message").textContent="";
      dialog.showModal();
      this.el("inputs").scrollTop=0;
    }catch(err){
      this.cancelFlow();
      this.el("error").textContent=err.message||"Impossible de charger les équipements.";
    }finally{trigger.disabled=false;}
  }
  renderSettings(step,focusKey=null){
    const inputs=this.el("inputs"), dialog=this.el("settings"), form=this.el("form");
    inputs.replaceChildren();
    const names={cuisine:"Cuisine",bureau:"Bureau",couloir:"Couloir",chambre_1:"Chambre 1",
      local_panel:"Centrale locale avec PIN (une seule, facultative)",chambre_2:"Chambre 2",chambre_3:"Chambre 3",volets:"Volets",alarme:"Centrale d’alarme",
      sirens:"Sirènes supplémentaires",flash_lights:"Lumières de l’alerte",sensors_night:"Détecteurs nuit",
      sensors_away:"Détecteurs absence",phone:"Téléphones à notifier"};
    const dedicated=focusKey==="sirens"||focusKey==="sensors_night"||focusKey==="sensors_away";
    this.el("heading").textContent=dedicated?names[focusKey]:"Reconfigurer les équipements";
    const read={};
    let clearPin;
    const supportsPin=step.data_schema.some(field=>field.name==="alarmo_pin");
    this.pinInput=null;
    const states=this.ha.states;
    const title=id=>states[id]?.attributes.friendly_name || this.ha.entities?.[id]?.name || id;
    const eligible=id=>{
      const cls=states[id]?.attributes.device_class;
      if(this.ha.entities?.[id]?.entity_category)return false;
      if(cls)return ["motion","presence","occupancy","door","garage_door","window","opening"].includes(cls);
      const tokens=(id.slice(14)+" "+title(id)).normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().split(/[^a-z0-9]+/);
      return !tokens.some(t=>["battery","batterie","low","fault","smoke","fumee","test","tamper","trouble","diagnostic","reports","connectivity","problem","sabotage","defaut"].includes(t))
        && tokens.some(t=>["contact","motion","mouvement","presence","occupancy","occupation","opening","ouverture","door","porte","window","fenetre"].includes(t));
    };
    const captionFor=id=>title(id)===id?id:title(id)+" · "+id;
    const items=Object.keys(states).filter(id=>!states[id].attributes.simulation_presence_key)
      .sort((a,b)=>title(a).localeCompare(title(b),"fr"));
    for(const field of step.data_schema){
      const key=field.name;
      if(key==="alarmo_pin" || key==="clear_pin")continue;
      if(!names[key]) throw Error("Mettez à jour la carte avant de reconfigurer.");
      const initial=field.description?.suggested_value ?? field.suggested_value ?? field.default;
      if(dedicated && key!==focusKey){
        if(initial==null && field.required)throw Error("Réglages incomplets. Ouvrez Reconfigurer.");
        read[key]=()=>key==="phone"?[].concat(initial||[]).filter(x=>x.startsWith("mobile_app_")):initial??[];
        continue;
      }
      const sensor=key.startsWith("sensors_");
      const mobile=key==="phone";
      const domains=key==="sirens"?["siren"]:sensor?["binary_sensor"]:key==="volets"?["cover"]:(key==="alarme"||key==="local_panel")?["alarm_control_panel"]:["light","switch"];
      const ids=mobile?Object.keys(this.ha.services?.notify||{}).filter(x=>x.startsWith("mobile_app_")):items.filter(id=>domains.includes(id.split(".")[0])&&(!sensor||eligible(id)));
      const multiple=key==="local_panel"||key==="sirens"||mobile||sensor||key==="volets"||key==="flash_lights";
      if(!multiple){
        const label=document.createElement("label"), caption=document.createElement("span");
        const select=document.createElement("select");
        caption.textContent=names[key];
        select.required=true;
        select.append(new Option("Sélectionner une entité",""));
        if(initial&&!ids.includes(initial))ids.unshift(initial);
        for(const id of ids) select.append(new Option(captionFor(id),id));
        select.value=initial||"";
        label.append(caption,select);
        inputs.append(label);
        read[key]=()=>select.value;
        continue;
      }
      const selected=new Set(mobile?[].concat(initial||[]).filter(x=>x.startsWith("mobile_app_")):initial||[]);
      const details=document.createElement(dedicated?"section":"details"), summary=document.createElement(dedicated?"strong":"summary");
      const refresh=()=>{summary.textContent=(dedicated?"":names[key]+" · ")+selected.size+(selected.size>1?" sélections":" sélection");};
      refresh();
      const search=document.createElement("input");
      search.type="search";
      search.placeholder="Rechercher par nom ou identifiant";
      search.setAttribute("aria-label","Rechercher · "+names[key]);
      search.onkeydown=e=>{if(e.key==="Enter")e.preventDefault();};
      details.append(summary,search);
      if(sensor){
        const hint=document.createElement("p");
        hint.textContent="Mouvement, présence et ouverture · Seul le passage de off à on est pris en compte.";
        if(!ids.length)hint.textContent+=" Aucun détecteur compatible trouvé.";
        details.append(hint);
      }
      if(key==="local_panel"){
        const info=document.createElement("p");
        info.textContent="Sélectionnez une centrale autonome Home Assistant, distincte de Somfy. Le mode Somfy + locale active les commandes groupées.";
        details.append(info);
      }
      if(key==="sirens"){
        const info=document.createElement("p");
        info.textContent="Choisissez uniquement des sirènes d’intrusion dédiées. Excluez les détecteurs incendie. Décochez tout pour désactiver."+(!ids.length?" Aucune entité siren disponible.":"");
        details.append(info);
      }
      const rows=[];
      for(const id of new Set([...selected,...ids])){
        const label=document.createElement("label"), check=document.createElement("input");
        check.type="checkbox";
        check.checked=selected.has(id);
        check.onchange=()=>{if(check.checked)selected.add(id);else selected.delete(id);refresh();};
        label.append(check,sensor&&!ids.includes(id)?"Déjà sélectionné · à vérifier · "+captionFor(id):mobile?id.slice(11).replaceAll("_"," "):captionFor(id));
        details.append(label);
        rows.push(label);
      }
      search.oninput=()=>{for(const row of rows)row.hidden=!row.textContent.toLowerCase().includes(search.value.toLowerCase());};
      inputs.append(details);
      if(key==="flash_lights"){
        const note=document.createElement("p");
        note.textContent="Si la liste est vide, les 6 lumières de la simulation clignotent. Sinon, seules les lumières cochées sont utilisées. Sélectionnez uniquement des éclairages.";
        inputs.append(note);
      }
      read[key]=()=>[...selected];
      if(key==="local_panel" && supportsPin){
        const label=document.createElement("label"), title=document.createElement("span");
        const configured=this.ha.states[this.ids.get("detectors")]?.attributes.master_configured;
        title.textContent="Code PIN Alarmo · Somfy maître";
        const pin=this.pinInput=document.createElement("input");
        pin.type="password";
        pin.inputMode="numeric";
        pin.autocomplete="new-password";
        pin.pattern="[0-9]+";
        pin.placeholder=configured?"Vide pour conserver le code":"Facultatif · code numérique";
        label.append(title,pin);
        const hint=document.createElement("p");
        hint.textContent="En mode Somfy + locale, Alarmo suivra les armements et désarmements reçus de Somfy. Utilisez un code dédié. Home Assistant le conserve localement.";
        inputs.append(label,hint);
        if(configured){
          const remove=document.createElement("label");
          clearPin=document.createElement("input");
          clearPin.type="checkbox";
          clearPin.onchange=()=>{pin.disabled=clearPin.checked;if(pin.disabled)pin.value="";};
          remove.append(clearPin," Effacer le code enregistré et désactiver le suivi");
          inputs.append(remove);
        }
      }
    }
    if(Object.keys(read).length!==Object.keys(names).length) throw Error("Formulaire incomplet. Utilisez la fiche de l’intégration.");
    dialog.oncancel=e=>{if(this.saving)e.preventDefault();};
    form.onsubmit=async e=>{
      e.preventDefault();
      if(this.saving||!this.flow)return;
      const data=Object.fromEntries(Object.entries(read).map(([k,get])=>[k,get()]));
      const msg=this.el("message");
      if(!data.local_panel.length && this.ha.states[this.ids.get("detectors")]?.state==="Somfy + locale"){
        msg.textContent="Quittez le mode Somfy + locale avant de retirer la centrale locale.";return;
      }
      if(data.local_panel.length>1||data.local_panel.includes(data.alarme)){
        msg.textContent="Choisissez une seule centrale locale distincte de Somfy.";return;
      }
      if(!data.volets.length){msg.textContent="Sélectionnez au moins un volet.";return;}
      if(new Set([data.cuisine,data.bureau,data.couloir,data.chambre_1,data.chambre_2,data.chambre_3]).size!==6){msg.textContent="Choisissez six éclairages distincts.";return;}
      if(this.pinInput?.value){
        if(!data.local_panel.length){msg.textContent="Sélectionnez Alarmo comme centrale locale.";return;}
        data.alarmo_pin=this.pinInput.value;
        this.pinInput.value="";
      }
      if(clearPin?.checked)data.clear_pin=true;
      this.saving=true;
      this.el("save").disabled=this.el("dismiss").disabled=true;
      try{
        const result=await this.ha.callApi("POST",this.flow,data,{"HA-Frontend-Base":location.origin});
        if(result.type==="abort" && result.reason==="reconfigure_successful"){
          this.flow=null;
          this.phoneFeedback="";
          dialog.close();
        }else msg.textContent="Configuration refusée. Vérifiez les entités sélectionnées.";
      }catch{msg.textContent="Enregistrement impossible. Vérifiez les réglages et ressaisissez le code si nécessaire.";}
      finally{
        this.saving=false;
        this.el("save").disabled=this.el("dismiss").disabled=false;
        if(!this.isConnected)this.cancelFlow();
      }
    };
  }
  async testPhone(){
    const id=this.ids.get("phone_test");
    if(this.testingPhone || !id || this.el("phone_test").disabled)return;
    this.testingPhone=true;
    this.phoneFeedback="";
    this.sync();
    try{
      await this.ha.callService("button","press",{entity_id:id});
      this.phoneFeedback="Demande envoyée. Vérifiez la réception sur chaque téléphone sélectionné.";
    }catch(err){
      this.phoneFeedback=err.message||"Envoi impossible. Vérifiez les téléphones configurés.";
    }finally{
      this.testingPhone=false;
      this.sync();
    }
  }
  async send(key,ctrl){
    const id=this.ids.get(key);
    if(!id) return;
    if(key==="detectors" && ctrl.value==="Somfy + locale"){
      const local=this.ha.states[this.ha.states[id]?.attributes.local_panel];
      if(!local || !local.attributes.code_format || !(local.attributes.supported_features & 8)){
        this.el("error").textContent="Reconfigurer · Choisissez une centrale locale disponible avec code PIN et déclenchement.";
        this.sync();return;
      }
      if(!window.confirm("Autoriser les détecteurs à déclencher chaque centrale selon son mode et activer le pilotage des deux centrales ?")){
        this.sync();return;
      }
      this.el("error").textContent="";
    }
    if(key==="detectors" && ctrl.value==="Actif · Somfy" &&
       !window.confirm("Autoriser les détecteurs sélectionnés à déclencher réellement l’alarme Somfy quand la centrale est armée en Nuit ou Absence ?")){
      this.sync();return;
    }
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
    description:"Éclairage, volets, alarme et détecteurs."});
}
