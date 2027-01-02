const $ = s => document.querySelector(s),
    esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';')
const pages = ['FRITZ!Box-Verwaltung', 'Netzwerkverwaltung']
pages.push('Netzwerkübersicht','Sicherungen')
let assistant=false,maps={},view='',zoom=90,folded=new Set(),mapFilter='all',expanded=false
// Material Design Icons 7.4.47, Pictogrammers (MDI-LICENSE.txt)
const paths = {
  "router-wireless": "M20.2,5.9L21,5.1C19.6,3.7 17.8,3 16,3C14.2,3 12.4,3.7 11,5.1L11.8,5.9C13,4.8 14.5,4.2 16,4.2C17.5,4.2 19,4.8 20.2,5.9M19.3,6.7C18.4,5.8 17.2,5.3 16,5.3C14.8,5.3 13.6,5.8 12.7,6.7L13.5,7.5C14.2,6.8 15.1,6.5 16,6.5C16.9,6.5 17.8,6.8 18.5,7.5L19.3,6.7M19,13H17V9H15V13H5A2,2 0 0,0 3,15V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V15A2,2 0 0,0 19,13M8,18H6V16H8V18M11.5,18H9.5V16H11.5V18M15,18H13V16H15V18Z",
  "devices": "M3 6H21V4H3C1.9 4 1 4.9 1 6V18C1 19.1 1.9 20 3 20H7V18H3V6M13 12H9V13.78C8.39 14.33 8 15.11 8 16C8 16.89 8.39 17.67 9 18.22V20H13V18.22C13.61 17.67 14 16.88 14 16S13.61 14.33 13 13.78V12M11 17.5C10.17 17.5 9.5 16.83 9.5 16S10.17 14.5 11 14.5 12.5 15.17 12.5 16 11.83 17.5 11 17.5M22 8H16C15.5 8 15 8.5 15 9V19C15 19.5 15.5 20 16 20H22C22.5 20 23 19.5 23 19V9C23 8.5 22.5 8 22 8M21 18H17V10H21V18Z",
  "lan": "M10,2C8.89,2 8,2.89 8,4V7C8,8.11 8.89,9 10,9H11V11H2V13H6V15H5C3.89,15 3,15.89 3,17V20C3,21.11 3.89,22 5,22H9C10.11,22 11,21.11 11,20V17C11,15.89 10.11,15 9,15H8V13H16V15H15C13.89,15 13,15.89 13,17V20C13,21.11 13.89,22 15,22H19C20.11,22 21,21.11 21,20V17C21,15.89 20.11,15 19,15H18V13H22V11H13V9H14C15.11,9 16,8.11 16,7V4C16,2.89 15.11,2 14,2H10M10,4H14V7H10V4M5,17H9V20H5V17M15,17H19V20H15V17Z",
  "backup-restore": "M12,3A9,9 0 0,0 3,12H0L4,16L8,12H5A7,7 0 0,1 12,5A7,7 0 0,1 19,12A7,7 0 0,1 12,19C10.5,19 9.09,18.5 7.94,17.7L6.5,19.14C8.04,20.3 9.94,21 12,21A9,9 0 0,0 21,12A9,9 0 0,0 12,3M14,12A2,2 0 0,0 12,10A2,2 0 0,0 10,12A2,2 0 0,0 12,14A2,2 0 0,0 14,12Z",
  "shield-check-outline": "M21,11C21,16.55 17.16,21.74 12,23C6.84,21.74 3,16.55 3,11V5L12,1L21,5V11M12,21C15.75,20 19,15.54 19,11.22V6.3L12,3.18L5,6.3V11.22C5,15.54 8.25,20 12,21M10,17L6,13L7.41,11.59L10,14.17L16.59,7.58L18,9",
  "cellphone": "M17,19H7V5H17M17,1H7C5.89,1 5,1.89 5,3V21A2,2 0 0,0 7,23H17A2,2 0 0,0 19,21V3C19,1.89 18.1,1 17,1Z",
  "home-assistant": "M21.8,13H20V21H13V17.67L15.79,14.88L16.5,15C17.66,15 18.6,14.06 18.6,12.9C18.6,11.74 17.66,10.8 16.5,10.8A2.1,2.1 0 0,0 14.4,12.9L14.5,13.61L13,15.13V9.65C13.66,9.29 14.1,8.6 14.1,7.8A2.1,2.1 0 0,0 12,5.7A2.1,2.1 0 0,0 9.9,7.8C9.9,8.6 10.34,9.29 11,9.65V15.13L9.5,13.61L9.6,12.9A2.1,2.1 0 0,0 7.5,10.8A2.1,2.1 0 0,0 5.4,12.9A2.1,2.1 0 0,0 7.5,15L8.21,14.88L11,17.67V21H4V13H2.25C1.83,13 1.42,13 1.42,12.79C1.43,12.57 1.85,12.15 2.28,11.72L11,3C11.33,2.67 11.67,2.33 12,2.33C12.33,2.33 12.67,2.67 13,3L17,7V6H19V9L21.78,11.78C22.18,12.18 22.59,12.59 22.6,12.8C22.6,13 22.2,13 21.8,13M7.5,12A0.9,0.9 0 0,1 8.4,12.9A0.9,0.9 0 0,1 7.5,13.8A0.9,0.9 0 0,1 6.6,12.9A0.9,0.9 0 0,1 7.5,12M16.5,12C17,12 17.4,12.4 17.4,12.9C17.4,13.4 17,13.8 16.5,13.8A0.9,0.9 0 0,1 15.6,12.9A0.9,0.9 0 0,1 16.5,12M12,6.9C12.5,6.9 12.9,7.3 12.9,7.8C12.9,8.3 12.5,8.7 12,8.7C11.5,8.7 11.1,8.3 11.1,7.8C11.1,7.3 11.5,6.9 12,6.9Z",
  "desktop-tower-monitor": "M22,18H17A1,1 0 0,1 16,17V7A1,1 0 0,1 17,6H22A1,1 0 0,1 23,7V17A1,1 0 0,1 22,18M22,8H17V9H22V8M22,10H17V11H22V10M9,15V17H10V18H5V17H6V15H2A1,1 0 0,1 1,14V7A1,1 0 0,1 2,6H13A1,1 0 0,1 14,7V14A1,1 0 0,1 13,15H9M12,8H3V13H12V8Z",
  "access-point": "M4.93,4.93C3.12,6.74 2,9.24 2,12C2,14.76 3.12,17.26 4.93,19.07L6.34,17.66C4.89,16.22 4,14.22 4,12C4,9.79 4.89,7.78 6.34,6.34L4.93,4.93M19.07,4.93L17.66,6.34C19.11,7.78 20,9.79 20,12C20,14.22 19.11,16.22 17.66,17.66L19.07,19.07C20.88,17.26 22,14.76 22,12C22,9.24 20.88,6.74 19.07,4.93M7.76,7.76C6.67,8.85 6,10.35 6,12C6,13.65 6.67,15.15 7.76,16.24L9.17,14.83C8.45,14.11 8,13.11 8,12C8,10.89 8.45,9.89 9.17,9.17L7.76,7.76M16.24,7.76L14.83,9.17C15.55,9.89 16,10.89 16,12C16,13.11 15.55,14.11 14.83,14.83L16.24,16.24C17.33,15.15 18,13.65 18,12C18,10.35 17.33,8.85 16.24,7.76M12,10A2,2 0 0,0 10,12A2,2 0 0,0 12,14A2,2 0 0,0 14,12A2,2 0 0,0 12,10Z",
  "printer-3d": "M19,6A1,1 0 0,0 20,5A1,1 0 0,0 19,4A1,1 0 0,0 18,5A1,1 0 0,0 19,6M19,2A3,3 0 0,1 22,5V11H18V7H6V11H2V5A3,3 0 0,1 5,2H19M18,18.25C18,18.63 17.79,18.96 17.47,19.13L12.57,21.82C12.4,21.94 12.21,22 12,22C11.79,22 11.59,21.94 11.43,21.82L6.53,19.13C6.21,18.96 6,18.63 6,18.25V13C6,12.62 6.21,12.29 6.53,12.12L11.43,9.68C11.59,9.56 11.79,9.5 12,9.5C12.21,9.5 12.4,9.56 12.57,9.68L17.47,12.12C17.79,12.29 18,12.62 18,13V18.25M12,11.65L9.04,13L12,14.6L14.96,13L12,11.65M8,17.66L11,19.29V16.33L8,14.71V17.66M16,17.66V14.71L13,16.33V19.29L16,17.66Z",
  "lightbulb-outline": "M12,2A7,7 0 0,1 19,9C19,11.38 17.81,13.47 16,14.74V17A1,1 0 0,1 15,18H9A1,1 0 0,1 8,17V14.74C6.19,13.47 5,11.38 5,9A7,7 0 0,1 12,2M9,21V20H15V21A1,1 0 0,1 14,22H10A1,1 0 0,1 9,21M12,4A5,5 0 0,0 7,9C7,11.05 8.23,12.81 10,13.58V16H14V13.58C15.77,12.81 17,11.05 17,9A5,5 0 0,0 12,4Z",
  "harddisk": "M6,2H18A2,2 0 0,1 20,4V20A2,2 0 0,1 18,22H6A2,2 0 0,1 4,20V4A2,2 0 0,1 6,2M12,4A6,6 0 0,0 6,10C6,13.31 8.69,16 12.1,16L11.22,13.77C10.95,13.29 11.11,12.68 11.59,12.4L12.45,11.9C12.93,11.63 13.54,11.79 13.82,12.27L15.74,14.69C17.12,13.59 18,11.9 18,10A6,6 0 0,0 12,4M12,9A1,1 0 0,1 13,10A1,1 0 0,1 12,11A1,1 0 0,1 11,10A1,1 0 0,1 12,9M7,18A1,1 0 0,0 6,19A1,1 0 0,0 7,20A1,1 0 0,0 8,19A1,1 0 0,0 7,18M12.09,13.27L14.58,19.58L17.17,18.08L12.95,12.77L12.09,13.27Z",
  "chevron-right": "M8.59,16.58L13.17,12L8.59,7.41L10,6L16,12L10,18L8.59,16.58Z",
  "nas": "M4,5C2.89,5 2,5.89 2,7V17C2,18.11 2.89,19 4,19H20C21.11,19 22,18.11 22,17V7C22,5.89 21.11,5 20,5H4M4.5,7A1,1 0 0,1 5.5,8A1,1 0 0,1 4.5,9A1,1 0 0,1 3.5,8A1,1 0 0,1 4.5,7M7,7H20V17H7V7M8,8V16H11V8H8M12,8V16H15V8H12M16,8V16H19V8H16M9,9H10V10H9V9M13,9H14V10H13V9M17,9H18V10H17V9Z",
  "power-socket-eu": "M7.5,10.5A1.5,1.5 0 0,1 9,12A1.5,1.5 0 0,1 7.5,13.5C6.66,13.5 6,12.83 6,12A1.5,1.5 0 0,1 7.5,10.5M16.5,10.5A1.5,1.5 0 0,1 18,12A1.5,1.5 0 0,1 16.5,13.5A1.5,1.5 0 0,1 15,12A1.5,1.5 0 0,1 16.5,10.5M4.22,2H19.78C21,2 22,3 22,4.22V19.78A2.22,2.22 0 0,1 19.78,22H4.22C3,22 2,21 2,19.78V4.22A2.22,2.22 0 0,1 4.22,2M12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20A8,8 0 0,0 20,12A8,8 0 0,0 12,4Z",
  "television": "M21,17H3V5H21M21,3H3A2,2 0 0,0 1,5V17A2,2 0 0,0 3,19H8V21H16V19H21A2,2 0 0,0 23,17V5A2,2 0 0,0 21,3Z",
  "video-wireless-outline": "M15,12V20H5V12H15M16,10H4A1,1 0 0,0 3,11V21A1,1 0 0,0 4,22H16A1,1 0 0,0 17,21V17.5L21,21.5V10.5L17,14.5V11A1,1 0 0,0 16,10M3,3.86L4.4,5.24C7.5,2.19 12.5,2.19 15.6,5.24L17,3.86C13.14,0.05 6.87,0.05 3,3.86M5.8,6.63L7.2,8C8.75,6.5 11.25,6.5 12.8,8L14.2,6.63C11.88,4.34 8.12,4.34 5.8,6.63Z"
}
const glyph = key => '<svg width="23" height="23" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="'+paths[key]+'"/></svg>'
const icon = i => glyph(['router-wireless','devices','lan','backup-restore'][i])
const disc = key => '<span class="disc">'+glyph(key)+'</span>'
function deviceIcon(label){
    const rules=[[/rpt-|repeater/i,'access-point'],[/fritz!box|hive-(dsl|mst)/i,'router-wireless'],[/home.?assistant/i,'home-assistant'],[/octoprint/i,'printer-3d'],[/iphone|android|pixel|galaxy/i,'cellphone'],[/desktop|laptop|notebook/i,'desktop-tower-monitor'],[/licht|lampe|led/i,'lightbulb-outline'],[/steckdose|shellyplug/i,'power-socket-eu'],[/cam-|kamera/i,'video-wireless-outline'],[/firetv|^tv-/i,'television']]
    return rules.find(([pattern])=>pattern.test(label))?.[1]||'devices'
}
function paintTheme(){
    let dark=window.matchMedia('(prefers-color-scheme: dark)').matches
    try{
        const ha=window.parent.document.querySelector('home-assistant')
        if(typeof ha?.hass?.themes?.darkMode==='boolean')dark=ha.hass.themes.darkMode
    }catch{}
    const value=dark?'dark':'light'
    if(document.documentElement.dataset.theme!==value)document.documentElement.dataset.theme=value
}
if(typeof window!=='undefined'){
    paintTheme()
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change',paintTheme)
    setInterval(()=>{if(!document.hidden)paintTheme()},3000)
}
const btn = (a, t, i = '', cl = '') => '<button type="button" class="' + cl + '" data-act="' + a + '" data-id="' + i + '">' + esc(t) + '</button>'
const pill = (v, c = '') => '<span class="pill ' + c + '">' + esc(v) + '</span>'
const name = r => r.friendly_name || r.name || '—',
    live = r => r.active === '1',
    reserved = r => r.static_dhcp === '1'
