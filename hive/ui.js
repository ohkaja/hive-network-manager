const $ = s => document.querySelector(s),
    esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';')
const pages = ['FRITZ!Box-Verwaltung', 'Netzwerkverwaltung', 'DHCP-Verwaltung', 'Informationen']
const icons = ['M3 13h18v7H3z M6 16h1m3 0h1m6-3V8m-4-2q4-4 8 0m-6 3q2-2 4 0', 'M9 3h6v5H9z M3 16h6v5H3z M15 16h6v5h-6z M12 8v4H6v4m6-4h6v4', 'M3 4h18v16H3z M3 9h18M9 9v11m-6-5h18', 'M12 2a10 10 0 1 1 0 20 10 10 0 1 1 0-20M12 11v6m0-10v1']
pages.push('Netzwerkübersicht')
icons.push('M9 2h6v5H9z M12 7v4H4v5m8-5h8v5m-8-5v5M1 16h6v5H1z M9 16h6v5H9z M17 16h6v5h-6z')
let assistant=false,maps={},view='',zoom=90,folded=new Set(),mapFilter='all',expanded=false
const icon = i => '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="' + icons[i] + '"/></svg>'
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
const filters=['','on','off','diff']
const phases={startup:'Übersicht wird geladen …',apply:'Änderungen werden übernommen …',preview:'Änderungen werden geprüft …',add:'Box wird verbunden …',status:'Boxen und Geräte werden geladen …',detail:'Gerätedaten werden geprüft …',dns:'DNS wird geprüft …',lock:'Box wird gesperrt …',remove:'Box wird entfernt …'}

