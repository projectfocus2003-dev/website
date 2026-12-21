// Impressum- und Datenschutz-Seite: übernimmt das Aussehen aus index.html
// und den Text aus content/rechtliches.json (bearbeitbar im Editor).
{
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const link=s=>esc(s).replace(/https?:\/\/[^\s<]+[^\s<.,;:!?)]/g,u=>`<a href="${u}" target="_blank" rel="noopener">${u}</a>`);
const fmt=t=>String(t||'').trim().split(/\n\s*\n/).map(b=>b.startsWith('## ')?`<h2>${esc(b.slice(3).trim())}</h2>`:`<p>${link(b)}</p>`).join('');
const k=document.body.dataset.text,m=document.getElementById('m');
Promise.all([
  fetch('index.html').then(r=>r.text()).catch(()=>''),
  fetch('content/site.json').then(r=>r.json()).catch(()=>({})),
  fetch('content/rechtliches.json').then(r=>r.json())
]).then(([html,site,t])=>{
  const st=new DOMParser().parseFromString(html,'text/html').querySelector('style');
  if(st)document.head.appendChild(st);
  const extra=document.createElement('style');
  extra.textContent='.r{max-width:60ch}.r h1{font-size:inherit;font-weight:700;margin:0 0 32px}.r h2{font-size:inherit;font-weight:700;margin:32px 0 8px}.r p{white-space:pre-line;margin:0 0 12px}.r a{text-decoration:underline;text-underline-offset:3px;overflow-wrap:anywhere}';
  document.head.appendChild(extra);
  document.getElementById('name').textContent=site.name||'';
  m.innerHTML=`<h1>${esc(document.body.dataset.title)}</h1>${fmt(t[k])}`;
}).catch(()=>{m.textContent='Inhalte konnten nicht geladen werden.'});
}