let boxes = [],
    rows = [],
    groups = [],
    issues = [],
    page = 0,
    busy = false,
    handler, filter = '',
    term = '',
    demo = false
const dialog = $('dialog'), overlay=$('#busy')
overlay.oncancel=e=>e.preventDefault()
const pref='hive.confirmBackup.v1'
function confirmBackup(){
 try{return localStorage.getItem(pref)!=='off'}catch{return true}
}
const protectedDevice=r=>/fritz!|(?:^|[- ])rpt[-_ ]?[0-9]+|repeater/i.test(r.name+' '+r.friendly_name)||boxes.some(b=>b.mac===r.mac.toUpperCase())
const conflictKinds=['diff','ip','mac']
const byName=new Intl.Collator('de',{numeric:true,sensitivity:'base'})
const filters=['','on','off','problems','diff','ip','mac','dhcp','vpn','returned','repeatOnly']
const labels=['Alle','Aktiv','Inaktiv','Probleme','Namen','IP-Konflikte','MAC-Konflikte','DHCP','VPN','Wieder erkannt','Nur Repeater']
const managed=r=>boxes.some(b=>b.mac===r.mac.toUpperCase()||b.host===r.ip)
const primary=g=>g.filter(x=>!x.obs.diagnostic)
const onlyRepeaters=g=>g.every(x=>x.obs.diagnostic)
const connected=g=>g.some(x=>x.obs.links?.length)
const activeGroup=g=>connected(g)||primary(g).some(live)
const secondaryOnly=g=>onlyRepeaters(g)&&!connected(g)&&rows.some(x=>!x.obs.diagnostic)
const displayIp=g=>{
    const candidates=primary(g).filter(x=>x.ip)
    const preferred=candidates.find(x=>boxes[x.b].dhcp===true)||candidates[0]
    if(preferred)return preferred.ip
    const ips=[...new Set(g.map(x=>x.obs.ip).filter(Boolean))]
    return ips.length===1?ips[0]:''
}
const rank=x=>x.obs.diagnostic?10:(/^PC-(?:[0-9A-F]{2}-){5}[0-9A-F]{2}$|^PC-(?:[0-9]+-){3}[0-9]+$/i.test(name(x))?3:0)+
    (boxes[x.b].mesh==='Mesh-Master'?0:boxes[x.b].dhcp===true?1:2)
const canClean=g=>!connected(g)&&boxes.length>1&&g.length&&!settings.read_only&&g.every(x=>!live(x)&&!reserved(x)&&!x.vpn&&!protectedDevice(x)&&x.mac&&macKey(x.mac)===macKey(g[0].mac))
const cleanButton=g=>canClean(g)?btn('cleanup','Mesh bereinigen',g[0].i,'danger'):''
const canDelete=g=>!!g?.length&&!settings.read_only&&!g.some(x=>managed(x)||x.vpn)&&(g.some(x=>!x.compact)||canClean(g))
const deleteButton=r=>canDelete(groups.find(g=>g.includes(r)))?btn('delete','Löschen',r.i,'danger'):''
let acknowledge=false, closeTimer
function resultIcon(ok){
    const path=ok?'M18 32l9 9 19-20':'M21 21l22 22M43 21L21 43'
    return '<svg class="resultIcon" role="img" aria-label="'+(ok?'Erfolg':'Fehler')+'" viewBox="0 0 64 64" width="64" height="64">'+
        '<circle cx="32" cy="32" r="31"/><path d="'+path+'" stroke="currentColor" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'
}
function outcome(ok,title,lines=[]){
    clearTimeout(closeTimer)
    handler=null
    acknowledge=!ok
    overlay.close()
    const detail=lines.map(esc).join('<br>')
    $('#form').innerHTML='<div class="result '+(ok?'success':'failure')+'" role="'+(ok?'status':'alert')+'">'+resultIcon(ok)+'<h2>'+esc(title)+'</h2></div>'+
        (ok?'<div class="recap">'+detail+'</div>':'<details class="summary"><summary>Details anzeigen</summary><div class="recap">'+detail+'</div></details><div class="actions">'+btn('ack','Verstanden','','primary')+'</div>')
    if(!dialog.open)dialog.showModal()
    dialog.scrollTop=0
    if(ok)closeTimer=setTimeout(()=>dialog.close(),1900)
    else $('#form [data-act=ack]').focus()
}
const phases={backup_now:'Sicherung wird erstellt …',backup_toggle:'Sicherung wird eingerichtet …',backup_probe:'Zertifikat wird abgerufen …',startup:'Übersicht wird geladen …',apply:'Änderungen werden übernommen …',preview:'Änderungen werden geprüft …',add:'Box wird verbunden …',status:'Boxen und Geräte werden geladen …',detail:'Gerätedaten werden geprüft …',dns:'DNS wird geprüft …',lock:'Box wird gesperrt …',remove:'Box wird entfernt …'}

async function api(action, data = {}) {
    if(action.startsWith('backup_')||['status','apply','lock','add','remove','forget'].includes(action)){revision++;pendingLive=null}
    $('#phase').textContent=phases[action]||'Daten werden geladen …'
    if(!overlay.open)overlay.showModal()
    if(action==='add'){
        const ticket=Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('')
        const stages=['Verbindung herstellen','Anmeldung prüfen','Geräte einlesen','DNS testen','Boxinformationen abrufen','DHCP prüfen','Mesh-Topologie einlesen','Geräte abgleichen']
        let running=true, pending=false
        let last=-1
        const update=i=>{
            if(i<=last)return;last=i
            $('#phase').textContent=stages[i]+' …'
            $('#meter').value=i+1
            $('#step').textContent='Schritt '+(i+1)+' von '+stages.length
        }
        $('#meter').hidden=false
        update(0)
        const timer=setInterval(async()=>{
            if(pending)return
            pending=true
            try{
                const r=await fetch('./api',{method:'POST',headers:{'Content-Type':'application/json','X-Hive':'1'},body:JSON.stringify({action:'progress',ticket})})
                const j=await r.json()
                if(running&&j.stage>0)update(j.stage)
            }catch{}finally{pending=false}
        },180)
        try{return await send(action,{...data,ticket})}
        finally{running=false;clearInterval(timer);$('#meter').hidden=true;$('#step').textContent='Bitte warten'}
    }
    return send(action,data)
}
async function send(action,data){
    const res = await fetch('./api', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-Hive': '1'
        },
        body: JSON.stringify({
            action,
            ...data
        })
    })
    if (res.status === 403) throw Error('Zugriff gesperrt. Ingress oder lokalen Zugriff prüfen.')
    const j = await res.json()
    if (!res.ok) throw Error(j.error || 'Anfrage fehlgeschlagen.')
    return j
}

async function run(fn) {
    if (busy) return
    busy = true;
    document.body.classList.add('wait');

    try {
        await fn()
    } catch (e) {
        const message=e.message || 'Anfrage fehlgeschlagen.'
        const context=(dialog.open && $('#form h2')?.textContent) || pages[page] || 'HIF!E Manager'
        const reason=message.replace(/^[0-9.]+ · /,'')
        const exportError=/Downloadziel|Exportadresse|Exportpfad|Exportdownload/.test(reason)
        const hint=exportError?'Keine neue Sicherung erstellt. Bestehende Sicherungen bleiben erhalten.':'Bei Änderungen die Ansicht aktualisieren und Zuordnung prüfen.'
        outcome(false,reason,[context+' · '+new Date().toLocaleTimeString('de-DE'),message,hint])
    } finally {
        busy = false;
        document.body.classList.remove('wait');
        overlay.close()
        applyPending()
    }
}

const macKey=value=>value.replace(/[-:. ]/g,'').toUpperCase()
let settings={},runReport
const syncPref='hife.sync.entity.v1'
let chosen='',reportBusy=false
try{chosen=localStorage.getItem(syncPref)||''}catch{}
function haStates(){
    // Read only from the enclosing HA UI. Standalone and isolated frames stay unknown.
    try{
        const hass=window.parent.document.querySelector('home-assistant')?.hass
        return hass?.connected===true?hass.states:null
    }catch{return null}
}
function syncStatus(){
    if(!assistant)return
    const states=haStates(), id=chosen||runReport?.automation
    const state=id&&states?.[id]?.state
    const failed=!!runReport?.error&&id===runReport.automation
    const color=state==='off'?'off':state==='on'?(failed?'error':'on'):'unknown'
    const message={on:'Automation aktiv',off:'Automation deaktiviert',error:'Automation aktiv · letzter Abgleich fehlerhaft',
        unknown:!states?'Status in dieser Ansicht nicht verfügbar':!id?'Automation noch nicht zugeordnet':'Status unbekannt'}[color]
    const button=$('#syncButton')
    if(button){
        button.dataset.state=color
        button.querySelector('small').textContent=message
    }
    const label=$('#automationState')
    if(label){
        label.textContent=message
        label.dataset.state=color
        $('#automationId').textContent=id||'Keine Automation ausgewählt'
        $('#otherSync').hidden=!(id&&runReport?.automation&&id!==runReport.automation)
    }
}
function syncChoice(){
    const states=haStates()
    const ids=Object.keys(states||{}).filter(id=>id.startsWith('automation.')).sort()
    if(chosen&&!ids.includes(chosen))ids.unshift(chosen)
    return '<div class="syncLabel"><strong id="automationState"></strong><small id="automationId"></small></div>'+
        '<label>Automation für die Statusanzeige<select id="syncEntity"><option value="">Automatisch · letzter Blueprint-Lauf</option>'+
        ids.map(id=>'<option value="'+esc(id)+'" '+(chosen===id?'selected':'')+'>'+esc((states?.[id]?.attributes?.friendly_name||id)+' · '+id)+'</option>').join('')+
        '</select></label><small>Auswahl nur für diesen Browser. Sie schaltet keine Automation ein oder aus.</small>'
}
function logDetails(d){
    if(!d)return '<p>Noch kein Auftrag empfangen.</p>'
    let html=d.automation?'<small>'+esc(d.automation)+'</small>':''
    if(d.error)html+='<div class="error">'+esc(d.error)+'</div>'
    html+='<p>'+esc(d.same)+' identisch · '+esc(d.source||'—')+' → '+esc(d.target||'—')+'</p>'
    for(const x of d.changes)html+='<div class="tile">'+esc(x.old)+' → <b>'+esc(x.new)+'</b><small>'+esc(x.ip)+' · '+esc(x.mac)+' · '+esc(x.state)+'</small></div>'
    if(d.skipped.length)html+='<details><summary>Übersprungene Profile</summary>'+d.skipped.map(x=>
        '<div class="tile"><b>'+esc(x.name||'Name nicht erfasst')+'</b>'+
        '<small>'+esc(x.ip||'Ohne IP')+' · '+esc(x.mac||'Ohne MAC')+'</small>'+
        '<small>'+esc(x.reason)+'</small></div>').join('')+'</details>'
    return html
}
function syncPanel(){
    modal('Home Assistant · Namensabgleich',
        '<details class="syncArea" open><summary>Status und Protokoll</summary>'+syncChoice()+
        '<small id="otherSync" hidden>Das letzte Protokoll gehört zu einer anderen Automation.</small><div id="lastSync">'+syncCard()+logDetails(runReport)+'</div></details>'+
        '<details class="syncArea"><summary>Informationen und Einrichtung</summary>'+syncInfo()+'</details>')
    $('#syncEntity').onchange=e=>{
        chosen=e.target.value
        try{localStorage.setItem(syncPref,chosen)}catch{}
        syncStatus()
    }
    syncStatus()
}
async function refreshReport(){
    if(!assistant||reportBusy||document.hidden)return
    reportBusy=true
    try{
        const data=await send('sync_report',{})
        if(runReport?.time!==data.report?.time||!!runReport!==!!data.report){
            runReport=data.report
            const el=$('#lastSync')
            if(el)el.innerHTML=syncCard()+logDetails(runReport)
        }
    }catch{}finally{reportBusy=false;syncStatus()}
}
setInterval(()=>{if(!document.hidden)syncStatus()},3000)
setInterval(refreshReport,30000)
document.addEventListener('visibilitychange',()=>{if(!document.hidden){paintTheme();syncStatus();refreshReport()}})

