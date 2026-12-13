// Page web du plateau tournant (servie par l'ESP32-C3)
#pragma once
const char PAGE_WEB[] PROGMEM = R"rawliteral(<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Plateau tournant</title>
<style>
:root{--f:#10141c;--c:#1b2230;--t:#e8edf5;--g:#8b97aa;--a:#3d8bfd;--v:#2ecc71;--r:#ff5d5d}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;background:var(--f);color:var(--t)}
header{padding:14px 16px;background:var(--c);display:flex;justify-content:space-between;align-items:center}
h1{font-size:18px;margin:0}.pastilles span{font-size:12px;padding:3px 8px;border-radius:10px;background:#2a3344;margin-left:6px}
main{max-width:520px;margin:auto;padding:12px}
.carte{background:var(--c);border-radius:14px;padding:14px;margin-bottom:12px}
.modes{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.modes button{padding:12px 6px;border-radius:10px;border:2px solid #2a3344;background:#151b26;color:var(--t);font-size:14px}
.modes button.on{border-color:var(--a);background:#1d2b45}
label{display:block;font-size:13px;color:var(--g);margin:12px 0 4px}
input[type=range]{width:100%}input[type=number],input[type=text],input[type=password],select{width:100%;padding:9px;border-radius:8px;border:1px solid #2a3344;background:#151b26;color:var(--t);font-size:15px}
.val{float:right;color:var(--t)}
.gros{display:grid;grid-template-columns:2fr 1fr;gap:8px}
.gros button,.btn{padding:16px;border:0;border-radius:12px;font-size:17px;font-weight:600;color:#fff;background:var(--v)}
.gros button.stop{background:var(--r)}.btn2{padding:10px;border:0;border-radius:10px;background:#2a3344;color:var(--t);font-size:14px}
.ligne{display:flex;gap:8px}.ligne>*{flex:1}
.barre{height:10px;background:#2a3344;border-radius:6px;overflow:hidden;margin-top:8px}.barre div{height:100%;background:var(--v);width:0}
details summary{cursor:pointer;color:var(--g)}small{color:var(--g)}
.cache{display:none}
</style></head><body>
<header><h1>Plateau tournant</h1><div class="pastilles"><span id="ble">BT</span><span id="accu">--</span></div></header>
<main>
<div class="carte">
  <div class="gros"><button id="go" onclick="go()">Départ</button><button class="btn2" onclick="act('photo')">Photo test</button></div>
  <div id="prog" style="margin-top:10px"><span id="progt">Prêt</span> <small id="ang"></small><div class="barre"><div id="barre"></div></div></div>
</div>
<div class="carte">
  <div class="modes" id="modes">
    <button data-m="0">Vidéo<br><small>rotation continue</small></button>
    <button data-m="1">Arrêt photo<br><small>scan 3D précis</small></button>
    <button data-m="2">Photo en roulant<br><small>angles réguliers</small></button>
    <button data-m="3">Intervalle<br><small>toutes les X s</small></button>
  </div>
  <div id="r-vit"><label>Vitesse <span class="val" id="vitv"></span></label><input type="range" id="vitesse" min="1" max="100"></div>
  <div id="r-pho"><label>Photos par tour <span class="val" id="phov"></span></label>
    <select id="photos"><option>8<option>12<option>16<option>18<option>24<option>36<option>48<option>72<option>90<option>120</select></div>
  <div id="r-int"><label>Une photo toutes les (secondes)</label><input type="number" id="intervalle" min="1" max="600"></div>
  <div id="r-pau" class="ligne"><div><label>Pause avant photo (ms)</label><input type="number" id="pauseAvant" min="0" max="10000" step="100"></div>
    <div><label>Attente après photo (ms)</label><input type="number" id="pauseApres" min="100" max="10000" step="100"></div></div>
  <div class="ligne"><div><label>Nombre de tours <small>(0 = sans fin)</small></label><input type="number" id="tours" min="0" max="20"></div>
    <div><label>Sens</label><select id="sens"><option value="1">Horaire<option value="-1">Anti-horaire</select></div></div>
  <div class="ligne" style="margin-top:12px"><button class="btn2" onclick="act('gauche')">⟲ 15°</button><button class="btn2" onclick="act('zero')">Zéro ici</button><button class="btn2" onclick="act('droite')">15° ⟳</button></div>
</div>
<div class="carte"><details><summary>Réglages avancés</summary>
  <label>Pas pour un tour de plateau <small>(16304 = 4076 x 4)</small></label><input type="number" id="pasParTour">
  <label>Pause mini entre 2 pas, en µs <small>(plus petit = plus rapide, le moteur peut décrocher sous 1000)</small></label><input type="number" id="periodeMin">
  <div class="ligne"><div><label>Type d'écran</label><select id="onglet"><option value="0">Black tab<option value="1">Green tab<option value="2">Red tab</select></div>
  <div><label>Orientation</label><select id="rot"><option value="1">Normale<option value="3">Retournée</select></div></div>
  <label><input type="checkbox" id="pasEntier"> Force maxi du moteur (pas entiers, conseillé)</label>
  <label><input type="checkbox" id="majAuto"> Mise à jour automatique au démarrage</label>
  <div class="ligne" style="margin-top:10px"><button class="btn2" onclick="maj(0)">Vérifier la mise à jour</button><button class="btn2" onclick="maj(1)">Installer</button></div>
  <small id="majt"></small>
</details></div>
<div class="carte"><details><summary>Wi-Fi de la maison</summary>
  <label>Nom du réseau</label><input type="text" id="ssid">
  <label>Mot de passe</label><input type="password" id="mdp">
  <button class="btn2" style="margin-top:10px;width:100%" onclick="wifi()">Enregistrer et redémarrer</button>
  <small>Sans Wi-Fi maison, le plateau crée le réseau « PlateauTournant » (mot de passe plateau123), page : 192.168.4.1</small>
</details></div>
<small id="ver"></small>
</main>
<script>
const $=i=>document.getElementById(i);let E={},attente=0;
const champs=['vitesse','photos','intervalle','pauseAvant','pauseApres','tours','sens','pasParTour','periodeMin','onglet','rot'];
function montrer(){const m=E.mode;document.querySelectorAll('#modes button').forEach(b=>b.classList.toggle('on',b.dataset.m==m));
 $('r-vit').classList.toggle('cache',m==1);$('r-pho').classList.toggle('cache',!(m==1||m==2));
 $('r-int').classList.toggle('cache',m!=3);$('r-pau').classList.toggle('cache',m!=1);}
function maj_ui(e,tout){E=e;if(tout||Date.now()>attente){champs.forEach(c=>{if(document.activeElement!==$(c))$(c).value=e[c]});
 $('majAuto').checked=e.majAuto;$('pasEntier').checked=e.pasEntier;if(document.activeElement!==$('ssid'))$('ssid').value=e.ssid;}
 $('vitv').textContent=e.vitesse+' %  (1 tour en '+Math.round(e.sTour)+' s)';$('phov').textContent='tous les '+(360/e.photos).toFixed(1)+'°';
 $('go').textContent=e.enCours?'Arrêt':'Départ';$('go').classList.toggle('stop',e.enCours);
 $('progt').textContent=e.enCours?(e.photoTotal?('Photo '+e.photoNum+' / '+e.photoTotal):('Photos : '+e.photoNum)):(e.message||'Prêt');
 $('barre').style.width=(e.enCours?(e.photoTotal?e.photoNum*100/e.photoTotal:e.angle/3.6):0)+'%';$('ang').textContent=e.angle.toFixed(1)+'°';
 $('ble').textContent=e.ble?'BT relié':'BT libre';$('ble').style.background=e.ble?'#1f6b3d':'#2a3344';
 $('accu').textContent=e.accu>=0?('Accu '+e.accu+' %'):'USB';$('ver').textContent='Version '+e.version+' · '+e.ip;montrer();}
async function etat(){try{maj_ui(await (await fetch('/etat')).json())}catch(x){}}
async function envoyer(){const f=new URLSearchParams();f.set('mode',E.mode);champs.forEach(c=>f.set(c,$(c).value));f.set('majAuto',$('majAuto').checked?1:0);f.set('pasEntier',$('pasEntier').checked?1:0);
 attente=Date.now()+1500;maj_ui(await (await fetch('/reglages',{method:'POST',body:f})).json(),true);}
async function act(c){maj_ui(await (await fetch('/action?c='+c)).json())}
function go(){act(E.enCours?'stop':'start')}
async function maj(i){$('majt').textContent='...';$('majt').textContent=await (await fetch('/maj?installer='+i)).text()}
async function wifi(){const f=new URLSearchParams();f.set('ssid',$('ssid').value);f.set('mdp',$('mdp').value);
 alert(await (await fetch('/wifi',{method:'POST',body:f})).text())}
document.querySelectorAll('#modes button').forEach(b=>b.onclick=()=>{if(E.enCours)return;E.mode=+b.dataset.m;montrer();envoyer()});
champs.concat(['majAuto','pasEntier']).forEach(c=>$(c).addEventListener('change',envoyer));
$('vitesse').addEventListener('input',()=>{attente=Date.now()+1500});
etat();setInterval(etat,700);
</script></body></html>)rawliteral";