async function api(action, data = {}) {
    if(['status','apply','lock','add','remove'].includes(action)){revision++;pendingLive=null}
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

function notice(s) {
    $('#notice').textContent = s
}
async function run(fn) {
    if (busy) return
    busy = true;
    document.body.classList.add('wait');

    try {
        if (dialog.open) $('#error').innerHTML = '';
        await fn()
    } catch (e) {
        if (dialog.open) $('#error').innerHTML = '<div class="error">' + esc(e.message) + '</div>';
        else notice(e.message)
    } finally {
        busy = false;
        document.body.classList.remove('wait');
        overlay.close()
        applyPending()
    }
}

function load(data) {
    maps=data.maps||{}
    folded.clear()
    if(!maps[view])view=''
    assistant=!!data.assistant;boxes = data.boxes;
    demo = data.demo;
    $('#mode').textContent = demo ? 'DEMO' : ''
    const stamp = new Date(data.captured || Date.now()).toLocaleTimeString('de-DE')
    $('#time').textContent = 'Stand ' + stamp
    $('#cache').hidden = !data.cached
    $('#cache').textContent = 'Zwischenspeicher · Stand ' + stamp + (data.refresh ? ' · Live-Abfrage läuft …' : '')
    rows = boxes.flatMap((b, i) => b.rows.map(r => ({
        ...r,
        b: i,
        row: r
    }))).map((r, i) => ({
        ...r,
        i
    }))
    const map = new Map();
    issues = []
    rows.forEach(r => {
        let k = r.mac.toUpperCase() || 'unknown' + r.i
        if (!map.has(k)) map.set(k, [])
        map.get(k).push(r)
    })
    groups = [...map.values()].sort((a, b) => a[0].ip.localeCompare(b[0].ip, 'de', {
        numeric: true
    }))
    for (let g of groups) {
        let r = g[0]
        if (new Set(g.map(x => name(x).toLowerCase())).size > 1) issues.push([r, 'Abweichende Namen', 'Namen vergleichen und Zielboxen auswählen.', 'edit'])
        if (new Set(g.map(x => x.ip).filter(Boolean)).size > 1) issues.push([r, 'Verschiedene IP-Adressen', 'Gerätedetails und DHCP-Zuordnung vergleichen.', 'detail'])
        for (let x of g) {
            if (!protectedDevice(x) && x.maclist.split(',').some(m => m && m.trim().toUpperCase() != x.mac.toUpperCase())) issues.push([x, 'Weitere MAC-Adresse', 'Mesh-Alias oder gemeinsames Profil prüfen. Änderungen gesperrt.', 'detail'])
            if (x.ip && rows.some(y => y.b === x.b && y.ip === x.ip && y.mac !== x.mac)) issues.push([x, 'IP mehrfach zugeordnet', 'Aktivität und MAC-Adressen vergleichen.', 'detail'])
            if(x.active==='0'&&protectedDevice(x))issues.push([x,'Infrastruktur inaktiv','Mesh-Status prüfen. Ausgemusterte Repeater lassen sich in der Geräteprüfung entfernen.','detail'])
            if (x.active === '0' && x.static_dhcp === '0' && !protectedDevice(x)) issues.push([x, 'Inaktives Profil', 'Auch ausgeschaltete Geräte erscheinen hier. Nur dauerhaft entfernte Geräte löschen.', 'delete'])
        }
    }
    if (!boxes.length) page = 0
    render()
}

function badges(b) {
    if (b.locked) return pill('Gesperrt')
    const master=b.mesh==='Mesh-Master'
    const role=b.mesh==='Mesh-Mitglied'?'Mesh-Client':b.mesh==='Unbekannt'?'Mesh unklar':b.mesh
    return pill(role,master?'master':role==='Mesh-Client'?'client':'amber') +
        (b.dhcp===true?pill('DHCP','service'):b.dhcp===null?pill('DHCP unklar','amber'):pill('DHCP aus')) +
        (b.dns?.length?'<span title="DNS-Anfrage an diese Box beantwortet">'+pill('DNS','service')+'</span>':pill('DNS unbestätigt'))
}

function render() {
    $('nav').innerHTML = pages.map((t, i) => '<button data-act="page" data-id="' + i + '" class="' + (page === i ? 'on' : '') + '">' + icon(i) + t + '</button>').join('')
    const online = boxes.filter(b => !b.locked),
        dhcp = online.filter(b => b.dhcp === true)
    const top = ['Boxen verbinden und Rollen automatisch ermitteln.', 'Geräte nach Haupt-MAC vergleichen und Namen auf ausgewählte Boxen übertragen.', 'Gespeicherte Reservierungen aller verbundenen Boxen. Bearbeitung nur bei bestätigtem DHCP-Server.', 'Hinweise aus den aktuellen Gerätelisten. Eine Abweichung kann beabsichtigt sein.', 'Verbindungen laut FRITZ!Box. Gestrichelte Linien markieren unsichere LAN-Pfade.'][page]
    let s = '<div class="bar"><h1>' + pages[page] + '</h1>' + (page === 0 && !demo ? btn('add', '＋ Box hinzufügen', '', 'primary') : page === 2 && dhcp.length ? btn('new', '＋ Reservierung', '', 'primary') : '') + '</div><p>' + top + '</p>'
    if (online.length !== boxes.length && page) s += '<div class="warn">Nicht alle Boxen sind verbunden. Ergebnisse unvollständig.</div>'
    if(page===4){showMap(s);return}
    if (page === 0) {
        if(assistant)s+='<div class="card bar"><div><h3>Home Assistant · Namensabgleich</h3><small>Automationen verwenden die Zugänge aus der App-Konfiguration.</small></div>'+btn('sync-log','Letzten Lauf anzeigen')+'</div>'
        if (!boxes.length) s += '<div class="card"><h2>Erste Box einrichten</h2><p>Lokale IPv4-Adresse und FRITZ!Box-Benutzer eingeben. Für die Rollenerkennung den Zugriff für Anwendungen über TR-064 aktivieren.</p>Die Zugangsdaten bleiben im Arbeitsspeicher. Nach einem Neustart erneut anmelden.</div>'
        s += '<div class="grid">' + boxes.map((b, i) => '<div class="card"><div class="boxTitle"><h2>' + esc(b.name) + '</h2>' + badges(b) + '</div><p>' + esc(b.host) + ' · ' + esc(b.mac) + '</p>' + (b.locked ? esc(b.error || 'Bitte anmelden.') : esc(b.model) + ' ' + esc(b.firmware) + '<small class="connected">Verbunden</small>' + b.rows.length + ' Profile · ' + b.rows.filter(reserved).length + ' Reservierungen' + (b.dhcp && b.pool ? '<small>DHCP-Bereich · ' + esc(b.pool) + '</small>' : '') + '<small>DNS laut TR-064 · ' + esc(b.servers || 'unbekannt') + '</small>' + (b.mesh_source?'<small>Mesh-Erkennung · '+esc(b.mesh_source)+'</small>':'') + b.warnings.map(x => '<div class="warn">' + esc(x) + '</div>').join('')) + (!demo ? '<div class="line">' + (b.locked ? btn('login', 'Anmelden', i) : btn('lock', 'Sperren', i)) + btn('remove', 'Entfernen', i, 'danger') + '</div>' : '') + '</div>').join('') + '</div>'
    } else {
        if (page === 1) s += '<div class="stats">' + [
            [groups.length, 'Geräte'],
            [groups.filter(g => g.some(live)).length, 'Aktiv'],
            [groups.filter(g=>!g.some(live)).length,'Inaktiv'],
            [issues.filter(x => x[3] === 'edit').length, 'Abweichungen']
        ].map(([n,t],i)=>'<button data-act="stat" data-id="'+i+'" aria-pressed="'+(filter===filters[i])+'"><b>'+n+'</b><small>'+t+'</small></button>').join('')+'</div>'
        if (page === 2 && !dhcp.length) s += '<div class="warn">Kein bestätigter DHCP-Server. TR-064 und Box-Anmeldung prüfen.</div>'
        if (page === 3 && dhcp.length > 1) s += '<div class="warn">Mehrere DHCP-Server aktiv. Prüfe, ob sie getrennte Netze versorgen.</div>'
        s += '<div class="tools">'+(page===1?'<select id="boxFilter" aria-label="Box filtern"><option value="">Alle Boxen ('+online.length+')</option>'+boxes.map((b,i)=>b.locked?'':'<option value="'+i+'">'+esc(b.name)+'</option>').join('')+'</select>':'')+'<input type="search" id="search" placeholder="Name, IP oder MAC suchen" value="' + esc(term) + '">' + (page === 1 ? '<select id="filter"><option value="">Alle Geräte</option><option value="diff">Abweichende Namen</option><option value="on">Aktiv</option><option value="off">Inaktiv</option></select>' : '') + '</div><div id="list"></div>'
    }
    $('#content').innerHTML = s
    if (page) {
        $('#search').oninput = e => {
            term = e.target.value;
            list()
        };
        if($('#boxFilter'))$('#boxFilter').onchange=list
        if ($('#filter')) {
            $('#filter').value = filter;
            $('#filter').onchange = e => {
                filter = e.target.value;
                document.querySelectorAll('.stats button').forEach((el,i)=>el.setAttribute('aria-pressed',String(filter===filters[i])))
                list()
            }
        }
        list()
    }
}

function list() {
    const ok = r => [r.name, r.friendly_name, r.ip, r.mac, r.maclist, boxes[r.b].name].join(' ').toLowerCase().includes(term.trim().toLowerCase())
    let head = [],
        body = []
    const info = r => '<b>' + esc(r.ip || 'Ohne IP') + '</b><small class="mono">' + esc(r.mac) + '</small>'
    function addRow(r,on,act,cells,trash=false){
        const label=on?'Aktiv':'Inaktiv'
        const status='<span class="dot" role="img" aria-label="'+label+'" title="'+label+'"></span>'
        const remove=trash?'<button type="button" class="trash" data-act="release" data-id="'+r.i+'" title="Reservierung aufheben" aria-label="Reservierung aufheben"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/></svg></button>':''
        body.push('<tr tabindex="0" data-id="'+r.i+'" data-act="'+act+'" class="'+(on?'online':'offline')+'">'+
            cells.map(v=>'<td>'+v+'</td>').join('')+'<td class="state">'+status+'</td>'+(page===2?'<td class="bin">'+remove+'</td>':'')+'</tr>')
    }
    if (page===1) {
        head=['IP / MAC',...boxes.map(b=>b.name),'Status']
        const selected=$('#boxFilter').value
        for(const g of groups){
            if(selected!==''&&!g.some(x=>x.b===Number(selected)))continue
            const r=g[0], diff=issues.some(x=>x[0]===r&&x[3]==='edit')
            const on=selected===''?g.some(live):g.some(x=>x.b===Number(selected)&&live(x))
            if(!g.some(ok)||filter==='diff'&&!diff||filter==='on'&&!on||filter==='off'&&on)continue
            addRow(r,on,'edit',[info(r)+(diff?pill('Abweichung','amber'):''),...boxes.map((b,i)=>g.filter(x=>x.b===i).map(x=>esc(name(x))+(r.ip!==x.ip?'<small>'+esc(x.ip)+'</small>':'')).join('<br>')||'—')])
        }
    } else if(page===2) {
        head=['Gemeldete IP / MAC','Gerät','Box','Status','']
        for(const r of rows.filter(reserved).filter(ok)){
            const canEdit=boxes[r.b].dhcp===true
            addRow(r,live(r),canEdit?'reserve':'detail',[info(r),esc(name(r)),esc(boxes[r.b].name)],canEdit)
        }
    } else {
        head=['Gerät','Befund','Empfehlung','Status']
        for(const g of groups){
            const hits=issues.filter(x=>g.includes(x[0]))
            if(!hits.length || !(g.some(ok)||hits.some(x=>x[1].toLowerCase().includes(term.toLowerCase()))))continue
            const r=g[0]
            const unique=i=>[...new Set(hits.map(x=>esc(x[i])))].join('<br>')
            addRow(r,g.some(live),'info',[esc(name(r))+'<small>'+esc(r.mac)+'</small><small>'+[...new Set(g.map(x=>esc(boxes[x.b].name)))].join(' · ')+'</small>',unique(1),unique(2)])
        }
    }
    $('#list').innerHTML=body.length?'<div class="sheet"><table><thead><tr>'+head.map(t=>'<th>'+esc(t)+'</th>').join('')+'</tr></thead><tbody>'+body.join('')+'</tbody></table></div><small>'+body.length+' Einträge</small>':'<div class="card">Keine passenden Einträge.</div>'
}

function findings(group){
    const hits=issues.filter(v=>group.includes(v[0]))
    return hits.map(([x,title,tip])=>'<div class="finding"><b>'+esc(title)+'</b><small>'+esc(boxes[x.b].name)+'</small>'+esc(tip)+'</div>').join('')
}
function facts(pairs){
    return '<dl class="facts">'+pairs.map(([k,v])=>'<dt>'+esc(k)+'</dt><dd>'+esc(v||'—')+'</dd>').join('')+'</dl>'
}

function modal(title, html, submit, fn) {
    handler = fn
    $('#form').innerHTML = '<h2>' + esc(title) + '</h2>' + html + '<div id="error" role="alert"></div><div class="actions">' + btn('close', submit ? 'Abbrechen' : 'Schließen') + (submit ? '<button type="submit" class="primary">' + esc(submit) + '</button>' : '') + '</div>'
    if (!dialog.open) dialog.showModal()
    dialog.scrollTop = 0
}

function field(label, key, v = '', type = 'text') {
    return '<label>' + label + '<input autocomplete="off" type="' + type + '" name="' + key + '" value="' + esc(v) + '" required></label>'
}
const tile = (r) => '<div class="tile"><b>' + esc(boxes[r.b].name) + ' · ' + esc(name(r)) + '</b><small>' + esc(r.ip) + ' · ' + esc(r.mac) + ' · ' + esc(r.UID) + '</small></div>'
async function reload(action = 'status', arg = {}) {
    const data = await api(action, arg)
    dialog.close();
    load(data)
}
async function preview(op, items, value = '') {
    const res = await api('preview', {
        op,
        mac: items[0].mac.toUpperCase(),
        value,
        targets: items.map(r => ({
            box: boxes[r.b].host,
            uid: r.UID,
            row: r.row
        }))
    })
    let text = res.preview.map((p, i) => tile(items[i]) + '<b>' + esc(({
        name: 'Neuer Name · ' + value,
        reserve: 'Reservieren · ' + value,
        release: 'Reservierung aufheben',
        retire: 'Inaktiven Repeater entfernen', delete: 'Gesamtes Profil löschen'
    })[op]) + '</b><small>IPv4 im Profil · ' + esc(p.ipv4.join(', ') || '—') + '</small>').join('')
    text += '<div class="warn">Änderung an ' + items.length + ' Box(en). Unterbrechung möglich. Keine automatische Rücknahme. ' + (op === 'delete' ? 'Alle zugehörigen Geräteeinstellungen gehen verloren. Neuerkennung ungewiss.' : op === 'reserve' ? 'Andere statische Geräte können unsichtbar sein. Zieladresse selbst prüfen. Die neue IP wird gegebenenfalls erst beim nächsten DHCP-Bezug aktiv.' : '') + '</div>'
    if(op==='retire'){
        const p=res.preview[0]
        text+='<div class="tile">Weitere MACs · '+esc(p.before.maclist||'—')+'<br>Mesh-Kopplung · '+esc(p.links.nexuspeer_UID||'—')+'</div><div class="warn">Entfernt das gesamte Profil samt Namen und zugehörigen Einstellungen auf dieser Box. Die Mesh-Kopplung kann verloren gehen. Bei Wiederverwendung ist eventuell erneutes Koppeln nötig.</div>'
    }
    text+=confirmBackup()?'<label><input type="checkbox" required> Ziel und Sicherung geprüft'+(op==='reserve'?', IP-Verfügbarkeit bestätigt':'')+'</label>':'<div class="warn">Sicherungsabfrage deaktiviert. Eine aktuelle Sicherung wird vorausgesetzt.</div>'
    modal('Änderung bestätigen', text, demo ? 'Simulieren' : 'Jetzt ausführen', async () => {
        const data = await api('apply', {
            token: res.token
        })
        dialog.close();
        notice(data.messages.join('\n'))
        try {
            await reload()
        } catch {
            notice(data.messages.join('\n') + '\nAktualisierung fehlgeschlagen.')
        }
    })
}
async function action(a, i) {
    if(a.startsWith('map-'))return mapAction(a,i)
    if(a==='sync-log'){
        const {report:d}=await api('sync_report')
        if(!d)return modal('Namensabgleich','<p>Noch kein Auftrag empfangen.</p>')
        const applied=d.changes.filter(x=>x.state==='Bestätigt').length
        const title=d.mode==='preview'?'Vorschau':d.mode==='apply'?'Ausführung':'Auftrag'
        let html='<p>'+esc(new Date(d.time).toLocaleString('de-DE'))+'<br>'+esc(d.source)+' → '+esc(d.target)+'</p>'
        if(d.error)html+='<div class="error">'+esc(d.error)+'</div>'
        html+='<div class="line">'+pill(d.same+' identisch')+pill(d.changes.length+' vorgesehen')+pill(applied+' bestätigt','green')+pill(d.skipped.length+' übersprungen')+'</div>'
        for(const x of d.changes)html+='<div class="tile">'+esc(x.old)+' → <b>'+esc(x.new)+'</b><small>'+esc(x.ip)+' · '+esc(x.mac)+' · '+esc(x.state)+'</small></div>'
        if(d.skipped.length)html+='<details><summary>Übersprungene Profile</summary>'+d.skipped.map(x=>'<div class="tile">'+esc(x.mac)+'<small>'+esc(x.reason)+'</small></div>').join('')+'</details>'
        modal('Namensabgleich · '+title,html)
        return
    }
    if(a==='settings'){
        modal('Einstellungen','<label><input type="checkbox" name="confirm" '+(confirmBackup()?'checked':'')+'> Ziel und Sicherung vor jeder Änderung bestätigen</label><div class="warn">Bei deaktivierter Abfrage wird eine vorhandene Sicherung vorausgesetzt. Vorschau und technische Prüfungen bleiben aktiv.</div><small>Gilt für alle Boxen in diesem Browser.</small>','Speichern',f=>{
            localStorage.setItem(pref,f.has('confirm')?'on':'off')
            dialog.close()
            notice(confirmBackup()?'Sicherungsabfrage aktiviert.':'Sicherungsabfrage deaktiviert. Eine aktuelle Sicherung wird vorausgesetzt.')
        })
        return
    }
    if(a==='stat'){filter=filters[i];term='';render();return}

    let b = boxes[i],
        r = rows[i]
    if (a === 'close') {
        dialog.close();
        return
    }
    if (a === 'page') {
        expanded=false;page = i;
        term = filter = '';
        render();
        $('nav .on').scrollIntoView({
            block: 'nearest',
            inline: 'nearest'
        });
        return
    }
    if (a === 'refresh') {
        notice('');
        return reload()
    }
    if (a === 'add' || a === 'login') {
        let existing = a === 'login' ? b : null
        modal('FRITZ!Box verbinden', (existing ? '<p>' + esc(b.host) + '</p>' : field('Lokale IPv4-Adresse', 'host')) + field('FRITZ!Box-Benutzer', 'user', existing?.user) + field('Kennwort', 'password', '', 'password') + '<small>Nur im vertrauenswürdigen LAN verwenden. Die Box-Verbindung nutzt HTTP. Alle Nutzer dieser App teilen freigeschaltete Boxen bis zum Sperren oder Neustart.</small>', 'Verbindung prüfen', f => reload('add', {
            host: existing?.host || f.get('host').trim(),
            user: f.get('user'),
            password: f.get('password')
        }));
        return
    }
    if (a === 'lock') return reload(a, {
        host: b.host
    })
    if (a === 'remove') {
        modal('Box entfernen', '<p>' + esc(b.name) + ' aus der Verwaltung entfernen? Die FRITZ!Box bleibt unverändert.</p>', 'Entfernen', () => reload(a, {
            host: b.host
        }));
        return
    }
    if (a === 'info') {
        const g=groups.find(g=>g.includes(r))
        modal('Informationen · '+name(r),'<p>'+esc(r.mac)+'</p>'+findings(g)+'<div class="line">'+btn('detail','Prüfen',r.i,'primary')+(g.some(protectedDevice)?'':btn('edit','Namen bearbeiten',r.i))+'</div>')
        return
    }
    if (a === 'edit') {
        const g = groups.find(g => g.includes(r))
        const checkBtn=btn('detail','Prüfen',r.i)
        if(g.some(protectedDevice)){
            modal('Infrastruktur · '+name(r),g.map(tile).join('')+'<p>Namensänderung für dieses Infrastrukturprofil gesperrt.</p>'+checkBtn)
            return
        }
        const names=g.map((x,j)=>'<label class="choice"><input type="radio" name="source" value="'+x.i+'" '+(j===0?'checked':'')+'><span>'+esc(name(x))+'<small>'+esc(boxes[x.b].name)+' · '+esc(x.ip)+'</small></span></label>').join('')
        const targets=g.map(x=>'<label class="choice"><input type="checkbox" name="target" value="'+x.i+'" '+(g.length===1?'checked':'')+'>'+esc(boxes[x.b].name)+'</label>').join('')
        modal('Namen abgleichen','<div class="bar line"><span>'+esc(r.mac)+'</span>'+checkBtn+'</div><h3>Welchen Namen übernehmen?</h3>'+names+'<label class="choice"><input type="radio" name="source" value="manual">Eigener Name</label>'+field('Neuer Name','value',name(g[0]))+'<h3>Auf diesen Boxen ändern</h3>'+targets,'Vorschau',f=>{
            const selected=f.getAll('target').map(v=>rows[Number(v)])
            if(!selected.length)throw Error('Mindestens eine Zielbox auswählen.')
            return preview('name',selected,f.get('value'))
        })
        const input=$('[name=value]')
        input.oninput=()=>{$('[value=manual][name=source]').checked=true}
        document.querySelectorAll('[name=source]').forEach(el=>el.onchange=()=>{
            if(el.value==='manual'){input.focus();input.select()}
            else input.value=name(rows[Number(el.value)])
        })
        return
    }
    if (a === 'new' || a === 'reserve') {
        const valid = a === 'new' ? rows.filter(x => boxes[x.b].dhcp === true && x.static_dhcp === '0' && x.ip && !boxes.some(b => b.mac === x.mac.toUpperCase())) : [r]
        if (!valid.length) throw Error('Kein erkanntes Gerät mit IPv4 verfügbar.')
        modal('DHCP-Reservierung', '<label>Erkanntes Gerät<select name="device">' + valid.map(x => '<option value="' + x.i + '">' + esc(boxes[x.b].name + ' · ' + name(x) + ' · ' + x.ip + ' · ' + x.mac) + '</option>').join('') + '</select></label>' + field('Gewünschte IPv4-Adresse', 'value', valid[0].ip) + '<small>Die aktuelle Geräte-IP kann vom gespeicherten DHCP-Wert abweichen. Der Client muss DHCP verwenden.</small>', 'Vorschau', f => preview('reserve', [rows[Number(f.get('device'))]], f.get('value').trim()))
        $('[name=device]').onchange = e => {
            $('[name=value]').value = rows[Number(e.target.value)].ip
        };
        return
    }
    if (['release', 'delete','retire'].includes(a)) return preview(a, [r])
    if (a === 'detail') {
        const group = groups.find(g => g.includes(r))
        const editing=!!$('#form [name=source]')
        const draft=editing?new FormData($('form')):null
        const hits=findings(group)
        let html='<p class="mono">'+esc(r.mac)+'</p>'+(hits?'<details class="summary"><summary>Hinweise und Empfehlungen</summary>'+hits+'</details>':'')
        for (let x of group) {
            html+='<article class="check"><div class="bar"><h3>'+esc(boxes[x.b].name)+'</h3>'+pill(live(x)?'Aktiv':'Inaktiv',live(x)?'green':'')+'</div><strong>'+esc(name(x))+'</strong>'
            html+=facts([['Aktuelle IP',x.ip],['Reservierung',reserved(x)?'Ja':'Nein']])
            try {
                const d = await api('detail', {
                    host: boxes[x.b].host,
                    row: x.row
                })
                html+=facts([['IPv4 im Profil',d.ipv4.join(', ')],['Nachbarname',d.neighbor]])
                html+='<details><summary>Technische Details</summary>'+facts([['Profil-ID',x.UID],['MAC-Liste',x.maclist],['Mesh-ID',d.mesh],['Modell',d.model],['Nexus',d.nexus]])+'</details>'
                if(d.repeater && x.active==='0' && !boxes.some(b=>b.mac===x.mac.toUpperCase()||b.host===x.ip)){
                    html+=reserved(x)?'<div class="warn">Vor dem Entfernen die DHCP-Reservierung prüfen und aufheben.</div>':'<div class="line">'+btn('retire','Repeater entfernen · '+boxes[x.b].name,x.i,'danger')+'</div>'
                }
                else if(!group.some(protectedDevice)&&!d.mesh&&!d.rules&&!/fritz!|repeater/i.test(d.model||'')&&issues.some(v=>v[0]===x&&v[3]==='delete')&&!issues.some(v=>v[0]===x&&v[3]==='detail'))html+='<div class="line">'+btn('delete','Löschung prüfen · '+boxes[x.b].name,x.i,'danger')+'</div>'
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
        if(!group.some(protectedDevice))html+=btn('backedit',draft?'Zurück zur Bearbeitung':'Namen bearbeiten',r.i)
        modal('Geräteprüfung',html)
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
    if (el) run(() => action(el.dataset.act, Number(el.dataset.id)))
})
$('form').onsubmit = e => {
    e.preventDefault();
    if (handler) run(() => handler(new FormData(e.target)))
}
dialog.addEventListener('cancel', e => {
    if (busy) e.preventDefault()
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
    return [...new Set([...n.flags,...issues.filter(v=>v[3]!=='delete'&&mapRows(n).includes(v[0])).map(v=>v[1])])]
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
        const shape=n.model==='Switch'?'M2 7h20v10H2zM5 11h2m2 0h2m2 0h2m2 0h2':n.badges.length?icons[0]:e?.kind==='WLAN'?'M2 8q10-9 20 0M5 12q7-6 14 0M8 16q4-3 8 0M12 20v1':'M3 4h18v13H3zM12 17v4m-5 0h10'
        const tags=n.badges.map(v=>pill(v,'green')).join('')+(!n.active?pill('Inaktiv'):'')+(alerts(n).length?pill('Prüfen','amber'):'')
        return '<li class="'+(e?.uncertain?'uncertain':'')+'"><div class="branch">'+
        (e?'<span class="edge">'+esc(edgeLabel(e))+'</span>':'')+
        '<div class="node '+(hits.has(k)?'':'context')+'"><button data-act="map-node" data-id="'+k+'"><svg viewBox="0 0 24 24" width="23" height="23" fill="none" stroke="currentColor" stroke-width="1.8"><path d="'+shape+'"/></svg><span>'+esc(n.name)+'<small>'+esc(n.ip||n.model||'Keine IP')+'</small>'+tags+'</span></button>'+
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
            if(!rs.some(protectedDevice)&&!n.flags.includes('MAC-Zuordnung unklar')&&new Set(rs.map(r=>r.mac.toUpperCase())).size===1)text+=' '+btn('edit','Namen bearbeiten',rs[0].i,'primary')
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
        notice(e.message)
    })
})