function syncCard(){
    const d=runReport
    const boxLabel=h=>boxes.find(b=>b.host===h)?.name||h||'—'
    let out='<section class="sync">'
    const enabled=settings.allow_auto_apply&&!settings.read_only
    out+='<div class="line">'+pill(enabled?'Automatisches Schreiben freigegeben':'Automatisches Schreiben gesperrt',enabled?'green':'neutral')+
        (settings.allowed_boxes?pill('IP-Freigabeliste aktiv'):'')+(settings.allowed_directions||settings.fixed_source?pill('Richtung eingeschränkt'):'')+'</div>'
    if(!d)return out+'<p>Unter „Informationen und Einrichtung“ findest du die Blaupause.</p></section>'
    const done=d.changes.filter(x=>x.state==='Bestätigt').length
    const status=d.error?(done?'Teilweise ausgeführt':'Fehler'):d.mode==='preview'?'Vorschau':'Erfolgreich'
    out+='<h3 class="route">'+esc(boxLabel(d.source))+' → '+esc(boxLabel(d.target))+'</h3>'
    out+='<small>Letzter Auftrag · '+esc(d.time?new Date(d.time).toLocaleString('de-DE'):'—')+'</small>'
    out+='<div class="counts">'+[['Geprüft',d.checked??(d.error?'—':d.same+d.changes.length+d.skipped.length)],['Geplant',d.changes.length],['Geändert',done],['Übersprungen',d.skipped.length]].map(([k,v])=>'<div><b>'+esc(v)+'</b><small>'+k+'</small></div>').join('')+'</div>'
    return out+'<div class="bar">'+pill(status,d.error?'amber':d.mode==='preview'?'neutral':'green')+'</div></section>'
}
function syncInfo(){
    const url='https://github.com/ohkaja/hive-network-manager/blob/main/blueprints/automation/hive/hive_namen.yaml'
    return (
        '<p>Der Zeitplan läuft nur, wenn du in Home Assistant eine Automation erstellst und aktivierst. Der Import allein startet keinen Abgleich. Grün bedeutet aktiviert, auch im Vorschaumodus. Rot bedeutet deaktiviert, Orange meldet einen Fehler bei aktiver Automation. Grau bedeutet unbekannt. Die Anzeige liest den Zustand über die eingebettete Home-Assistant-Oberfläche.</p>'+
        '<ol><li>Beide Boxen mit „Auch für Automationen freigeben“ speichern oder unter App-Konfiguration → Zugänge hinterlegen.</li>'+
        '<li>Den aktuellen Blueprint importieren, Automation erstellen und Quell- und Zielbox auswählen. Fehlt die passende Geräte-MAC, stattdessen die IPv4-Adresse eintragen.</li>'+
        '<li>Vorschau ausführen und Protokoll prüfen. Ab dem ersten Lauf meldet der neue Blueprint die Automation automatisch. Alternativ oben manuell auswählen. Zum Schreiben „Automatische Änderungen erlauben“ in der App und „Namen auf der Zielbox ändern“ im Blueprint aktivieren.</li></ol>'+
        '<div class="tile"><b>Zugriff einschränken</b><p>Home Assistant schützt die Oberfläche über Ingress. Die IP-Freigabeliste unter App-Konfiguration begrenzt die erreichbaren FRITZ!Boxen. Ohne Liste sind weitere private Box-Adressen mit passenden Anmeldedaten möglich. Auch erlaubte Richtungen und Nur-Lese-Modus lassen sich festlegen.</p></div>'+
        '<div class="links"><a target="_blank" rel="noopener noreferrer" href="https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url='+encodeURIComponent(url)+'">Blueprint importieren</a>'+
        '<a target="_blank" rel="noopener noreferrer" href="/config/automation/dashboard">Automatisierungen öffnen</a></div>')
}

function load(data) {
    backupConfig=data.backup_config||{}
    settings=data.settings||{}
    runReport=data.sync
    maps=data.maps||{}
    folded.clear()
    if(!maps[view])view=''
    assistant=!!data.assistant;boxes = data.boxes;
    demo = data.demo;
    $('#mode').textContent = demo ? 'DEMO' : ''
    const stamp = new Date(data.captured || Date.now()).toLocaleTimeString('de-DE')
    $('#time').dataset.status = 'Stand ' + stamp
    $('#cache').hidden = !data.cached
    $('#cache').textContent = 'Zwischenspeicher · Stand ' + stamp + (data.refresh ? ' · Live-Abfrage läuft …' : '')
    rows = boxes.flatMap((b, i) => b.rows.map(r => ({
        ...r,
        b: i,
        row: r,
        obs:b.observations?.[r.UID]||{diagnostic:!!r.compact}
    }))).map((r, i) => ({
        ...r,
        i
    }))
    const map = new Map();
    issues = []
    rows.forEach(r => {
        let k = boxes[r.b].repeater_groups?.[r.UID] || macKey(r.mac) || 'unknown' + r.i
        if (!map.has(k)) map.set(k, [])
        map.get(k).push(r)
    })
    groups = [...map.values()]
    for (let g of groups) {
        g.sort((x,y)=>rank(x)-rank(y))
        const core=primary(g)
        const ip=displayIp(g)
        for(const x of g)x.displayIp=ip
        const models=new Map()
        for(const x of g)for(const model of data.models?.[macKey(x.mac)]||[])models.set(model.toLowerCase(),model)
        for(const x of g)x.displayModel=models.size===1?models.values().next().value:''
        let r = g[0]
        if (new Set(core.map(x => name(x).toLowerCase())).size > 1) issues.push([r, 'Abweichende Namen', 'Namen vergleichen und Zielboxen auswählen.', 'diff'])
        if (new Set(core.map(x => x.ip).filter(Boolean)).size > 1) issues.push([r, 'Verschiedene IP-Adressen', 'Gerätedetails und DHCP-Zuordnung vergleichen.', 'ip'])
        for (let x of core) {
            for(const note of boxes[x.b].mac_notes?.[x.UID] || [])issues.push([x,...note])
            if (x.ip && rows.some(y => !y.obs.diagnostic && y.ip === x.ip && macKey(y.mac)!==macKey(x.mac) && !boxes[x.b].mesh_peers?.[x.UID]?.includes(macKey(y.mac)))) issues.push([x, 'IP mehrfach zugeordnet', 'Aktivität und MAC-Adressen vergleichen.', 'ip'])
            if(x.vpn)issues.push([x,'VPN-Profil','Inaktiv bedeutet, dass aktuell keine VPN-Verbindung besteht. Zugang in der FRITZ!Box verwalten.','detail'])
            else if(x.active==='0'&&protectedDevice(x))issues.push([x,'Infrastruktur inaktiv','Mesh-Status prüfen. Ausgemusterte Repeater lassen sich in der Geräteprüfung entfernen.','detail'])
            if (x===r && !activeGroup(g) && !g.some(y=>live(y)||reserved(y)||y.vpn||protectedDevice(y)||y.ip||y.obs.ip)) issues.push([x, 'Inaktives Profil', 'Auch ausgeschaltete Geräte erscheinen hier. Nur dauerhaft entfernte Geräte löschen.', 'delete'])
        }
    }
    if (!boxes.length) page = 0
    render()
}

function badges(b) {
    if (b.locked) return pill('Gesperrt')
    const master=b.mesh==='Mesh-Master'
    const role=b.mesh==='Mesh-Mitglied'?'Mesh-Client':b.mesh==='Unbekannt'?'Mesh unklar':b.mesh
    const meshBadge=pill(role,master?'master':role==='Mesh-Client'?'client':'amber')
    if(b.compact)return meshBadge+(b.dhcp===false&&b.operating_mode==='IP-Client'?pill('IP-Client'):'')
    return meshBadge +
        (b.dhcp===true?pill('DHCP','dhcpRole'):b.dhcp===null?pill('DHCP unklar','amber'):pill(b.operating_mode==='IP-Client'?'IP-Client':'DHCP aus')) +
        (b.dns?.length?'<span title="DNS-Anfrage an diese Box beantwortet">'+pill('DNS','dnsRole')+'</span>':pill('DNS unbestätigt'))
}

