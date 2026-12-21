{
let cakes=[
 {id:"malina",n:"Čokolada i malina",d:"Tamni biskvit, ganaš, sveže maline",p:3600,c:["#5b2a1f","#e2335f","#fbeee8"]},
 {id:"pistac",n:"Pistać",d:"Svetli biskvit, krem od pistaća, višnja",p:4200,c:["#c9b48a","#9cc26a","#fbeee8"]},
 {id:"medovik",n:"Medovik",d:"Tanke medene kore, krem od pavlake",p:3200,c:["#b9773a","#f1d3a2","#fbeee8"]},
 {id:"redvelvet",n:"Red velvet",d:"Kakao biskvit, krem sir, vanila",p:3800,c:["#a3192f","#fbeee8","#fbeee8"]},
 {id:"plazma",n:"Plazma torta",d:"Plazma keks, lešnik, mlečna čokolada",p:3000,c:["#8a5a3c","#e6c79c","#4a231b"]},
 {id:"vegan",n:"Veganska kokos",d:"Bez jaja i mleka, kokos, mango",p:4000,c:["#f2e6d0","#ffb347","#fbeee8"]}
];
const $=i=>document.getElementById(i);
const fmt=n=>n.toLocaleString("sr-RS")+" RSD";
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const art=c=>`<svg viewBox="0 0 220 150" aria-hidden="true"><rect width="220" height="150" fill="${c[1]}" opacity=".25"/><ellipse cx="110" cy="128" rx="80" ry="10" fill="#000" opacity=".15"/><rect x="40" y="62" width="140" height="64" rx="8" fill="${c[0]}"/><rect x="40" y="88" width="140" height="8" fill="${c[1]}"/><path d="M36 62c12 0 12 14 24 14s12-14 24-14 12 16 24 16 12-16 24-16 12 14 24 14 12-14 24-14 8 14 12 14v-10H36z" fill="${c[2]}"/><circle cx="80" cy="54" r="7" fill="${c[1]}"/><circle cx="110" cy="50" r="7" fill="${c[1]}"/><circle cx="140" cy="54" r="7" fill="${c[1]}"/></svg>`;

const I18N={"sr": {"title": "Mrvica — torte po porudžbini","nav.cakes": "Torte","nav.how": "Kako poručiti","nav.order": "Porudžbina","nav.cta": "Poruči tortu","hero.h1": "Torte po porudžbini, za vaš dan","hero.p": "Izaberite tortu, datum i natpis. Pošaljite porudžbinu za jedan minut, a mi vam javljamo potvrdu u Viberu.","hero.cta1": "Poruči online","hero.cta2": "Pogledaj torte","fact.1": "najkraći rok","fact.2": "po želji","fact.3": "avans potvrđuje porudžbinu","hero.art": "Ilustracija torte sa malinama i svećicama","cakes.h": "Naše torte","cakes.p": "Kliknite na tortu i ona se odmah upisuje u porudžbinu. Cena je po kilogramu.","cakes.demo": "Demo: izmišljena poslastičarnica, torte i cene su primer.","how.h": "Kako poručiti","how.1b": "Popunite formu","how.1s": "Torta, datum, težina, natpis i slika primera ako je imate.","how.2b": "Dobijate potvrdu","how.2s": "Javljamo se u Viberu u roku od sat vremena sa detaljima za avans.","how.3b": "Uplatite avans","how.3s": "30% unapred i torta je vaša. Ostatak plaćate pri preuzimanju.","ord.h": "Porudžbina","ord.p": "Polja sa zvezdicom su obavezna. Najkraći rok je 48 sati.","f.cake": "Torta *","f.date": "Datum preuzimanja *","f.time": "Vreme *","f.kg": "Težina:","f.text": "Natpis na torti","f.text.ph": "Srećan rođendan, Mila!","f.chars": "znakova","f.photo": "Slika primera","f.prev": "Pregled slike","f.photo.h": "JPG ili PNG, do 5 MB. Nije obavezno.","f.del": "Preuzimanje *","f.pick": "Lično u radnji","f.ship": "Dostava","f.addr": "Adresa dostave *","f.addr.ph": "Ulica i broj, sprat, stan","f.name": "Ime i prezime *","f.phone": "Telefon (Viber) *","f.note": "Napomena","f.note.ph": "Alergije, boje, tema rođendana…","f.send": "Pošalji porudžbinu","f.sending": "Šaljem…","res.h": "Porudžbina je primljena","res.no": "Broj porudžbine","res.p": "Potvrdu i podatke za avans šaljemo u Viber na vaš broj. Ovako izgleda poruka koju poslastičar dobija:","res.viber": "Viber · Mrvica porudžbine","res.copy": "Kopiraj poruku","res.copied": "Kopirano","res.nocopy": "Kopiranje nije dozvoljeno","res.again": "Nova porudžbina","sum.h": "Vaša torta","sum.cake": "Torta","sum.kg": "Težina","sum.date": "Datum","sum.text": "Natpis","sum.del": "Preuzimanje","sum.total": "Ukupno","sum.adv": "Avans 30%:","sum.sec": "Zaštita od spama i lažnih porudžbina: porudžbina važi tek posle avansa.","sum.ship": "Dostava","sum.pick": "Lično","sum.at": "u","foot.hours": "Radno vreme: svaki dan 9–20 h","foot.demo": "Demo stranica, izmišljeni podaci","foot.loc": "Poslastičarnica · Beograd","per.kg": "/ kg","pieces": "Oko {a}–{b} parčića","e.date.req": "Izaberite datum.","e.date.range": "Najkraći rok je 48 sati, najduži 90 dana.","e.name": "Unesite ime.","e.phone": "Unesite mobilni broj, npr. 064 123 4567.","e.addr": "Unesite adresu dostave.","e.photo": "Slika mora biti JPG ili PNG do 5 MB.","e.server": "Greška na serveru. Pokušajte ponovo ili nas pozovite.","e.net": "Nema veze sa serverom. Proverite internet i pokušajte ponovo.", "e.cake": "Izaberite tortu.", "e.kg": "Neispravna težina.", "e.time": "Neispravno vreme.", "e.429": "Previše porudžbina. Pokušajte kasnije.", "e.403": "Provera nije uspela. Osvežite stranicu i pokušajte ponovo."},"en": {"title": "Mrvica — custom cakes to order","nav.cakes": "Cakes","nav.how": "How to order","nav.order": "Order","nav.cta": "Order a cake","hero.h1": "Custom cakes for your special day","hero.p": "Pick a cake, a date and an inscription. Send your order in a minute and we'll confirm it on Viber.","hero.cta1": "Order online","hero.cta2": "See the cakes","fact.1": "minimum notice","fact.2": "as you like","fact.3": "advance secures the order","hero.art": "Illustration of a cake with raspberries and candles","cakes.h": "Our cakes","cakes.p": "Click a cake and it goes straight into your order. Prices are per kilogram.","cakes.demo": "Demo: a fictional bakery, cakes and prices are examples.","how.h": "How to order","how.1b": "Fill in the form","how.1s": "Cake, date, weight, inscription and a reference photo if you have one.","how.2b": "Get a confirmation","how.2s": "We reach out on Viber within an hour with the advance payment details.","how.3b": "Pay the advance","how.3s": "30% upfront and the cake is yours. The rest is paid at pickup.","ord.h": "Order","ord.p": "Fields marked with an asterisk are required. Minimum notice is 48 hours.","f.cake": "Cake *","f.date": "Pickup date *","f.time": "Time *","f.kg": "Weight:","f.text": "Inscription on the cake","f.text.ph": "Happy birthday, Mila!","f.chars": "characters","f.photo": "Reference photo","f.prev": "Photo preview","f.photo.h": "JPG or PNG, up to 5 MB. Optional.","f.del": "Pickup *","f.pick": "Pickup at the shop","f.ship": "Delivery","f.addr": "Delivery address *","f.addr.ph": "Street and number, floor, apartment","f.name": "Full name *","f.phone": "Phone (Viber) *","f.note": "Notes","f.note.ph": "Allergies, colors, birthday theme…","f.send": "Send order","f.sending": "Sending…","res.h": "Order received","res.no": "Order number","res.p": "We'll send the confirmation and advance payment details to your number on Viber. This is the message the baker receives (in Serbian):","res.viber": "Viber · Mrvica orders","res.copy": "Copy message","res.copied": "Copied","res.nocopy": "Copying not allowed","res.again": "New order","sum.h": "Your cake","sum.cake": "Cake","sum.kg": "Weight","sum.date": "Date","sum.text": "Inscription","sum.del": "Pickup","sum.total": "Total","sum.adv": "Advance 30%:","sum.sec": "Protection against spam and fake orders: an order is binding only after the advance payment.","sum.ship": "Delivery","sum.pick": "Pickup","sum.at": "at","foot.hours": "Opening hours: every day 9–20","foot.demo": "Demo page, fictional data","foot.loc": "Bakery · Belgrade","per.kg": "/ kg","pieces": "About {a}–{b} slices","e.date.req": "Choose a date.","e.date.range": "Minimum notice is 48 hours, maximum 90 days.","e.name": "Enter your name.","e.phone": "Enter a mobile number, e.g. 064 123 4567.","e.addr": "Enter the delivery address.","e.photo": "The photo must be a JPG or PNG up to 5 MB.","e.server": "Server error. Please try again or call us.","e.net": "No connection to the server. Check your internet and try again.","e.cake": "Choose a cake.","e.kg": "Invalid weight.","e.time": "Invalid time.","e.429": "Too many orders. Please try again later.","e.403": "Verification failed. Refresh the page and try again."}};
let lang="sr";
try{const s=localStorage.getItem("lang");lang=s==="en"||s==="sr"?s:(/^en\b/i.test(navigator.language||"")?"en":"sr")}catch{}
const T=(k,v={})=>String(I18N[lang][k]??I18N.sr[k]??k).replace(/\{(\w+)\}/g,(_,n)=>v[n]);
const cn=k=>(lang==="en"&&k.n_en)||k.n,cd=k=>(lang==="en"&&k.d_en)||k.d;
function applyLang(){
 document.documentElement.lang=lang==="en"?"en":"sr-Latn";document.title=T("title");
 document.querySelectorAll("[data-i18n]").forEach(e=>{e.textContent=T(e.dataset.i18n)});
 document.querySelectorAll("[data-i18n-attr]").forEach(e=>{const[a,k]=e.dataset.i18nAttr.split(":");e.setAttribute(a,T(k))});
 document.querySelectorAll(".lang button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.lang===lang));
}
const cfg={fee:500,adv:.3,lead:2,ahead:90,open:9,close:19,api:false,sitekey:""};
function render(){
$("cakes").innerHTML=cakes.map(k=>`<button type="button" class="cake" data-id="${esc(k.id)}" aria-pressed="false">${art(k.c.map(x=>/^#[0-9a-f]{3,8}$/i.test(x)?x:"#ccc"))}<h3>${esc(cn(k))}</h3><p>${esc(cd(k))}</p><div class="pr">${fmt(k.p)} ${T("per.kg")}</div></button>`).join("");
$("cake").innerHTML=cakes.map(k=>`<option value="${esc(k.id)}">${esc(cn(k))} — ${fmt(k.p)}/kg</option>`).join("");
$("time").innerHTML=Array.from({length:cfg.close-cfg.open+1},(_,i)=>`<option>${pad(cfg.open+i)}:00</option>`).join("");
const minD=new Date();minD.setDate(minD.getDate()+cfg.lead);
const maxD=new Date();maxD.setDate(maxD.getDate()+cfg.ahead);
$("date").min=ymd(minD);$("date").max=ymd(maxD);
}
const pad=n=>String(n).padStart(2,"0");
const ymd=d=>`${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
const human=s=>{if(!s)return"—";const [y,m,d]=s.split("-");return`${d}.${m}.${y}.`};

const cur=()=>cakes.find(k=>k.id===$("cake").value)||cakes[0];
const ship=()=>$("d-ship").checked;
const total=()=>Math.ceil(cur().p*+$("kg").value)+(ship()?cfg.fee:0);

function sync(){
 const k=cur(),kg=+$("kg").value;
 document.querySelectorAll(".cake").forEach(b=>b.setAttribute("aria-pressed",b.dataset.id===k.id));
 $("kgv").textContent=String(kg).replace(".",",");
 $("kgh").textContent=T("pieces",{a:Math.round(kg*8),b:Math.round(kg*10)});
 $("tc").textContent=$("text").value.length;
 $("addr-w").hidden=!ship();
 $("s-cake").textContent=cn(k);
 $("s-kg").textContent=String(kg).replace(".",",")+" kg";
 $("s-date").textContent=$("date").value?human($("date").value)+" "+T("sum.at")+" "+$("time").value:"—";
 $("s-text").textContent=$("text").value.trim()||"—";
 $("s-del").textContent=ship()?T("sum.ship"):T("sum.pick");
 $("s-tot").textContent=fmt(total());
 $("s-adv").textContent=fmt(Math.ceil(total()*cfg.adv/10)*10);
}

$("cakes").addEventListener("click",e=>{const b=e.target.closest(".cake");if(!b)return;$("cake").value=b.dataset.id;sync();$("poruci").scrollIntoView({behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"})});
$("f").addEventListener("input",sync);$("f").addEventListener("change",sync);

$("photo").addEventListener("change",()=>{
 const f=$("photo").files[0],img=$("prev");$("e-photo").textContent="";
 if(!f){img.style.display="none";return}
 if(!/^image\//.test(f.type)||f.size>5*1024*1024){$("e-photo").textContent=T("e.photo");$("photo").value="";img.style.display="none";return}
 img.src=URL.createObjectURL(f);img.style.display="block";
});

const setErr=(id,m)=>{$("e-"+id).textContent=m;return !m};
function validate(){
 let ok=true;
 const d=$("date").value;
 ok&=setErr("date",!d?T("e.date.req"):(d<$("date").min||d>$("date").max)?T("e.date.range"):"");
 ok&=setErr("name",$("name").value.trim().length<2?T("e.name"):"");
 const ph=$("phone").value.replace(/[\s\-\/()]/g,"");
 ok&=setErr("phone",/^(\+381|0)6\d{7,8}$/.test(ph)?"":T("e.phone"));
 ok&=setErr("addr",ship()&&$("addr").value.trim().length<5?T("e.addr"):"");
 return !!ok;
}

let last="",busy=false;
function showResult(no,msg){
 last=msg;$("rno").textContent=no;$("rmsg").textContent=msg;
 $("f").hidden=true;$("res").classList.add("on");$("res").scrollIntoView({block:"start"});
}
function demoMessage(no){
 const k=cur();
 return [
  `Nova porudžbina ${no}`,
  `Torta: ${k.n}, ${String($("kg").value).replace(".",",")} kg`,
  `Datum: ${human($("date").value)} u ${$("time").value}`,
  `Natpis: ${$("text").value.trim()||"bez natpisa"}`,
  `Slika primera: ${$("photo").files[0]?"priložena":"nema"}`,
  `Preuzimanje: ${ship()?"dostava, "+$("addr").value.trim():"lično u radnji"}`,
  `Kupac: ${$("name").value.trim()}, ${$("phone").value.trim()}`,
  $("note").value.trim()?`Napomena: ${$("note").value.trim()}`:"",
  `Ukupno: ${fmt(total())}, avans ${$("s-adv").textContent}`,
  `Status: čeka avans`
 ].filter(Boolean).join("\n");
}
const SRV_KEYS={cake:"e.cake",kg:"e.kg",time:"e.time",name:"e.name",phone:"e.phone",addr:"e.addr",photo:"e.photo",date:"e.date.range","429":"e.429","403":"e.403"};
const srv=(k,m)=>lang==="sr"||!SRV_KEYS[k]?m:T(SRV_KEYS[k]);
async function send(){
 const ctl=new AbortController(),tm=setTimeout(()=>ctl.abort(),20000);
 try{
  const r=await fetch("/api/order",{method:"POST",body:new FormData($("f")),signal:ctl.signal});
  const j=await r.json().catch(()=>({}));
  if(r.ok&&j.ok)return showResult(j.no,j.message);
  if(r.status===422&&j.errors){for(const[k,m]of Object.entries(j.errors)){const e=$("e-"+k);(e||$("e-form")).textContent=srv(k,m)}return}
  $("e-form").textContent=srv(String(r.status),j.error)||T("e.server");
 }catch{$("e-form").textContent=T("e.net")}
 finally{clearTimeout(tm);if(window.turnstile&&cfg.sitekey)turnstile.reset("#ts")}
}
$("f").addEventListener("submit",async e=>{
 e.preventDefault();if(busy)return;
 $("e-form").textContent="";
 if(!validate()){const f=document.querySelector("form .err:not(:empty)");f&&f.previousElementSibling?.focus();return}
 if(!cfg.api){const no="MR-"+Date.now().toString().slice(-6);return showResult(no,demoMessage(no))}
 busy=true;$("send").disabled=true;$("send").textContent=T("f.sending");
 await send();
 busy=false;$("send").disabled=false;$("send").textContent=T("f.send");
});

$("copy").addEventListener("click",async()=>{try{await navigator.clipboard.writeText(last);$("copy").textContent=T("res.copied")}catch{$("copy").textContent=T("res.nocopy")}setTimeout(()=>$("copy").textContent=T("res.copy"),1600)});
$("again").addEventListener("click",()=>{$("f").reset();$("prev").style.display="none";document.querySelectorAll(".err").forEach(x=>x.textContent="");$("res").classList.remove("on");$("f").hidden=false;sync();$("f").scrollIntoView({block:"start"})});

function setLang(l){
 lang=l;try{localStorage.setItem("lang",l)}catch{}
 const sel=$("cake").value;applyLang();render();$("cake").value=sel;sync();
 if(window.turnstile&&cfg.sitekey)turnstile.reset("#ts");
}
document.querySelector(".lang").addEventListener("click",e=>{const b=e.target.closest("button[data-lang]");if(b&&b.dataset.lang!==lang)setLang(b.dataset.lang)});

applyLang();render();sync();
(async()=>{
 try{
  const r=await fetch("/api/config",{headers:{Accept:"application/json"}});
  if(!r.ok||!(r.headers.get("content-type")||"").includes("json"))return;
  const c=await r.json();if(!Array.isArray(c.cakes)||!c.cakes.length)return;
  const sel=$("cake").value;
  cakes=c.cakes;Object.assign(cfg,{api:true,sitekey:c.sitekey||"",fee:c.deliveryFee,adv:c.advanceRatio,lead:c.minLeadDays,ahead:c.maxDaysAhead,open:c.openHour,close:c.closeHour});
  $("fee").textContent=cfg.fee;
  applyLang();render();if(cakes.some(k=>k.id===sel))$("cake").value=sel;sync();
  document.querySelectorAll(".demo").forEach(x=>x.remove());
  if(cfg.sitekey){const sc=document.createElement("script");sc.src="https://challenges.cloudflare.com/turnstile/v0/api.js?onload=tsReady&render=explicit";sc.async=true;window.tsReady=()=>turnstile.render("#ts",{sitekey:cfg.sitekey,language:lang==="en"?"en":"sr"});document.head.appendChild(sc)}
 }catch{}
})();
}