const strokes={
    box_info:'M12 22a10 10 0 1 1 0-20a10 10 0 1 1 0 20M12 11v5m0-9v.3',
    backup_download:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',
    login:'M4 16 15 5l4 4L8 20l-5 1z M15 5l2-2a2 2 0 0 1 3 0l1 1a2 2 0 0 1 0 3l-2 2',
    remove:'M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7',
    more:'M5 12h.1M12 12h.1M19 12h.1'
}
function tool(a,label,i){
    label=esc(label)
    return '<button type="button" class="boxTool" data-act="'+a+'" data-id="'+i+'" aria-label="'+label+'" title="'+label+'"'+
        (a==='more'?' aria-expanded="false" aria-controls="more'+i+'"':'')+'><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="'+(a==='more'?3.5:1.8)+'" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+strokes[a==='backup_delete'?'remove':a]+'"/></svg></button>'
}
let backupConfig={}, downloads=[], retryPreview=null
const when=t=>new Date(t*1000).toLocaleString('de-DE')
const ref=b=>({host:b.host,mac:b.mac})
function backupBadge(b){
    const x=b.backup
    if(!x)return ''
    const paused=x.auto&&(b.locked||!backupConfig.ready)
    const label=x.error?'Sicherungsziel prüfen':paused?'Sicherung pausiert':x.auto?'Automatische Sicherung aktiv':'Automatische Sicherung aus'
    return '<span class="pill archive '+(x.error?'failed':x.auto&&!paused?'enabled':'idle')+'" title="'+label+'" role="img" aria-label="'+label+'">'+glyph('shield-check-outline')+'</span>'
}
function backupOptions(){
    const c=backupConfig
    return '<article class="card backupOptions"><h2>Home-Assistant-App-Konfiguration</h2>'+facts([
        ['Speicherort',c.path],['Intervall',c.interval+' Stunden'],['Erstes Ziel',retention(c.keep,c.days)],
        ...(c.smb?[['SMB','/share/'+c.smb+'/HIFE/Backups'],['SMB je Box',retention(c.smb_keep,c.smb_days)]]:[]),
        ['Maximales Alter',c.age+' Stunden'],['Kennwort',c.ready?'Eingerichtet':'Fehlt oder zu kurz']])+
        '<small>Änderungen unter Einstellungen → Apps → HIF!E Manager → Konfiguration → Backupeinstellungen. App danach neu starten.</small></article>'
}
const usage = files => {
    const bytes=(files||[]).reduce((sum,file)=>sum+Number(file.size||0),0)
    return bytes<1048576?Math.ceil(bytes/1024)+' KiB':(bytes/1048576).toLocaleString('de-DE',{maximumFractionDigits:2})+' MiB'
}
const retention=(keep,days)=>keep+' Dateien'+(days?' · '+days+' Tage':'')
const targets=b=>b.backup?.targets||[]
function archiveState(list){
    if(list.some(t=>t.error))return pill('Fehler','failed')
    if(!list.length||list.some(t=>!t.verified))return pill('Ungeprüft')
    if(list.every(t=>t.current))return pill('Aktuell','green')
    return pill(list.some(t=>t.current)?'Teilweise aktuell':'Nicht aktuell','amber')
}
function archiveTarget(t){
    return '<div class="destination">'+esc(t.label)+' '+archiveState([t])+
        '<small>'+t.files.length+(t.files.length===1?' Datei · ':' Dateien · ')+usage(t.files)+(t.current?' · Geprüfte Sicherung vom '+when(t.current):'')+'</small>'+
        (t.error?'<div class="warn">'+esc(t.error)+'</div>':'')+'</div>'
}
function showFiles(b){
    downloads=targets(b).flatMap(target=>target.files.map(e=>({b,e,target}))).sort((x,y)=>y.e.time-x.e.time)
    const all=boxes.flatMap(targets)
    const totals='<b>Diese Box · '+usage(downloads.map(d=>d.e))+'</b>'+targets(b).map(archiveTarget).join('')+
        '<div class="destination"><b>Alle Boxen · '+usage(all.flatMap(t=>t.files))+'</b><small>'+
        targets(b).map(t=>esc(t.label)+' · '+usage(all.filter(x=>x.key===t.key).flatMap(x=>x.files))).join(' / ')+'</small></div>'
    const lines=downloads.map(({e,target},n)=>{
        const date=new Date(e.time*1000), desc=target.label+' · '+e.file
        return '<tr><td title="'+esc(e.file)+'">'+date.toLocaleDateString('de-DE')+'<small>'+date.toLocaleTimeString('de-DE')+'</small></td>'+
            '<td>'+esc(target.label)+'<small>'+usage([e])+'</small></td><td>'+esc(e.firmware||'—')+'</td>'+
            '<td>'+tool('backup_download','Herunterladen · '+desc,n)+tool('backup_delete','Löschen · '+desc,n)+'</td></tr>'
    }).join('')
    modal('Sicherungen · '+(b.name||b.host),totals+(lines?
        '<div class="fileScroll"><table class="backupTable"><thead><tr><th>Datum</th><th>Ziel</th><th>FRITZ!OS</th><th>Aktionen</th></tr></thead><tbody>'+lines+'</tbody></table></div>':
        '<p>Keine Sicherungen verfügbar.</p>'))
}
const backupToggle=(active,i)=>btn('backup_toggle',active?'Sicherung deaktivieren':'Sicherung aktivieren',i,active?'disableBackup':'')
function backupView(){
    downloads=[]
    const c=backupConfig
    return '<div class="bar"><h1>Sicherungen</h1>'+btn('backup_all','Alle sichern','','primary')+'</div>'+
        '<p>'+boxes.filter(b=>b.backup?.auto).length+' von '+boxes.length+' Boxen für Automatik ausgewählt</p>'+
        (boxes.some(b=>!b.backup?.pinned)?'<p>Für die erste Sicherung jeder Box das Zertifikat einzeln bestätigen.</p>':'')+
        '<div class="grid routers">'+boxes.map((b,i)=>{
            const x=b.backup||{}
            const errors=[...new Set([x.error,...targets(b).filter(t=>t.error).map(t=>t.label+' · '+t.error)].filter(Boolean))]
            return '<article class="card archiveCard"><h2><span>'+esc(b.name||b.host)+'</span><span class="archiveBadges">'+backupBadge(b)+archiveState(targets(b))+'</span></h2>'+
                '<small>'+esc(b.host)+' · Automatik '+(x.auto?(b.locked||!c.ready?'pausiert':'aktiv'):'aus')+'</small>'+
                errors.map(e=>'<div class="warn">'+esc(e)+'</div>').join('')+
                '<div class="archiveActions">'+btn('backup_now','Jetzt sichern',i,'primary')+
                backupToggle(x.auto,i)+
                btn('backup_files','Sicherungen anzeigen',i)+btn('backup_cert','Zertifikat anzeigen',i)+'</div></article>'
        }).join('')+'</div>'+backupOptions()
}
async function refreshBackups(){
    const d=await api('backup_list')
    backupConfig=d.config
    for(const b of boxes)b.backup=d.items[b.host]
    if(page===3)$('#time').dataset.backups='Sicherungen · '+new Date().toLocaleTimeString('de-DE')
    render()
}
async function startBackup(b,toggle=false,renew=false,after=null){
    if(!backupConfig.ready)throw Error('Sicherungskennwort in den HA-App-Optionen setzen (mindestens 8 Zeichen).')
    if(toggle&&!b.remembered)throw Error('Bitte über den Stift den Box-Zugang speichern, dann die Sicherung aktivieren.')
    async function perform(pin){
        try{
            b.backup=await api(toggle?'backup_toggle':'backup_now',{...ref(b),enabled:true,pin})
        }catch(e){await refreshBackups();throw e}
        render()
        if(after)return after()
        outcome(true,toggle?'Sicherung erstellt und Automatik aktiviert.':'Sicherung erstellt.',[b.name])
    }
    if(!b.backup?.pinned||renew){
        const {pin}=await api('backup_probe',ref(b))
        modal('TR-064-Zertifikat prüfen','<b>'+esc(b.name)+' · '+esc(b.host)+':49443</b><p>SHA-256-Fingerabdruck mit dem Zertifikat der Box über einen vertrauenswürdigen Zugang vergleichen.</p><code class="finger">'+esc(pin.match(/../g).join(':'))+'</code><label><input type="checkbox" required> Fingerabdruck geprüft. Für künftige Sicherungen speichern.</label>',toggle?'Sichern und aktivieren':'Jetzt sichern',()=>perform(pin))
    }else await perform()
}
async function backupAction(a,i){
    if(a==='backup_all'){
        const results=[]
        let ok=!!boxes.length
        for(const b of boxes){
            try{
                if(!b.backup?.pinned)throw Error('Zuerst einzeln sichern und Zertifikat prüfen.')
                await api('backup_now',ref(b))
                results.push(b.name+' · gesichert')
            }catch(e){ok=false;results.push(b.name+' · '+e.message)}
        }
        await refreshBackups()
        return outcome(ok,ok?'Alle Boxen gesichert.':'Nicht alle Boxen gesichert.',results)
    }
    if(a==='backup_delete'||a==='backup_download'){
        const {b,e,target}=downloads[i],arg={...ref(b),file:e.token,destination:target.key}
        if(a==='backup_delete')return modal('Sicherung löschen?',esc((b.name||b.host)+' · '+target.label+' · '+e.file),'Löschen',async()=>{
            b.backup=await api(a,arg);render();outcome(true,'Sicherung gelöscht.')
        },true)
        const res=await fetch('./api',{method:'POST',headers:{'Content-Type':'application/json','X-Hive':'1'},body:JSON.stringify({action:a,...arg})})
        if(!res.ok||!res.headers.get('content-type')?.includes('octet-stream'))throw Error('Download fehlgeschlagen. Datei prüfen.')
        const el=document.createElement('a')
        el.download=e.file;el.href=URL.createObjectURL(await res.blob());el.click()
        setTimeout(()=>URL.revokeObjectURL(el.href),30000)
        return
    }
    const b=boxes[i]
    if(a==='backup_files')return showFiles(b)
    if(a==='backup_cert'){
        const {pin,match}=await api('backup_probe',ref(b))
        const state=match===null?'Noch kein Zertifikat bestätigt.':match?'Das Zertifikat stimmt mit dem gespeicherten Fingerabdruck überein.':'Das Zertifikat hat sich geändert. Fingerabdruck vor dem Bestätigen prüfen.'
        return modal('TR-064-Zertifikat · '+(b.name||b.host),'<p>'+esc(b.host)+':49443 · SHA-256</p>'+
            '<code class="finger">'+esc(pin.match(/../g).join(':'))+'</code><p>'+state+'</p>'+
            (match===false?btn('backup_renew','Neues Zertifikat prüfen und sichern',i):''))
    }
    if(a==='backup_preview')return startBackup(b,false,false,retryPreview)
    if(a==='backup_toggle'&&b.backup?.auto){
        b.backup=await api(a,{...ref(b),enabled:false});render()
        return outcome(true,'Automatische Sicherung deaktiviert.')
    }
    return startBackup(b,a==='backup_toggle',a==='backup_renew')
}

function boxCard(b,i){
    const online=!b.locked&&!b.error, status=online?'Online':'Offline oder gesperrt'
    const extra=(assistant?backupToggle(b.backup?.auto,i)+btn('backup_now','Jetzt sichern',i)+btn('page','Sicherungen anzeigen',3):'')+(b.locked?'':btn('lock','Sperren',i))+(b.remembered?btn('forget','Zugang löschen',i,'danger'):'')
    const actions='<div class="boxTools">'+tool('box_info','Boxdetails anzeigen',i)+(demo?'':tool('login',b.locked?'Anmelden':'Zugang ändern',i)+tool('remove','Box entfernen',i)+
        (extra?tool('more','Weitere Aktionen',i)+'<div class="boxMenu" id="more'+i+'" hidden>'+extra+'</div>':''))+'</div>'
    return '<article class="card routerCard"><div class="routerTop">'+disc('router-wireless')+'<span class="dot '+(online?'up':'down')+'" role="img" aria-label="'+status+'" title="'+status+'"></span>'+
        '<h2>'+esc(b.name||b.host)+'</h2>'+actions+'</div><div class="boxTitle">'+badges(b)+(b.compact?pill('Reduziertes Profil','neutral'):'')+backupBadge(b)+'</div>'+
        '<div class="routerMeta"><span>'+esc(b.host)+'</span> · <span>'+esc(b.mac)+'</span><small>'+esc([b.model,b.firmware].filter(Boolean).join(' · FRITZ!OS '))+'</small></div>'+
        '</article>'
}
function showBoxInfo(b){
    const online=!b.locked&&!b.error
    const info=online?facts([['Betriebsart',b.operating_mode||'Unbekannt'],['Geräteprofile',String(b.rows.length)],['Reservierungen',String(b.rows.filter(reserved).length)],
        ...(b.dhcp&&b.pool?[['DHCP-Bereich',b.pool]]:[]),['DNS laut TR-064',b.servers||'Unbekannt'],['Mesh-Erkennung',b.mesh_source]]):''
    modal('Boxdetails · '+(b.name||b.host),facts([['IP-Adresse',b.host],['MAC',b.mac],['Modell',b.model],['FRITZ!OS',b.firmware]])+info+
        (demo?'':'<small>'+(b.remembered?'Zugang gespeichert'+(b.paused?' · pausiert':b.shared?' · auch für Automationen':''):'Zugang nicht gespeichert')+'</small>')+
        (!online?'<p>'+esc(b.error||'Bitte anmelden.')+'</p>':'')+(b.warnings||[]).map(x=>'<div class="warn">'+esc(x)+'</div>').join(''))
}
function networkHealth(){
    if(!boxes.length)return ''
    const conflict=issues.some(v=>conflictKinds.includes(v[3]))
    const incomplete=!$('#cache').hidden||!rows.some(x=>!x.obs.diagnostic)||boxes.some(b=>b.locked||b.error||!b.rows.length)
    const content=!conflict&&incomplete?'Prüfung unvollständig':
        '<span class="'+(conflict?'failure':'success')+'">'+resultIcon(!conflict)+'</span>'+(conflict?'Probleme gefunden':'Alles in Ordnung')
    if(conflict)return '<button type="button" class="card health" data-act="problems" aria-label="Probleme gefunden · Betroffene Geräte anzeigen">'+content+glyph('chevron-right')+'</button>'
    return '<div class="card health" role="status">'+content+'</div>'
}
function closeMenus(focus=false){
    for(const button of document.querySelectorAll('.boxTool[aria-expanded=true]')){
        button.setAttribute('aria-expanded','false')
        document.getElementById(button.getAttribute('aria-controls')).hidden=true
        if(focus)button.focus()
    }
}
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeMenus(true)})
document.addEventListener('focusin',e=>{if(!e.target.closest('.boxTools'))closeMenus()})

function render() {
    $('#time').textContent=(page===3 && $('#time').dataset.backups)||$('#time').dataset.status
    // Keep page IDs stable for shortcuts and the standalone build.
    const order=assistant?[0,1,3,2]:[0,1,2]
    $('nav').innerHTML=order.map(i=>
        '<button type="button" data-act="page" data-id="'+i+'"'+
        (page===i?' class="on" aria-current="page"':'')+'>'+
        icon(i)+['Boxen','Netzwerk','Mesh','Sicherungen'][i]+'</button>'
    ).join('')
    if(page===3){$('#content').innerHTML=backupView();return}
    const online = boxes.filter(b => !b.locked),
        dhcp = online.filter(b => b.dhcp === true)
    const devices=groups.filter(g=>!secondaryOnly(g))
    const top = [online.filter(b=>!b.error).length+' von '+boxes.length+' online',devices.length+' Geräte · '+devices.filter(activeGroup).length+' aktiv', 'Verbindungen laut FRITZ!Box. Gestrichelte Linien markieren unsichere LAN-Pfade.'][page]
    let s = '<div class="bar"><h1>' + ['FRITZ!Boxen','Geräte','Mesh-Übersicht'][page] + '</h1>' + (page === 0 && !demo ? btn('add', '＋ Box / Repeater', '', 'primary') : page === 1 && dhcp.length && !settings.read_only ? btn('new', '＋ Reservierung', '', 'primary') : '') + '</div><p>' + top + '</p>'
    if (online.length !== boxes.length && page) s += '<div class="warn">Nicht alle Boxen sind verbunden. Ergebnisse unvollständig.</div>'
    if(settings.read_only)s+='<div class="warn">Nur-Lese-Modus aktiv · Änderungen an FRITZ!Boxen sind gesperrt.</div>'
    if(page===2){showMap(s);return}
    if (page === 0) {
        if(!assistant&&!demo)s+=btn('settings','Sicherungsabfrage')
        s+=networkHealth()
        if(assistant)s+='<button type="button" id="syncButton" class="card statusRow" data-act="sync"><span class="disc"><svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 10a9 9 0 0 1 15-5l3 3m0-6v6h-6m6 6a9 9 0 0 1-15 5l-3-3m0 6v-6h6"/></svg></span><span>Namensabgleich<small></small></span>'+glyph('chevron-right')+'</button>'
        if (!boxes.length) s += '<div class="card"><h2>Erste Box einrichten</h2><p>Lokale IPv4-Adresse und FRITZ!Box-Benutzer eingeben. Für die Rollenerkennung den Zugriff für Anwendungen über TR-064 aktivieren.</p>Ohne gespeicherten Zugang nach jedem Neustart erneut anmelden.</div>'
        s += '<div class="grid routers">'+boxes.map(boxCard).join('')+'</div>'
        if(online.length){
            const status=(id,key,title,desc)=>'<button class="statusRow" data-act="page" data-id="'+id+'">'+disc(key)+'<span>'+esc(title)+'<small>'+esc(desc)+'</small></span>'+glyph('chevron-right')+'</button>'
            s+='<h2>Netzwerkstatus</h2><article class="card overview">'+status(1,'devices',devices.filter(activeGroup).length+' Geräte aktiv',devices.filter(g=>!activeGroup(g)).length+' inaktive Profile')+
            (assistant?status(3,'backup-restore','Sicherungen',backupConfig.smb?backupConfig.primary+' und SMB · '+backupConfig.smb:backupConfig.path||'Speicher und Automatik'):'')+'</article>'
        }
    } else {
        if(groups.some(g=>g.some(x=>returnsFor(x).length)))s+='<div class="warn" role="status">Die Boxen melden zuvor entfernte MAC-Adressen. Der Filter „Wieder erkannt“ zeigt die betroffenen Geräte.</div>'
        const stats='<div class="stats">'+labels.map((t,i)=>'<button data-act="stat" data-id="'+i+'"><b>0</b><small>'+t+'</small></button>').join('')+'</div>'
        if (page === 1 && !dhcp.length) s += '<div class="warn">Kein bestätigter DHCP-Server. TR-064 und Box-Anmeldung prüfen.</div>'
        if (page === 1 && dhcp.length > 1) s += '<div class="warn">Mehrere DHCP-Server aktiv. Prüfe, ob sie getrennte Netze versorgen.</div>'
        s += '<div class="tools">'+(page===1?'<select id="boxFilter" aria-label="Box filtern"><option value="">Alle Boxen ('+online.length+')</option>'+boxes.map((b,i)=>b.locked?'':'<option value="'+i+'">'+esc(b.name)+'</option>').join('')+'</select>':'')+'<input type="search" id="search" placeholder="Name, IP oder MAC suchen" value="' + esc(term) + '">' + '</div>'+stats+'<div id="list"></div>'
    }
    $('#content').innerHTML = s
    if(!page)syncStatus()
    if (page) {
        $('#search').oninput = e => {
            term = e.target.value;
            list()
        };
        if($('#boxFilter'))$('#boxFilter').onchange=list
        list()
    }
}

const returnsFor=x=>boxes[x.b].returns?.[x.UID]||[]
function returnText(x,event){
    const link=event.alias?'Treffer in MAC-Liste':event.uid===x.UID?'Gleiche Profil-ID erneut sichtbar':'Neue Profil-ID'
    return boxes[x.b].name+' · '+link+' · '+event.mac+' · '+event.uid+' → '+x.UID
}
function list() {
    const ok = r => [r.vpn?'VPN':'',r.displayModel,r.displayIp,r.name, r.friendly_name, r.ip, r.mac, r.maclist, boxes[r.b].name].join(' ').toLowerCase().includes(term.trim().toLowerCase())
    let head = [],
        body = []
    const info = r => '<small class="mono deviceAddresses">' +
        [r.displayIp,r.mac].filter(Boolean).map(v=>'<span>'+esc(v)+'</span>').join(' • ') + '</small>'
    function deviceLabel(x,lease,vpn=x.vpn){
        const label=name(x)
        const model=x.displayModel
        const title=esc(label)+(model&&!label.toLowerCase().includes(model.toLowerCase())
            ? ' <small class="deviceModel">('+esc(model)+')</small>' : '')
        if(!lease&&!vpn)return title
        return '<span class="deviceLabel"><span>'+title+'</span>'+(vpn?pill('VPN','vpnProfile'):'')+(lease?btn('dhcp','DHCP',x.i,'pill lease'):'')+'</span>'
    }
    function addRow(r,on,act,cells,trash=false,lease=false,vpn=false){
        const label=on?'Aktiv':'Inaktiv'
        const status='<span class="dot" role="img" aria-label="'+label+'" title="'+label+'"></span>'
        const labelTrash='Löschung der Geräteprofile prüfen'
        const remove=trash&&!settings.read_only?'<button type="button" class="trash" data-act="delete" data-id="'+r.i+'" title="'+labelTrash+'" aria-label="'+labelTrash+'"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/></svg></button>':''
        body.push('<tr tabindex="0" data-id="'+r.i+'" data-act="'+act+'" class="'+(on?'online':'offline')+'">'+
            cells.map((v,j)=>'<td data-label="'+esc(head[j])+'">'+(j===0?disc(deviceIcon(name(r)))+'<strong class="mobileName">'+deviceLabel(r,lease,vpn)+'</strong>':'')+v+'</td>').join('')+'<td class="state">'+status+'</td>'+'<td class="bin">'+remove+'</td>'+'</tr>')
    }
    if (page===1) {
        const columns=boxes.map((b,i)=>i).filter(i=>rows.some(x=>x.b===i&&!x.obs.diagnostic))
        head=['IP • MAC',...columns.map(i=>boxes[i].name),'Status','']
        const selected=$('#boxFilter').value
        const counts=filters.map(()=>0)
        const entries=groups.map(g=>({g,visible:selected===''?g:g.filter(x=>x.b===Number(selected))}))
            .filter(({g,visible})=>visible.length&&g.some(ok))
            .sort(({g:[a]},{g:[b]})=>byName.compare(name(a),name(b))||byName.compare(a.mac,b.mac))
        for(const {g} of entries){
            const r=g[0], on=activeGroup(g)
            const flags=new Set(secondaryOnly(g)?[]:['',on?'on':'off'])
            if(onlyRepeaters(g))flags.add('repeatOnly')
            if(secondaryOnly(g)&&(selected!==''||term.trim()))flags.add('')
            for(const [x,,,kind] of issues)if(g.includes(x))flags.add(kind)
            if(conflictKinds.some(kind=>flags.has(kind)))flags.add('problems')
            if(g.some(x=>x.vpn))flags.add("vpn")
            if(g.some(x=>returnsFor(x).length))flags.add('returned')
            if(g.some(reserved))flags.add("dhcp")
            filters.forEach((f,i)=>{if(flags.has(f))counts[i]++})
            if(!flags.has(filter))continue
            const tags=conflictKinds.map((key,i)=>flags.has(key)?pill(['Name','IP','MAC'][i],i?'conflict':'amber'):'').join(' ')
            const hint=flags.has('alias')&&!flags.has('mac')?pill('MAC-Hinweis','neutral'):''
            const seen=g.some(x=>returnsFor(x).length)?pill('Wieder erkannt','amber'):''
            addRow(r,on,'edit',[(onlyRepeaters(g)?'<span class="desktopOnly">'+deviceLabel(r,false)+'</span>':'')+info(r)+seen+tags+hint,...columns.map(i=>g.filter(x=>x.b===i&&!x.obs.diagnostic).map(x=>deviceLabel(x,reserved(x))+(r.displayIp!==x.ip&&x.ip?'<small>'+esc(x.ip)+'</small>':'')).join('<br>')||'—')],canDelete(g),flags.has('dhcp'),g.some(x=>x.vpn))
        }
        document.querySelectorAll('.stats button').forEach((el,i)=>{
            el.setAttribute('aria-pressed',String(filter===filters[i]))
            el.querySelector('b').textContent=counts[i]
            el.hidden=[...conflictKinds,'problems','vpn','returned','repeatOnly'].includes(filters[i]) && !counts[i] && filter!==filters[i]
        })
    }
    $('#list').className='network'
    $('#list').innerHTML=(filter==='repeatOnly'?'<p>Nur auf Repeatern bekannte Geräte. Ein grauer Punkt bedeutet, dass keine aktuelle Verbindung bestätigt ist.</p>':'')+(body.length?'<div class="sheet"><table><thead><tr>'+head.map(t=>'<th>'+esc(t)+'</th>').join('')+'</tr></thead><tbody>'+body.join('')+'</tbody></table></div><small>'+body.length+' Einträge</small>':'<div class="card">Keine passenden Einträge.</div>')
}

function findings(group){
    const hits=issues.filter(v=>group.includes(v[0]))
    for(const x of group)for(const e of returnsFor(x))
        hits.unshift([x,'Wieder erkannt',returnText(x,e)+' · Löschung bestätigt am '+when(e.at/1000)+' · WLAN-Verweis vorher: '+(e.wlan||'—'),'alias'])
    if (group.some(x=>/repeater|(?:^|-)rpt-?\d/i.test(name(x))) && !hits.some(v=>v[3]==='mesh'))
        hits.push([group[0],'WLAN-Repeater','Je nach Verbindung können Boxen die MAC der 2,4- oder 5-GHz-Schnittstelle melden. Bei unklarer Zuordnung die Mesh-Details vergleichen.','mesh'])
    return hits.map(([x,title,tip,kind])=>'<div class="finding'+(['alias','mesh'].includes(kind)?' neutral':'')+'"><b>'+esc(title)+'</b><small>'+esc(boxes[x.b].name)+'</small>'+esc(tip)+'</div>').join('')
}
function facts(pairs){
    return '<dl class="facts">'+pairs.map(([k,v])=>'<dt>'+esc(k)+'</dt><dd>'+esc(v||'—')+'</dd>').join('')+'</dl>'
}

function modal(title, html, submit, fn, destructive=false) {
    clearTimeout(closeTimer)
    acknowledge=false
    handler = fn
    const closeIcon='<button type="button" class="modalClose" data-act="close" aria-label="Schließen" title="Schließen"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg></button>'
    const heading='<div class="modalHeading"><h2>'+esc(title)+'</h2>'+closeIcon+'</div>'
    $('#form').innerHTML = heading + html + '<div id="error" role="alert"></div><div class="actions">' + btn('close', submit ? 'Abbrechen' : 'Schließen') + (submit ? '<button type="submit" class="'+(destructive?'danger':'primary')+'">' + esc(submit) + '</button>' : '') + '</div>'
    if (!dialog.open) dialog.showModal()
    dialog.scrollTop = 0
}

function field(label, key, v = '', type = 'text') {
    return '<label>' + label + '<input autocomplete="off" type="' + type + '" name="' + key + '" value="' + esc(v) + '" required></label>'
}
const tile = (r) => '<div class="tile"><b>' + esc(boxes[r.b].name) + ' · ' + esc(name(r)) + '</b><small>' + esc(r.ip) + ' · ' + esc(r.mac) + ' · ' + esc(r.UID) + '</small></div>'
async function reload(action = 'status', arg = {}) {
    const data = await api(action, arg)
    load(data)
    const errors=boxes.filter(b=>b.error).map(b=>b.host+' · '+b.error)
    if(errors.length)return outcome(false,'Mindestens eine Box konnte nicht geladen werden.',errors)
    if(assistant&&action==='add'&&arg.isNew&&!boxes.find(x=>x.host===arg.host)?.compact){
        const b=boxes.find(x=>x.host===arg.host)
        const hint=!backupConfig.ready?'Zuerst ein Sicherungskennwort in der HA-App-Konfiguration setzen.':!b.remembered?'Zuerst den Box-Zugang speichern.':''
        return modal('Automatische Sicherung aktivieren?', '<p>'+esc(b.name)+' wurde verbunden.</p><p>'+esc(hint||'Jetzt eine erste Sicherung erstellen und danach alle '+backupConfig.interval+' Stunden automatisch sichern?')+'</p>',hint?null:'Aktivieren',()=>startBackup(b,true))
    }
    if(action!=='status')outcome(true,({add:'Box verbunden',lock:'Box gesperrt',forget:'Gespeicherter Zugang gelöscht',remove:'Box entfernt'})[action])
}
let followTimers=[]
function followDeletion(){
    followTimers.forEach(clearTimeout)
    followTimers=[15000,60000].map(delay=>setTimeout(async()=>{
        const id=revision
        try{
            const fresh=await send('status',{})
            if(id!==revision)return
            pendingLive=fresh
            applyPending()
        }catch{
            if(id!==revision)return
            $('#cache').hidden=false
            $('#cache').textContent='Löschkontrolle fehlgeschlagen. Bitte aktualisieren.'
        }
    },delay))
}
async function preview(op, items, value = '') {
    const res = await api('preview', {
        op,
        with_dhcp:op==='delete'&&items.some(reserved),
        mac: items[0].mac.toUpperCase(),
        value,
        targets: items.map(r => ({
            box: boxes[r.b].host,
            uid: r.UID,
            row: r.row
        }))
    })
    const cleaning=op==='cleanup', removing=cleaning||op==='delete'
    const planned=res.preview.filter(p=>p.method!=='SKIP')
    let text = res.preview.map((p, i) => p.method==='SKIP'
        ? '<div class="tile">'+pill('Ausgelassen','amber')+' '+esc(boxes.find(b=>b.host===p.box).name)+'<small>'+esc(p.reason)+'</small></div>'
        : tile(items.find(x=>boxes[x.b].host===p.box)||items[i]) + '<b>' + esc(({
        name: 'Neuer Name · ' + value,
        reserve: 'Reservieren · ' + value,
        release: 'Reservierung aufheben',
        delete: 'Profil löschen · '+(live(p.before)?'aktiv':'inaktiv')
    })[op]) + '</b><small>IPv4 im Profil · ' + esc(p.ipv4.join(', ') || '—') + '</small>').join('')
    text += '<div class="warn">Änderung an ' + planned.length + ' Box(en). Unterbrechung möglich. ' + (op === 'delete' ? 'Alle zugehörigen Geräteeinstellungen gehen verloren. Gelöschte Profile lassen sich nicht automatisch zurückholen. Neuerkennung ungewiss.' : op === 'reserve' ? 'Andere statische Geräte können unsichtbar sein. Zieladresse selbst prüfen. Die neue IP wird gegebenenfalls erst beim nächsten DHCP-Bezug aktiv.' : '') + '</div>'
    if(cleaning){
        const count=res.preview.filter(p=>p.method==='DELETE').length
        text='<p>'+esc(items[0].mac)+' · '+boxes.length+' verwaltete Geräte geprüft</p>'+
            res.preview.map(p=>{
                const b=boxes.find(x=>x.host===p.box)
                const sources=b.wlan_sources?.[macKey(p.before.mac)]
                return '<div class="tile"><b>'+esc(b.name)+(p.master?' · Mesh-Master':'')+'</b>'+
                    '<small>'+esc([p.before.name,p.before.UID,p.before.ip].filter(Boolean).join(' · '))+'</small>'+
                    (sources?.length?'<small>WLAN-Quelle laut Mesh · '+esc(sources.join(', '))+'</small>':'')+
                    (p.reason?pill('Ausgelassen','amber')+' '+esc(p.reason):pill('Löschen','neutral')+
                    '<small>'+esc([p.links.wlan_UIDs?'WLAN-Verweis '+p.links.wlan_UIDs:'',p.links.mesh_UIDs?'Mesh-ID '+p.links.mesh_UIDs:''].filter(Boolean).join(' · ')||'Lokales Profil')+'</small>')+'</div>'
            }).join('')
        const absent=boxes.filter(b=>!res.preview.some(p=>p.box===b.host))
        if(absent.length)text+='<small>Kein Profil · '+esc(absent.map(b=>b.name).join(', '))+'</small>'
        if(!count)return modal('Kein Profil löschbar',text)
        text+='<div class="warn">'+count+' inaktive Profile samt Geräteeinstellungen in dieser Reihenfolge löschen? Nur eingebundene Boxen werden geprüft. Keine automatische Rücknahme. WLAN-Einträge können erhalten bleiben und Profile erneut erscheinen.</div>'
    }
    if(res.preview.some(p=>p.method==='POST'))text+='<div class="warn"><b>Neues Profil auf der DHCP-Box · experimentell</b><p>FRITZ!OS kann die Anlage ablehnen. Bei unklarer Antwort die Geräteliste prüfen. Es erfolgt kein zweiter Schreibversuch.</p></div>'
    const leases=res.preview.filter(p=>p.reservation)
    if(op==='delete'){
        text+=planned.length<res.preview.length
            ? '<p>Ausgelassene Profile bleiben erhalten und können das Gerät erneut melden.</p>'
            : '<p>Die Löschung gilt für alle angezeigten Boxen, unabhängig vom Tabellenfilter.</p>'
        if(leases.length){
            text+='<div class="warn"><b>DHCP-Reservierung wird ebenfalls gelöscht</b>'+
                leases.map(p=>'<p>'+esc(boxes.find(b=>b.host===p.box).name)+' · '+esc(p.reservation)+'</p>').join('')+
                'Bei Fehlern versucht die App, die Reservierung am unveränderten Profil wiederherzustellen.</div>'
        }
        if(items.some(live))text+='<div class="warn">Aktive Geräte können kurzzeitig ausfallen und mit neuer Profil-ID wieder erscheinen.</div>'
        for(const p of res.preview)if(p.repeater)text+='<div class="warn">'+esc(p.box)+' · Repeater kann die Mesh-Kopplung verlieren. MAC-Liste '+esc(p.before.maclist||p.before.mac)+'</div>'
    }
    if(res.preview.some(p=>p.repeater && live(p.before)))text+='<label><input type="checkbox" name="mesh_confirm" required> Aktiven Repeater entfernen. Mesh-Kopplung und Verbindungen können ausfallen.</label>'
    if(assistant){
        retryPreview=()=>preview(op,items,value)
        for(const [h,t] of Object.entries(res.backups)){
            const i=boxes.findIndex(b=>b.host===h)
            text+='<div class="tile"><b>'+esc(boxes[i].name)+'</b><p><span class="backupDot '+(t?'valid':'')+'"></span> '+
                (t?'Aktuelle Sicherung vom '+when(t)+' vorhanden.':'Keine aktuelle Sicherung vorhanden. Einstellungen können verloren gehen.')+'</p>'+
                (t?'':btn('backup_preview','Jetzt sichern',i)+'<label><input type="checkbox" name="waived" value="'+esc(h)+'" required> Ohne aktuelle Sicherung fortfahren.</label>')+'</div>'
        }
        if(op==='reserve')text+='<label><input type="checkbox" required> IP-Verfügbarkeit bestätigt</label>'
    }else text+=confirmBackup()?'<label><input type="checkbox" required> Ziel und Sicherung geprüft'+(op==='reserve'?', IP-Verfügbarkeit bestätigt':'')+'</label>':'<div class="warn">Sicherungsabfrage deaktiviert. Eine aktuelle Sicherung wird vorausgesetzt.</div>'
    modal(cleaning?'Mesh bereinigen':'Änderung bestätigen', text, demo ? 'Simulieren' : removing?'Löschen':'Jetzt ausführen', async f => {
        let data
        try{
            data=await api('apply',{token:res.token,waived:f.getAll('waived'),mesh_confirm:f.has('mesh_confirm')})
        } catch(e) {
            outcome(false,'Ausführung nicht bestätigt.',[e.message,'Vor einem weiteren Versuch den Zustand aktualisieren.'])
            return
        }
        if(removing&&data.completed)followDeletion()
        let returned=false
        const lines=data.messages.slice()
        let ok=data.ok===true
        let title=ok?(removing?'Profil entfernt · Nachprüfung läuft':'Änderung bestätigt'):data.completed?'Teilweise ausgeführt ('+data.completed+' von '+data.total+')':'Ausführung nicht bestätigt'
        if(ok&&op==='delete'&&planned.length<res.preview.length)
            title=planned.length+' Profil(e) entfernt · '+(res.preview.length-planned.length)+' ausgelassen'
        try{
            const fresh=await send('status',{})
            load(fresh)
            for(const b of boxes){
                if(b.error){ok=false;lines.push(b.host+' · '+b.error)}
                if(removing&&res.preview.some(p=>p.box===b.host)&&b.locked){
                    ok=false
                    lines.push(b.host+' · Box gesperrt. Kontrolle unvollständig.')
                }
                if(removing&&b.rows.some(x=>res.preview.some(p=>p.method!=='SKIP'&&p.box===b.host&&p.before.UID===x.UID))){
                    ok=false
                    lines.push(b.host+' · Alte Profil-ID noch vorhanden. Zustand prüfen.')
                }
            }
            if(removing)for(const x of rows)for(const event of returnsFor(x)){
                if(res.preview.some(p=>p.box===boxes[x.b].host&&p.before.UID===event.uid&&p.before.mac.toUpperCase()===event.mac)){
                    returned=true
                    lines.push(returnText(x,event))
                }
            }
        }catch(e){ok=false;lines.push('Aktualisierung fehlgeschlagen. '+e.message)}
        if(cleaning&&!data.ok&&data.completed)title='Mesh teilweise bereinigt ('+data.completed+' von '+data.total+')'
        if(!ok&&data.ok)title='Änderung angenommen, Kontrolle unvollständig'
        if(returned&&ok){ok=false;title='Profil entfernt, MAC wieder erkannt'}
        outcome(ok,(demo?'Simulation · ':'')+title,lines)
    }, removing||op==='release')
}
const dhcpServers=()=>boxes.map((b,j)=>j).filter(j=>!boxes[j].locked&&!boxes[j].error&&boxes[j].dhcp===true)
const reservableDevice=x=>!x.vpn&&!managed(x)&&!protectedDevice(x)&&/^[A-F0-9]{12}$/.test(macKey(x.mac))
function reservationForm(server,source){
    if(!dhcpServers().includes(server))throw Error('Kein bestätigter DHCP-Server.')
    const valid=rows.filter(x=>x.b===server&&x.static_dhcp==='0'&&reservableDevice(x))
    const selection=source?'<b>'+esc(name(source))+'</b><small>'+esc(source.mac)+'</small>':
        '<label>Gerät<select name="device"><option value="">MAC-Adresse eingeben</option>'+
        valid.map(x=>'<option value="'+x.i+'">'+esc(name(x)+' · '+(x.ip||'Ohne IP')+' · '+x.mac)+'</option>').join('')+
        '</select></label>'+field('MAC-Adresse','mac')
    const release=source&&reserved(source)&&source.b===server
    modal('DHCP-Reservierung auf '+boxes[server].name,selection+
        field('Gewünschte IPv4-Adresse','value',source?.ip||'')+
        '<small>Auch für Offline-Geräte. Die Zuweisung erfolgt beim nächsten DHCP-Bezug. Eine statische IP am Gerät bleibt unverändert.</small>'+
        (release?'<div class="line">'+btn('release','Reservierung aufheben',source.i,'danger')+'</div>':''),'Vorschau',f=>{
        const raw=(source?.mac||f.get('mac')).trim().toUpperCase()
        if(!/^(?:[0-9A-F]{12}|(?:[0-9A-F]{2}[:-]){5}[0-9A-F]{2})$/.test(raw))throw Error('MAC-Adresse im Format AA:BB:CC:DD:EE:FF eingeben.')
        const mac=macKey(raw).match(/../g).join(':')
        const hits=rows.filter(x=>x.b===server&&[x.mac,...x.maclist.split(',')].some(m=>macKey(m)===macKey(mac)))
        if(hits.length>1||hits.some(x=>x.mac.toUpperCase()!==mac||!reservableDevice(x)))throw Error('Mehrdeutige oder geschützte MAC-Adresse.')
        if(hits.some(reserved)&&!release)throw Error('Reservierung vorhanden. Zum Ändern das Geräteprofil öffnen.')
        const target=hits[0]||{b:server,UID:'',mac,ip:'',name:source?name(source):'Neues Profil',row:null}
        return preview('reserve',[target],f.get('value').trim())
    })
    if(!source){
        const mac=$('#form [name=mac]')
        mac.placeholder='AA:BB:CC:DD:EE:FF'
        $('#form [name=device]').onchange=e=>{
            const x=e.target.value?rows[Number(e.target.value)]:null
            mac.readOnly=!!x
            mac.value=x?.mac||''
            $('#form [name=value]').value=x?.ip||''
        }
    }
}

async function renderLeases(group, panel){
    const hits=group.filter(x=>reserved(x)||boxes[x.b].dhcp===true)
    const servers=dhcpServers()
    if(!hits.length){
        panel.innerHTML='<p>'+(servers.length?'Auf der DHCP-Box fehlt das Geräteprofil.':'Kein bestätigter DHCP-Server verbunden.')+'</p>'
        if(servers.length&&!settings.read_only&&group.every(reservableDevice)&&new Set(group.map(x=>macKey(x.mac))).size===1)
            panel.insertAdjacentHTML('beforeend',btn('reserve-mac','Reservierung erstellen',group[0].i,'primary'))
    }
    for(const x of hits){
        const b=boxes[x.b], active=reserved(x)
        const article=document.createElement('article')
        article.className='check'
        article.innerHTML='<h3>DHCP-Reservierung auf '+esc(b.name)+'</h3>'+facts([['Aktuelle IP',x.ip||'—'],['MAC',x.mac],['Reservierung',active?'Ja':'Nein']])
        panel.append(article)
        let allowed=b.dhcp===true&&!managed(x)&&!protectedDevice(x)&&!settings.read_only&&!x.vpn&&(x.ip||!active)&&['0','1'].includes(x.static_dhcp)
        if(active){
            const note=document.createElement('p')
            note.textContent='IPv4-Zuordnung wird geprüft …'
            article.append(note)
            try{
                const d=await send('detail',{host:b.host,row:x.row})
                const unique=d.ipv4.length===1&&d.ipv4[0]===x.ip
                note.textContent=unique?'IPv4 im reservierten Profil · '+x.ip:'Reservierte IP unklar. IPv4 im Profil · '+(d.ipv4.join(', ')||'—')
                allowed=allowed&&unique
            }catch{allowed=false;note.textContent='Profilprüfung fehlgeschlagen. Bitte aktualisieren.'}
        }
        article.insertAdjacentHTML('beforeend',allowed?'<div class="bar">'+btn('reserve',active?'IP ändern':'Reservierung erstellen',x.i,'primary')+(active?btn('release','Reservierung aufheben',x.i,'danger'):'')+'</div>':'<small>Bearbeitung gesperrt. Profil, DHCP-Rolle und Schreibzugriff prüfen.</small>')
    }
}
async function action(a, i) {
    if(settings.read_only && a==='reserve')a='detail'
    if(a==='ack'){acknowledge=false;dialog.close();return}
    if(a.startsWith('map-'))return mapAction(a,i)
    if(a==='sync'){
        syncPanel()
        void refreshReport()
        return
    }
    if(a.startsWith('backup_'))return backupAction(a,i)
    if(a==='box_info')return showBoxInfo(boxes[i])
    if(a==='settings'&&!assistant){
        modal('Einstellungen','<label><input type="checkbox" name="confirm" '+(confirmBackup()?'checked':'')+'> Ziel und Sicherung vor jeder Änderung bestätigen</label><div class="warn">Bei deaktivierter Abfrage wird eine vorhandene Sicherung vorausgesetzt. Vorschau und technische Prüfungen bleiben aktiv.</div><small>Gilt für alle Boxen in diesem Browser.</small>','Speichern',f=>{
            localStorage.setItem(pref,f.has('confirm')?'on':'off')
            outcome(true,confirmBackup()?'Sicherungsabfrage aktiviert.':'Sicherungsabfrage deaktiviert. Eine aktuelle Sicherung wird vorausgesetzt.')
        })
        return
    }
    if(a==='stat'){filter=filters[i];list();return}

    let b = boxes[i],
        r = rows[i]
    if (a === 'close') {
        dialog.close();
        return
    }
    if (a === 'page' || a === 'problems') {
        expanded=false;page = a==='problems'?1:i;
        term = '';
        filter = a==='problems'?'problems':'';
        if(page===3)await refreshBackups();else render();
        window.scrollTo(0,0)
        return
    }
    if (a === 'refresh') {
        if(page===3){await refreshBackups();return}
        const host=boxes[$('#boxFilter')?.value]?.host
        await reload()
        if(host && $('#boxFilter')){
            const index=boxes.findIndex(x=>x.host===host&&!x.locked)
            if(index>=0){$('#boxFilter').value=String(index);list()}
        }
        return
    }
    if (a === 'add' || a === 'login') {
        let existing = a === 'login' ? b : null
        const options='<label><input type="checkbox" name="remember" '+(existing?.remembered?'checked':'')+'> Zugang speichern und nach Neustart anmelden</label>'+
            '<small>Verschlüsselt mit lokalem Schlüssel. Wer auf die App-Daten samt Schlüssel oder ein vollständiges Backup zugreift, kann das Kennwort lesen. Sperren pausiert die Anmeldung.</small>'+
            (assistant?'<label><input type="checkbox" name="shared" '+(existing?.shared?'checked':'')+'> Auch für Automationen freigeben</label>':'')
        modal('Box oder Repeater verbinden', (existing ? '<p>' + esc(b.host) + '</p>' : field('Lokale IPv4-Adresse', 'host')) + field('Benutzer (bei reiner Kennwortanmeldung leer lassen)', 'user', existing?.user).replace(' required>', '>') + field('Kennwort', 'password', '', 'password') + options + '<small>Nur im vertrauenswürdigen LAN verwenden. Die Verbindung nutzt HTTP. Für ältere Repeater wird bei Bedarf die ältere FRITZ!OS-Anmeldung verwendet. Alle Nutzer dieser App teilen freigeschaltete Boxen bis zum Sperren oder Neustart.</small>', 'Verbindung prüfen', f => reload('add', {
            host: existing?.host || f.get('host').trim(), isNew:!existing,
            user: f.get('user'),
            password: f.get('password'), remember:f.has('remember'),shared:f.has('shared')
        }));
        const remember=$('[name=remember]'), shared=$('[name=shared]')
        if(shared){
            remember.onchange=()=>{shared.disabled=!remember.checked;if(shared.disabled)shared.checked=false}
            remember.onchange()
        }
        return
    }
    if(a==='forget'){
        modal('Zugang löschen','<p>Gespeicherten Zugang für '+esc(b.name)+' entfernen und Box sperren? Separate HA-App-Zugänge bleiben bestehen.</p>','Zugang löschen',()=>reload(a,{host:b.host}),true)
        return
    }
    if (a === 'lock') return reload(a, {
        host: b.host
    })
    if (a === 'remove') {
        modal('Box entfernen', '<p>' + esc(b.name) + ' aus der Verwaltung entfernen? Die FRITZ!Box bleibt unverändert.</p>', 'Entfernen', () => reload(a, {
            host: b.host
        }),true);
        return
    }
    if (a === 'edit' && (r.vpn||onlyRepeaters(groups.find(g=>g.includes(r)))))return action('detail',i)
    if (a === 'edit' || a === 'dhcp') {
        const g = groups.find(g => g.includes(r))
        const editable=primary(g)
        const locked=!editable.length||g.some(protectedDevice)||settings.read_only
        const joined=new Set(g.map(x=>macKey(x.mac))).size>1
        const caption=joined?'<div class="finding neutral">Mehrere Schnittstellen desselben Mesh-Geräts erkannt.</div>':''
        const names=editable.map((x,j)=>'<label class="choice"><input type="radio" name="source" value="'+x.i+'" '+(j===0?'checked':'')+'><span>'+esc(name(x))+'<small>'+esc(boxes[x.b].name)+' · '+esc(x.ip)+'</small></span></label>').join('')
        const targets=editable.map(x=>'<label class="choice"><input type="checkbox" name="target" value="'+x.i+'" '+(editable.length===1?'checked':'')+'>'+esc(boxes[x.b].name)+'</label>').join('')
        const naming=locked?caption+editable.map(tile).join('')+'<p>'+(editable.length?'Namensänderung gesperrt.':'Nur Repeaterprofile vorhanden. Lokale Daten unter „Prüfen“.')+'</p>':
            '<h3>Welchen Namen übernehmen?</h3>'+names+'<label class="choice"><input type="radio" name="source" value="manual">Eigener Name</label>'+field('Neuer Name','value',name(g[0]))+'<h3>Auf diesen Boxen ändern</h3>'+targets
        const tabs='<div class="deviceTabs">'+btn('naming','Benamung')+btn('leases','DHCP')+'</div>'
        modal(name(r),'<small>'+esc(r.displayIp||'Ohne IP')+' · '+esc(r.mac)+'</small>'+tabs+'<fieldset id="naming">'+naming+'</fieldset><fieldset id="leases" hidden></fieldset>',locked?null:'Vorschau',f=>{
            if($('#naming').disabled)return
            const selected=f.getAll('target').map(v=>rows[Number(v)])
            if(!selected.length)throw Error('Mindestens eine Zielbox auswählen.')
            return preview('name',selected,f.get('value'))
        })
        if(canClean(g))$('#naming').insertAdjacentHTML('beforeend','<div class="tile"><b>Inaktive Profile</b><small>Alle verbundenen Boxen und Repeater prüfen. Vor dem Löschen erscheint eine Vorschau.</small>'+cleanButton(g)+'</div>')
        const footer=$('#form .actions')
        footer.insertAdjacentHTML('afterbegin',deleteButton(r)+btn('detail','Prüfen',r.i))
        const leases=$('#leases')
        function switchTab(dhcp){
            $('#naming').hidden=$('#naming').disabled=dhcp
            leases.hidden=leases.disabled=!dhcp
            const submit=footer.querySelector('[type=submit]')
            if(submit)submit.hidden=submit.disabled=dhcp
            for(const button of document.querySelectorAll('.deviceTabs button'))
                button.setAttribute('aria-pressed',String((button.dataset.act==='leases')===dhcp))
            if(dhcp&&!leases.childElementCount)void renderLeases(g,leases)
        }
        for(const button of document.querySelectorAll('.deviceTabs button'))button.onclick=e=>{
            e.stopPropagation()
            switchTab(button.dataset.act==='leases')
        }
        switchTab(a==='dhcp')
        if(locked)return
        const input=$('[name=value]')
        input.oninput=()=>{$('[value=manual][name=source]').checked=true}
        document.querySelectorAll('[name=source]').forEach(el=>el.onchange=()=>{
            if(el.value==='manual'){input.focus();input.select()}
            else input.value=name(rows[Number(el.value)])
        })
        return
    }
    if(['new','new-on','reserve','reserve-mac'].includes(a)){
        if(settings.read_only)throw Error('Nur-Lese-Modus aktiv.')
        const servers=dhcpServers()
        const source=a==='reserve-mac'||a==='reserve'?r:null
        const fixed=a==='reserve'?r.b:a==='new-on'?i:null
        if(fixed===null&&servers.length>1){
            modal('DHCP-Server auswählen','<div class="serverList">'+servers.map(j=>btn('new-on',boxes[j].name+' · '+boxes[j].host,j)).join('')+'</div>')
            for(const button of document.querySelectorAll('.serverList button'))button.onclick=e=>{
                e.stopPropagation()
                run(()=>reservationForm(Number(button.dataset.id),source))
            }
            return
        }
        return reservationForm(fixed??servers[0],source)
    }
    if(a==='release')return preview(a,[r])
    if(a==='cleanup')return preview('cleanup',groups.find(g=>g.includes(r)))
    if(a==='delete'){
        const g=groups.find(g=>g.includes(r))
        if(g.every(x=>x.compact)){
            if(canClean(g))return preview('cleanup',g)
            throw Error('Reduziertes Repeaterprofil. Nur eindeutig inaktive Geräte ohne Reservierung lassen sich im Mesh bereinigen.')
        }
        return preview('delete',g)
    }
    if (a === 'detail') {
        const group = groups.find(g => g.includes(r))
        const editing=!!$('#form [name=source]')
        const draft=editing?new FormData($('form')):null
        const hits=findings(group)
        const normalized=group.map(x=>[...new Set([x.mac,...x.maclist.split(',')].map(macKey).filter(a=>/^[A-F0-9]{12}$/.test(a)&&a!=='000000000000'))].sort().join(','))
        const sameAliases=normalized.length>1&&normalized[0].includes(',')&&new Set(normalized).size===1
        const summary=onlyRepeaters(group)?'<div class="finding neutral">Nur Repeaterprofile. Ein lokaler Eintrag allein belegt keine aktuelle Verbindung.</div>':''
        let html='<p class="mono">'+esc(r.mac)+'</p>'+summary+(hits?'<details class="summary" open><summary>Hinweise und Empfehlungen</summary>'+hits+'</details>':'')
        if(sameAliases)html+='<div class="finding neutral">Übereinstimmende MAC-Listen · '+normalized[0].split(',').length+' Adressen einschließlich Haupt-MAC</div>'
        for (let x of group) {
            html+='<article class="check"><div class="bar"><h3>'+esc(boxes[x.b].name)+'</h3>'+pill((x.obs.diagnostic?'Lokal · ':'')+(live(x)?'Aktiv':'Inaktiv'),live(x)?'green':'')+'</div><strong>'+esc(name(x))+'</strong>'
            if(x.obs.diagnostic)html+='<small>Lokales Repeaterprofil · nur zur Diagnose. Der lokale Status kann vom Mesh abweichen.</small>'
            if(x.obs.links?.length)html+='<small>Verbindung laut Mesh · '+esc(x.obs.links.join(', '))+'</small>'
            const reports=boxes[x.b].wlan_sources?.[macKey(x.mac)]
            if(reports?.length)html+='<small>WLAN-Quelle laut Mesh · '+esc(reports.join(', '))+'</small>'
            html+=facts([['Haupt-MAC',x.mac],['IP im Geräteprofil',x.ip],['IP laut Mesh',x.obs.ip],['Reservierung',x.compact?'Nicht gemeldet':reserved(x)?'Ja':'Nein']])
            try {
                const d = await api('detail', {
                    host: boxes[x.b].host,
                    row: x.row
                })
                html+=facts([['IPv4 im Profil',d.ipv4.join(', ')],['Nachbarname',d.neighbor]])
                if(d.wlan?.length&&!live(x)&&!x.ip&&!x.obs.ip&&!d.mesh?.length&&!connected(group))
                    html+='<div class="finding neutral">Inaktives Profil mit WLAN-Verweis, ohne aktuelle IP und Mesh-ID. Die Box kennt die MAC noch. Eine erneute Erkennung ist möglich.</div>'
                html+='<details><summary>Technische Details</summary>'+facts([['Profil-ID',x.UID],['MAC-Liste',x.maclist],['Mesh-ID',d.mesh],['WLAN-Verweis',d.wlan],['Modell',d.model],['Nexus',d.nexus]])+'</details>'
            } catch (e) {
                html += '<div class="error">' + esc(e.message) + '</div>'
            }
            if (boxes[x.b].dns?.length && x.ip && /^[a-zA-Z0-9-]+$/.test(name(x))) {
                try {
                    const q = await api('dns', {
                        host: boxes[x.b].host,
                        name: name(x),
                        ip: x.ip
                    })
                    const fmt = v => v === null ? 'Keine Antwort' : v.join(', ') || 'Kein Eintrag'
                    const match=q.a?.length===1 && q.a[0]===x.ip && q.ptr?.some(n=>n.toLowerCase().replace(/\.$/,'')===name(x).toLowerCase()+'.fritz.box')
                    html+='<div class="dnsBlock">'+pill(match?'DNS passend':'DNS prüfen',match?'green':'amber')+facts([['Name → IP (A)',fmt(q.a)],['IP → Name (PTR)',fmt(q.ptr)]])+'</div>'
                } catch (e) {
                    html+='<div class="error">'+esc(e.message)+'</div>'
                }
            } else html+='<small>DNS-Prüfung nicht verfügbar</small>'
            html+='</article>'
        }
        if(primary(group).length&&!settings.read_only&&!group.some(x=>x.vpn||protectedDevice(x)))html+=btn('backedit',draft?'Zurück zur Bearbeitung':'Namen bearbeiten',r.i)
        modal('Geräteprüfung',html+cleanButton(group))
        $('#form .actions').insertAdjacentHTML('afterbegin',deleteButton(r))
        const back=$('[data-act=backedit]')
        if(back)back.onclick=async e=>{
            e.stopPropagation()
            await action('edit',r.i)
            if(!draft)return
            for(const el of document.querySelectorAll('[name=target],[name=source]'))el.checked=draft.getAll(el.name).includes(el.value)
            $('[name=value]').value=draft.get('value')
        }
    }
}
document.addEventListener('keydown',e=>{
    if(e.target.matches('tr[data-act]') && ['Enter',' '].includes(e.key)){
        e.preventDefault()
        e.target.click()
    }
})
document.addEventListener('click', e => {
    const el = e.target.closest('[data-act]');
    const open=el?.getAttribute('aria-expanded')==='true'
    closeMenus()
    if(el?.dataset.act==='more'){
        if(!open){
            document.getElementById(el.getAttribute('aria-controls')).hidden=false
            el.setAttribute('aria-expanded','true')
        }
        return
    }
    if (el) run(() => action(el.dataset.act, Number(el.dataset.id)))
})
$('form').onsubmit = e => {
    e.preventDefault();
    if (handler) run(() => handler(new FormData(e.target)))
}
dialog.addEventListener('cancel', e => {
    if (busy || acknowledge) e.preventDefault()
})
dialog.addEventListener('close', () => {
    if (!dialog.open) $('#form').innerHTML = ''
})
function showMap(title){
    const choices=boxes.filter(b=>!b.locked).map(b=>'<option value="'+esc(b.host)+'">'+esc(b.name)+'</option>').join('')
    const warnings=boxes.filter(b=>!b.locked&&(!view||view===b.host)&&!b.hasGraph).map(b=>b.name)
    $('#content').innerHTML=title+'<div id="mapPane" class="'+(expanded?'wide':'')+'"><div class="tools">'+
        '<select id="view" aria-label="Ansicht"><option value="">Gesamtansicht</option>'+choices+'</select>'+
        '<select id="mapFilter" aria-label="Status"><option value="all">Alle Geräte</option><option value="on">Aktiv</option><option value="off">Inaktiv</option><option value="alert">Mit Hinweisen</option></select>'+
        '<input type="search" id="lookup" placeholder="Gerät, IP oder MAC" value="'+esc(term)+'"></div>'+
        '<div class="bar"><div class="line">'+btn('map-minus','−')+'<b id="pct">'+zoom+' %</b>'+btn('map-plus','+')+btn('map-fold','Einklappen')+btn('map-expand','Ausklappen')+'</div>'+btn('map-wide',expanded?'Vollbild beenden':'Vollbild')+'</div>'+
        (warnings.length?'<small>Keine Topologiedaten von '+esc(warnings.join(', '))+'. Geräteprofile bleiben sichtbar.</small>':'')+
        '<small id="totals"></small><div id="canvas"><div id="tree"></div></div></div>'
    $('#view').value=view
    $('#view').onchange=e=>{view=e.target.value;folded.clear();render()}
    $('#mapFilter').value=mapFilter
    $('#mapFilter').onchange=e=>{mapFilter=e.target.value;draw()}
    $('#lookup').oninput=e=>{term=e.target.value;draw()}
    draw()
}
function edgeLabel(e){
    return [e.kind,e.band,e.kind==='LAN'?e.ports.filter(Boolean).map(p=>p.replace('LAN:','Port ')).join(' ↔ '):'',e.rx||e.tx?(e.rx||'–')+' / '+(e.tx||'–')+' Mbit/s':'',e.signal?e.signal+' dBm':''].filter(Boolean).join(' · ')
}
function mapRows(n){
    return n.profiles.map(([h,u])=>rows.find(r=>boxes[r.b].host===h&&r.UID===u)).filter(Boolean)
}
function alerts(n){
    return [...new Set([...n.flags,...issues.filter(v=>!['delete','alias'].includes(v[3])&&mapRows(n).includes(v[0])).map(v=>v[1])])]
}
function draw(){
    const m=maps[view]
    if(!m)return
    const focused=term.trim()||mapFilter!=='all'
    const hits=new Set(),shown=new Set()
    function match(k){
        const n=m.nodes[k]
        const ok=[n.name,n.ip,n.model,n.mac,...n.profiles.flat()].join(' ').toLowerCase().replace(/[:-]/g,'').includes(term.trim().toLowerCase().replace(/[:-]/g,'')) &&
          (mapFilter==='all'||(mapFilter==='alert'?alerts(n).length>0:mapFilter==='on'?n.active:!n.active))
        if(ok)hits.add(k)
        const child=n.children.map(match).some(Boolean)
        if(ok||child)shown.add(k)
        return ok||child
    }
    m.trees.concat(m.loose).forEach(match)
    function branch(k){
        if(!shown.has(k))return ''
        const n=m.nodes[k],e=n.edge, kids=n.children.filter(v=>shown.has(v)), closed=folded.has(k)&&!focused
        const tags=n.badges.map(v=>pill(v,'green')).join('')+(!n.active?pill('Inaktiv'):'')+(alerts(n).length?pill('Prüfen','amber'):'')
        return '<li class="'+(e?.uncertain?'uncertain':'')+'"><div class="branch">'+
        (e?'<span class="edge">'+esc(edgeLabel(e))+'</span>':'')+
        '<div class="node '+(hits.has(k)?'':'context')+'"><button data-act="map-node" data-id="'+k+'">'+disc(n.model==='Switch'?'lan':n.badges.length?'router-wireless':deviceIcon(n.name))+'<span>'+esc(n.name)+'<small>'+esc(n.ip||n.model||'Keine IP')+'</small>'+tags+'</span></button>'+
        (kids.length&&!focused?btn('map-toggle',(closed?'＋ ':'− ')+kids.length,k,'toggle'):'')+'</div></div>'+
        (kids.length&&!closed?'<ul>'+kids.map(branch).join('')+'</ul>':'')+'</li>'
    }
    const loose=m.loose.filter(k=>shown.has(k))
    $('#tree').innerHTML='<ul>'+m.trees.map(branch).join('')+'</ul>'+(loose.length?'<h3>Ohne gemeldete Verbindung</h3><ul class="loose">'+loose.map(branch).join('')+'</ul>':'')
    $('#tree').style.zoom=String(zoom/100)
    $('#pct').textContent=zoom+' %'
    $('#totals').textContent=hits.size+' von '+m.nodes.length+' Geräten · RX / TX laut Box'+(focused?' · Übergeordnete Geräte bleiben zur Orientierung sichtbar':'')
    document.querySelectorAll('[data-act=map-fold],[data-act=map-expand]').forEach(x=>x.disabled=!!focused)
}
function mapAction(a,k){
    const m=maps[view]
    if(a==='map-node'){
        const n=m.nodes[k],rs=mapRows(n)
        const edges=[n.edge,...n.extra].filter(Boolean)
        let text='<p>'+esc([n.model,n.ip,n.mac?.match(/../g)?.join(':')].filter(Boolean).join(' · '))+'</p>'
        if(alerts(n).length)text+='<div class="warn">'+esc(alerts(n).join(' · '))+'</div>'
        for(const e of edges){
            const other=m.nodes[e.a===k?e.b:e.a]
            text+='<div class="tile">'+esc(other.name)+'<small>'+esc(edgeLabel(e))+'</small><small>'+esc(e.source)+(e.uncertain?' · Pfad unsicher':'')+'</small></div>'
        }
        text+=rs.map(tile).join('')
        if(rs.length){
            text+=btn('detail','Prüfen',rs[0].i)
            if(!rs.some(protectedDevice)&&!n.flags.includes('MAC-Zuordnung unklar')&&new Set(rs.map(r=>r.mac.toUpperCase())).size===1)text+=' '+btn('edit','Gerät bearbeiten',rs[0].i,'primary')
        }else text+='<small>Kein eindeutig zugeordnetes Geräteprofil.</small>'
        modal(n.name,text)
        return
    }
    if(a==='map-toggle'){if(folded.has(k))folded.delete(k);else folded.add(k)}
    if(a==='map-expand')folded.clear()
    if(a==='map-fold')folded=new Set(m.nodes.filter(n=>!m.trees.includes(n.id)).map(n=>n.id))
    if(a==='map-plus')zoom=Math.min(160,zoom+10)
    if(a==='map-minus')zoom=Math.max(50,zoom-10)
    if(a==='map-wide'){
        expanded=!expanded
        $('#mapPane').classList.toggle('wide',expanded)
        $('[data-act=map-wide]').textContent=expanded?'Vollbild beenden':'Vollbild'
    }
    draw()
}
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&expanded&&!dialog.open&&!busy){expanded=false;render()}})
// Keep the cached inventory interactive. Never replace row references inside an open dialog.
// Only capture a deliberate downward pull at the top, outside scrollable panels.
let pullStart=null,armed=false
function abortPull(){
    pullStart=null
    armed=false
    $('#pull').hidden=true
}
document.addEventListener('touchstart',e=>{
    abortPull()
    if(busy||dialog.open||expanded||window.scrollY>0||e.touches.length!==1||
        e.target.closest('input,select,textarea,dialog,#canvas,.boxMenu'))return
    const t=e.touches[0]
    pullStart={x:t.clientX,y:t.clientY}
},{passive:true})
document.addEventListener('touchmove',e=>{
    if(!pullStart)return
    if(e.touches.length!==1||busy||dialog.open||window.scrollY>0)return abortPull()
    const t=e.touches[0],distance=t.clientY-pullStart.y
    if(distance<0||Math.abs(t.clientX-pullStart.x)>distance+6)return abortPull()
    if(e.cancelable)e.preventDefault()
    armed=distance>=85
    $('#pull').textContent=armed?'Loslassen zum Aktualisieren':'Zum Aktualisieren ziehen'
    $('#pull').hidden=distance<14
},{passive:false})
document.addEventListener('touchcancel',abortPull)
document.addEventListener('touchend',()=>{
    const refresh=armed&&!busy&&!dialog.open
    abortPull()
    if(refresh)run(()=>action('refresh'))
})
let pendingLive=null, revision=0
function applyPending(){
    if(!pendingLive || dialog.open || busy)return
    const fresh=pendingLive
    pendingLive=null
    const box=$('#boxFilter')?.value
    const host=box?boxes[Number(box)]?.host:null
    const search=document.activeElement===$('#search')
    load(fresh)
    if(host && $('#boxFilter')){
        const i=boxes.findIndex(b=>b.host===host&&!b.locked)
        if(i>=0){$('#boxFilter').value=String(i);list()}
    }
    if(search)$('#search')?.focus()
}
dialog.addEventListener('close',applyPending)
run(async()=>{
    const initial=await api('startup')
    load(initial)
    if(!initial.refresh)return
    const id=revision
    send('status',{}).then(data=>{
        if(id!==revision)return
        pendingLive=data
        $('#cache').textContent='Live-Daten bereit · Ansicht wird nach dem Schließen aktualisiert'
        applyPending()
    }).catch(e=>{
        if(id!==revision)return
        $('#cache').textContent='Zwischenspeicher · Live-Abfrage fehlgeschlagen'
        $('#cache').title=e.message
    })
})
