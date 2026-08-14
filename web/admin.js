/* ==========================================================================
   Nodir Biologiya — admin panel
   ========================================================================== */

const TG = window.Telegram?.WebApp;
let TOKEN = localStorage.getItem('nb_token') || '';
let MAVZULAR = [], joriyMavzu = null;

if (TG) {
  TG.ready(); TG.expand();
  try { TG.setHeaderColor('#065f46'); } catch(e){}
  if (TG.colorScheme === 'dark') document.body.classList.add('dark');
}

const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g,
  c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pul = n => (n || 0).toLocaleString('ru-RU').replace(/ /g, ' ');
const vaqt = s => s ? `${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}` : '—';
const sana = s => s ? s.slice(0, 16).replace('T', ' ') : '—';
const titra = t => { try { TG?.HapticFeedback?.impactOccurred(t || 'light'); } catch(e){} };

let tv;
function toast(m, tur = '') {
  const t = $('#toast'); t.textContent = m; t.className = 'toast kor ' + tur;
  clearTimeout(tv); tv = setTimeout(() => t.className = 'toast', 3200);
}
function modalOch(h) {
  $('#modal').innerHTML = '<div class="modal-dast"></div>' + h;
  $('#modalFon').classList.add('kor');
}
function modalYop() { $('#modalFon').classList.remove('kor'); }

async function api(yol, s = {}) {
  const h = s.headers || {};
  if (TOKEN) h['Authorization'] = 'Bearer ' + TOKEN;
  if (s.body && !(s.body instanceof FormData)) h['Content-Type'] = 'application/json';
  const r = await fetch('/api' + yol, { ...s, headers: h });
  let d = {}; try { d = await r.json(); } catch(e){}
  if (r.status === 401) { location.href = '/'; throw new Error('Kiring'); }
  if (r.status === 403) throw new Error('Ruxsat yo\'q');
  if (!r.ok) throw new Error(d.xato || 'Xatolik');
  return d;
}
const post = (y, o) => api(y, { method: 'POST', body: JSON.stringify(o || {}) });
const put  = (y, o) => api(y, { method: 'PUT',  body: JSON.stringify(o || {}) });
const del  = y => api(y, { method: 'DELETE' });

const bosh = (i, n, m) =>
  `<div class="bosh"><div class="bosh-ikon">${i}</div><h3>${esc(n)}</h3>
   <p>${esc(m)}</p></div>`;
const yuk = '<div class="yuklanmoqda"><div class="spinner"></div></div>';

const SAHIFA = {
  stat: ['Statistika', 'Umumiy ko\'rsatkichlar'],
  mavzular: ['Mavzular', 'Kurslarni boshqarish'],
  bannerlar: ['Bannerlar', 'Katalog tepasidagi reklama karuseli'],
  videolar: ['Videolar', 'Darslarni mavzuga biriktirish'],
  tolovlar: ['To\'lovlar', 'Cheklarni tasdiqlash'],
  oquvchilar: ['O\'quvchilar', 'Hisoblar va kirish huquqi'],
  xavfsizlik: ['Xavfsizlik', 'Himoya va shubhali faollik']
};

function korsat(nom, btn) {
  document.querySelectorAll('.bolim').forEach(b => b.classList.remove('faol'));
  $('#b' + nom[0].toUpperCase() + nom.slice(1)).classList.add('faol');
  document.querySelectorAll('#tablar button').forEach(b => b.classList.remove('faol'));
  if (btn) btn.classList.add('faol');
  const [s, t] = SAHIFA[nom]; $('#sahifaNom').textContent = s;
  $('#sahifaTavsif').textContent = t;
  window.scrollTo({ top: 0, behavior: 'smooth' });
  ({ stat: statYukla, mavzular: mavzularYukla, bannerlar: bannerlarYukla,
     videolar: videolarYukla, tolovlar: tolovlarYukla, oquvchilar: oquvchilarYukla,
     xavfsizlik: xavfsizlikYukla })[nom]();
}

/* ==========================================================================
   STATISTIKA
   ========================================================================== */

async function statYukla() {
  const el = $('#bStat'); el.innerHTML = yuk;
  try {
    const { stat: s, top } = await api('/admin/stat');
    el.innerHTML = `
      <div class="stat-grid">
        <div class="stat"><div class="stat-qiymat">${pul(s.daromad)}</div>
          <div class="stat-nom">Jami daromad, so'm</div></div>
        <div class="stat"><div class="stat-qiymat">${pul(s.bugun_daromad)}</div>
          <div class="stat-nom">Bugungi daromad</div></div>
        <div class="stat"><div class="stat-qiymat">${s.userlar}</div>
          <div class="stat-nom">O'quvchilar (+${s.bugun_yangi} bugun)</div></div>
        <div class="stat"><div class="stat-qiymat">${s.sotuvlar}</div>
          <div class="stat-nom">Sotuvlar</div></div>
        <div class="stat"><div class="stat-qiymat">${s.mavzular}</div>
          <div class="stat-nom">Mavzular</div></div>
        <div class="stat"><div class="stat-qiymat">${s.videolar}</div>
          <div class="stat-nom">Video darslar</div></div>
        <div class="stat"><div class="stat-qiymat">${s.bugun_korish}</div>
          <div class="stat-nom">Bugun ko'rilgan</div></div>
        <div class="stat"><div class="stat-qiymat">${s.faol_kirish}</div>
          <div class="stat-nom">Faol kirish huquqi</div></div>
      </div>

      ${s.kutmoqda ? `<div class="xabar ogoh" style="margin-top:14px">
        <span>⏳</span><span><b>${s.kutmoqda} ta to'lov</b> tasdiqlashni kutmoqda.
        «To'lovlar» bo'limiga o'ting.</span></div>` : ''}

      <div class="bolim-sarlavha"><h2>Eng ko'p sotilgan</h2></div>
      ${top.filter(t => t.sotuv).length ? top.filter(t => t.sotuv).map(t => `
        <div class="qatorcha"><div class="qatorcha-info">
          <div class="qatorcha-nom">${esc(t.nom)}</div>
          <div class="qatorcha-meta">${t.sotuv} ta sotuv</div></div>
          <div class="narx">${pul(t.daromad)}</div></div>`).join('')
        : bosh('📊', 'Hali sotuv yo\'q', 'Birinchi sotuvdan keyin shu yerda ko\'rinadi.')}`;
    $('#rozetka').textContent = s.kutmoqda ? ` (${s.kutmoqda})` : '';
  } catch (e) { el.innerHTML = bosh('⚠️', 'Xatolik', e.message); }
}

/* ==========================================================================
   MAVZULAR
   ========================================================================== */

const EMOJILAR = ['🧬','🔬','🧫','🦠','🌱','🍃','🫀','🧠','🩸','🐁','🌡️','⚗️','📗','🧪'];

async function mavzularYukla() {
  const el = $('#bMavzular'); el.innerHTML = yuk;
  try {
    const { mavzular } = await api('/admin/mavzular');
    MAVZULAR = mavzular;
    el.innerHTML = `
      <button class="btn" onclick="mavzuForma()">➕ Yangi mavzu qo'shish</button>
      <div class="bolim-sarlavha"><h2>Mavzular</h2>
        <span class="soni">${mavzular.length} ta</span></div>
      ${mavzular.length ? mavzular.map(m => `
        <div class="qatorcha">
          <div class="kurs-ikon" style="width:42px;height:42px;flex:0 0 42px;
               font-size:20px;border-radius:11px">${esc(m.emoji)}</div>
          <div class="qatorcha-info">
            <div class="qatorcha-nom">${esc(m.nom)}
              ${!m.faol ? '<span class="belgi kutmoqda">Yashirin</span>' : ''}</div>
            <div class="qatorcha-meta">${pul(m.narx)} so'm · ${m.video_soni} dars
              ${m.jami_daqiqa ? ' · ' + m.jami_daqiqa + ' daq' : ''}</div>
          </div>
          <div class="amallar">
            <button class="ikon-btn" onclick='mavzuForma(${JSON.stringify(m)})'>✏️</button>
            <button class="ikon-btn" onclick="mavzuOchir(${m.id},'${esc(m.nom)}')">🗑</button>
          </div>
        </div>`).join('')
        : bosh('🧫', 'Mavzu yo\'q', 'Birinchi mavzuni qo\'shing.')}`;
  } catch (e) { el.innerHTML = bosh('⚠️', 'Xatolik', e.message); }
}

function mavzuForma(m) {
  m = m || { id: 0, nom: '', tavsif: '', narx: 0, emoji: '🧬', tartib: 0, faol: 1 };
  modalOch(`
    <h3>${m.id ? 'Mavzuni tahrirlash' : 'Yangi mavzu'}</h3>
    <div class="maydon"><label>Mavzu nomi</label>
      <input id="mNom" value="${esc(m.nom)}" placeholder="Molekulyar biologiya"></div>
    <div class="maydon"><label>Tavsif</label>
      <textarea id="mTavsif" placeholder="Kurs nima haqida, kimga mo'ljallangan"
        >${esc(m.tavsif)}</textarea></div>
    <div class="qator">
      <div class="maydon"><label>Narx (so'm)</label>
        <input id="mNarx" type="number" value="${m.narx}" placeholder="0">
        <div class="yordam">0 = bepul</div></div>
      <div class="maydon"><label>Tartib</label>
        <input id="mTartib" type="number" value="${m.tartib}"></div>
    </div>
    <div class="maydon"><label>Belgi</label>
      <div style="display:flex;gap:7px;flex-wrap:wrap">
        ${EMOJILAR.map(e => `<button type="button" class="ikon-btn emoji-tanlov
          ${e === m.emoji ? 'faol' : ''}" data-e="${e}"
          onclick="emojiTanla(this)" style="font-size:18px;${e === m.emoji
            ? 'border-color:var(--brand);background:rgba(16,185,129,.12)' : ''}"
          >${e}</button>`).join('')}
      </div>
      <input type="hidden" id="mEmoji" value="${esc(m.emoji)}"></div>
    <div class="maydon">
      <label style="display:flex;align-items:center;gap:9px;cursor:pointer">
        <input type="checkbox" id="mFaol" ${m.faol ? 'checked' : ''}
               style="width:19px;height:19px">
        <span>O'quvchilarga ko'rinsin</span></label></div>
    <button class="btn" onclick="mavzuSaqla(${m.id})">Saqlash</button>`);
}

function emojiTanla(b) {
  document.querySelectorAll('.emoji-tanlov').forEach(x => {
    x.style.borderColor = 'var(--border)'; x.style.background = 'var(--bg-2)';
  });
  b.style.borderColor = 'var(--brand)';
  b.style.background = 'rgba(16,185,129,.12)';
  $('#mEmoji').value = b.dataset.e;
}

async function mavzuSaqla(id) {
  const d = {
    nom: $('#mNom').value.trim(), tavsif: $('#mTavsif').value.trim(),
    narx: +$('#mNarx').value || 0, tartib: +$('#mTartib').value || 0,
    emoji: $('#mEmoji').value, faol: $('#mFaol').checked ? 1 : 0
  };
  if (!d.nom) { toast('Mavzu nomini yozing', 'xato'); return; }
  try {
    id ? await put('/admin/mavzu/' + id, d) : await post('/admin/mavzu', d);
    modalYop(); toast('Saqlandi', 'ok'); titra('medium'); mavzularYukla();
  } catch (e) { toast(e.message, 'xato'); }
}

async function mavzuOchir(id, nom) {
  modalOch(`
    <h3>Mavzu o'chirilsinmi?</h3>
    <p style="font-size:14px;color:var(--text-2);line-height:1.6">
      <b>${esc(nom)}</b> va uning barcha darslari o'chadi.
      Sotib olganlar ham kirishni yo'qotadi. Bu amalni qaytarib bo'lmaydi.</p>
    <button class="btn xavf" onclick="mavzuOchirTasdiq(${id})">Ha, o'chirilsin</button>
    <button class="btn ikkilamchi" style="margin-top:9px" onclick="modalYop()">Bekor</button>`);
}
async function mavzuOchirTasdiq(id) {
  try { await del('/admin/mavzu/' + id); modalYop(); toast('O\'chirildi', 'ok');
        mavzularYukla(); } catch (e) { toast(e.message, 'xato'); }
}

/* ==========================================================================
   BANNERLAR (reklama)
   ========================================================================== */

async function bannerlarYukla() {
  const el = $('#bBannerlar'); el.innerHTML = yuk;
  try {
    const { bannerlar } = await api('/admin/bannerlar');
    el.innerHTML = `
      <div class="xabar info">
        <span>💡</span><span>Bu rasmlar o'quvchi ilovasida <b>Kurslar</b> sahifasi
        tepasida karusel sifatida chiqadi. Bosilsa «Batafsil» havolasiga o'tadi.
        Bir nechta banner qo'shsangiz, o'quvchi ularni surib ko'radi.</span></div>
      <button class="btn" onclick="bannerForma()">➕ Yangi banner qo'shish</button>
      <div class="bolim-sarlavha"><h2>Bannerlar</h2>
        <span class="soni">${bannerlar.length} ta</span></div>
      ${bannerlar.length ? bannerlar.map(b => `
        <div class="qatorcha">
          <div style="width:64px;height:40px;flex:0 0 64px;border-radius:9px;
               background-image:url('/bannerlar/${esc(b.rasm)}');background-size:cover;
               background-position:center;background-color:var(--border)"></div>
          <div class="qatorcha-info">
            <div class="qatorcha-nom">${b.havola
              ? esc(b.havola.length > 34 ? b.havola.slice(0, 32) + '…' : b.havola)
              : '<span class="kichik-matn">Havola yo\'q</span>'}
              ${!b.faol ? '<span class="belgi kutmoqda">Yashirin</span>' : ''}</div>
            <div class="qatorcha-meta">tartib ${b.tartib}</div>
          </div>
          <div class="amallar">
            <button class="ikon-btn" onclick='bannerForma(${JSON.stringify(b)})'>✏️</button>
            <button class="ikon-btn" onclick="bannerOchir(${b.id})">🗑</button>
          </div>
        </div>`).join('')
        : bosh('🖼', 'Banner yo\'q', 'Reklama uchun birinchi rasmni qo\'shing.')}`;
  } catch (e) { el.innerHTML = bosh('⚠️', 'Xatolik', e.message); }
}

function bannerForma(b) {
  const yangi = !b;
  b = b || { id: 0, havola: '', tartib: 0, faol: 1 };
  modalOch(`
    <h3>${yangi ? 'Yangi banner' : 'Bannerni tahrirlash'}</h3>
    ${yangi ? `
    <div class="maydon"><label>Rasm</label>
      <input id="bnRasm" type="file" accept="image/*">
      <div class="yordam">Kenglik balandlikdan katta rasm yaxshiroq ko'rinadi (masalan 16:7)</div>
    </div>` : `<div class="maydon"><label>Rasm</label>
      <div style="height:100px;border-radius:11px;background-size:cover;
           background-position:center;background-color:var(--border);
           background-image:url('/bannerlar/${esc(b.rasm)}')"></div>
      <div class="yordam">Rasmni almashtirish uchun bannerni o'chirib qayta qo'shing</div></div>`}
    <div class="maydon"><label>Havola (bosilganda ochiladi)</label>
      <input id="bnHavola" value="${esc(b.havola || '')}" placeholder="https://...">
      <div class="yordam">Bo'sh qoldirsangiz «Batafsil» tugmasi chiqmaydi</div></div>
    <div class="maydon"><label>Tartib</label>
      <input id="bnTartib" type="number" value="${b.tartib}"></div>
    ${!yangi ? `
    <div class="maydon">
      <label style="display:flex;align-items:center;gap:9px;cursor:pointer">
        <input type="checkbox" id="bnFaol" ${b.faol ? 'checked' : ''}
               style="width:19px;height:19px">
        <span>O'quvchilarga ko'rinsin</span></label></div>` : ''}
    <button class="btn" onclick="bannerSaqla(${b.id})">Saqlash</button>`);
}

async function bannerSaqla(id) {
  const havola = $('#bnHavola').value.trim();
  const tartib = +$('#bnTartib').value || 0;
  try {
    if (!id) {
      const f = $('#bnRasm').files[0];
      if (!f) { toast('Rasm tanlang', 'xato'); return; }
      if (f.size > 10 * 1024 * 1024) { toast('Rasm 10 MB dan katta', 'xato'); return; }
      const fd = new FormData();
      fd.append('rasm', f); fd.append('havola', havola); fd.append('tartib', tartib);
      await api('/admin/banner', { method: 'POST', body: fd });
    } else {
      await put('/admin/banner/' + id,
        { havola, tartib, faol: $('#bnFaol').checked ? 1 : 0 });
    }
    modalYop(); toast('Saqlandi', 'ok'); titra('medium'); bannerlarYukla();
  } catch (e) { toast(e.message, 'xato'); }
}

function bannerOchir(id) {
  modalOch(`
    <h3>Banner o'chirilsinmi?</h3>
    <p style="font-size:14px;color:var(--text-2)">Bu amalni qaytarib bo'lmaydi.</p>
    <button class="btn xavf" onclick="bannerOchirTasdiq(${id})">Ha, o'chirilsin</button>
    <button class="btn ikkilamchi" style="margin-top:9px" onclick="modalYop()">Bekor</button>`);
}
async function bannerOchirTasdiq(id) {
  try { await del('/admin/banner/' + id); modalYop(); toast('O\'chirildi', 'ok');
        bannerlarYukla(); } catch (e) { toast(e.message, 'xato'); }
}

/* ==========================================================================
   VIDEOLAR
   ========================================================================== */

async function videolarYukla() {
  const el = $('#bVideolar'); el.innerHTML = yuk;
  try {
    if (!MAVZULAR.length) MAVZULAR = (await api('/admin/mavzular')).mavzular;
    if (!MAVZULAR.length) {
      el.innerHTML = bosh('🧫', 'Avval mavzu qo\'shing',
        'Video biriktirish uchun kamida bitta mavzu kerak.');
      return;
    }
    joriyMavzu = joriyMavzu || MAVZULAR[0].id;
    el.innerHTML = `
      <div class="xabar info">
        <span>💡</span><span>Videoni <b>botga tashlang</b> — u kutubxonaga tushadi.
        Keyin shu yerdan mavzuga biriktirasiz.</span></div>
      <div class="maydon"><label>Mavzuni tanlang</label>
        <select id="vMavzu" onchange="joriyMavzu=+this.value;videoRoyxat()">
          ${MAVZULAR.map(m => `<option value="${m.id}"
            ${m.id === joriyMavzu ? 'selected' : ''}>${esc(m.emoji)} ${esc(m.nom)}
            (${m.video_soni})</option>`).join('')}
        </select></div>
      <button class="btn" onclick="videoForma()">➕ Dars qo'shish</button>
      <div id="videoRoyxati" style="margin-top:16px">${yuk}</div>`;
    videoRoyxat();
  } catch (e) { el.innerHTML = bosh('⚠️', 'Xatolik', e.message); }
}

async function videoRoyxat() {
  const el = $('#videoRoyxati'); el.innerHTML = yuk;
  try {
    const { videolar } = await api('/admin/videolar/' + joriyMavzu);
    el.innerHTML = `
      <div class="bolim-sarlavha"><h2>Darslar</h2>
        <span class="soni">${videolar.length} ta</span></div>
      ${videolar.length ? videolar.map((v, i) => `
        <div class="qatorcha">
          <div class="dars-raqam">${i + 1}</div>
          <div class="qatorcha-info">
            <div class="qatorcha-nom">${esc(v.nom)}
              ${v.bepul ? '<span class="belgi bepul">Bepul</span>' : ''}</div>
            <div class="qatorcha-meta">${vaqt(v.davomiylik)} · tartib ${v.tartib}</div>
          </div>
          <div class="amallar">
            <button class="ikon-btn" onclick='videoForma(${JSON.stringify(v)})'>✏️</button>
            <button class="ikon-btn" onclick="videoOchir(${v.id})">🗑</button>
          </div>
        </div>`).join('')
        : bosh('🎬', 'Dars yo\'q', 'Botga video tashlab, shu yerga qo\'shing.')}`;
  } catch (e) { el.innerHTML = bosh('⚠️', 'Xatolik', e.message); }
}

async function videoForma(v) {
  const yangi = !v;
  v = v || { id: 0, nom: '', tavsif: '', tartib: 0, bepul: 0, davomiylik: 0 };
  let kutubxona = [];
  if (yangi) {
    try { kutubxona = (await api('/admin/kutubxona?bosh=1')).kutubxona; } catch(e){}
  }
  modalOch(`
    <h3>${yangi ? 'Yangi dars' : 'Darsni tahrirlash'}</h3>
    ${yangi ? (kutubxona.length ? `
      <div class="maydon"><label>Kutubxonadan video tanlang</label>
        <select id="vFile" onchange="videoNomTold(this)">
          <option value="">— tanlang —</option>
          ${kutubxona.map(k => `<option value="${esc(k.file_id)}"
            data-nom="${esc(k.nom)}" data-dav="${k.davomiylik}"
            data-tur="${esc(k.file_type)}">${esc(k.nom)} (${vaqt(k.davomiylik)})
            </option>`).join('')}
        </select>
        <div class="yordam">${kutubxona.length} ta biriktirilmagan video bor</div></div>`
      : `<div class="xabar ogoh"><span>📭</span><span>Kutubxona bo'sh.
         Avval <b>botga video tashlang</b> — u avtomatik shu yerga tushadi.</span></div>
         <input type="hidden" id="vFile" value="">`) : ''}
    <div class="maydon"><label>Dars nomi</label>
      <input id="vNom" value="${esc(v.nom)}" placeholder="1-dars. Nuklein kislotalar"></div>
    <div class="maydon"><label>Qisqa izoh</label>
      <input id="vTavsif" value="${esc(v.tavsif)}" placeholder="Nima o'rganiladi"></div>
    <div class="qator">
      <div class="maydon"><label>Tartib</label>
        <input id="vTartib" type="number" value="${v.tartib}"></div>
      <div class="maydon"><label>Davomiyligi (sek)</label>
        <input id="vDav" type="number" value="${v.davomiylik}"></div>
    </div>
    <div class="maydon">
      <label style="display:flex;align-items:center;gap:9px;cursor:pointer">
        <input type="checkbox" id="vBepul" ${v.bepul ? 'checked' : ''}
               style="width:19px;height:19px">
        <span>Bepul — sotib olmasdan ko'rish mumkin</span></label>
      <div class="yordam">Birinchi darsni bepul qilish sotuvni oshiradi</div></div>
    <button class="btn" onclick="videoSaqla(${v.id})">Saqlash</button>`);
}

function videoNomTold(sel) {
  const o = sel.selectedOptions[0];
  if (!o || !o.value) return;
  if (!$('#vNom').value) $('#vNom').value = o.dataset.nom || '';
  if (!+$('#vDav').value) $('#vDav').value = o.dataset.dav || 0;
}

async function videoSaqla(id) {
  const d = {
    mavzu_id: joriyMavzu, nom: $('#vNom').value.trim(),
    tavsif: $('#vTavsif').value.trim(), tartib: +$('#vTartib').value || 0,
    davomiylik: +$('#vDav').value || 0, bepul: $('#vBepul').checked ? 1 : 0
  };
  if (!id) {
    const sel = $('#vFile');
    d.file_id = sel?.value || '';
    d.file_type = sel?.selectedOptions?.[0]?.dataset.tur || 'video';
    if (!d.file_id) { toast('Kutubxonadan video tanlang', 'xato'); return; }
  }
  if (!d.nom) { toast('Dars nomini yozing', 'xato'); return; }
  try {
    id ? await put('/admin/video/' + id, d) : await post('/admin/video', d);
    modalYop(); toast('Saqlandi', 'ok'); titra('medium');
    MAVZULAR = []; videoRoyxat();
  } catch (e) { toast(e.message, 'xato'); }
}

async function videoOchir(id) {
  try { await del('/admin/video/' + id); toast('O\'chirildi', 'ok'); videoRoyxat(); }
  catch (e) { toast(e.message, 'xato'); }
}

/* ==========================================================================
   TO'LOVLAR
   ========================================================================== */

let tolovFiltr = 'kutmoqda';

async function tolovlarYukla() {
  const el = $('#bTolovlar'); el.innerHTML = yuk;
  try {
    const { buyurtmalar } = await api('/admin/buyurtmalar?holat=' + tolovFiltr);
    el.innerHTML = `
      <div class="tablar">
        ${[['kutmoqda','⏳ Kutmoqda'],['tasdiqlangan','✅ Tasdiqlangan'],
           ['rad','❌ Rad etilgan'],['','Hammasi']].map(([k, n]) =>
          `<button class="${tolovFiltr === k ? 'faol' : ''}"
            onclick="tolovFiltr='${k}';tolovlarYukla()">${n}</button>`).join('')}
      </div>
      ${buyurtmalar.length ? buyurtmalar.map(b => `
        <div class="karta" style="margin-bottom:11px">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;
                      gap:10px;margin-bottom:9px">
            <div>
              <div style="font-weight:720;font-size:14.5px">${esc(b.ism || '—')}</div>
              <div style="font-size:12px;color:var(--text-2)">
                <code>${esc(b.login)}</code> · ${esc(b.telefon || '—')}</div>
            </div>
            <div class="narx">${pul(b.narx)}</div>
          </div>
          <div style="font-size:13px;margin-bottom:4px">📗 ${esc(b.mavzu_nom)}</div>
          <div style="font-size:11.5px;color:var(--text-3)">
            #${b.id} · ${sana(b.created_at)}
            ${b.holat !== 'kutmoqda' ? ` · ${b.holat === 'tasdiqlangan'
              ? '✅ tasdiqlangan' : '❌ ' + esc(b.izoh || 'rad')}` : ''}</div>
          ${b.chek_fayl ? `<img class="chek-rasm" loading="lazy"
            src="/api/admin/chek/${esc(b.chek_fayl)}"
            onclick="rasmKatta(this.src)"
            onerror="this.style.display='none'">` : ''}
          ${b.holat === 'kutmoqda' ? `
            <div style="display:flex;gap:8px;margin-top:6px">
              <button class="btn kichik" style="flex:1"
                onclick="tasdiq(${b.id})">✅ Tasdiqlash</button>
              <button class="btn ikkilamchi kichik" style="flex:1"
                onclick="radForma(${b.id})">❌ Rad etish</button>
            </div>` : ''}
        </div>`).join('')
        : bosh('💳', 'Bo\'sh', 'Bu bo\'limda hozircha buyurtma yo\'q.')}`;
  } catch (e) { el.innerHTML = bosh('⚠️', 'Xatolik', e.message); }
}

function rasmKatta(src) {
  modalOch(`<h3>Chek</h3><img src="${src}" style="width:100%;border-radius:12px">
            <button class="btn ikkilamchi" style="margin-top:12px"
              onclick="modalYop()">Yopish</button>`);
}

async function tasdiq(id) {
  try {
    await post(`/admin/buyurtma/${id}/tasdiq`, {});
    toast('Tasdiqlandi, kurs ochildi', 'ok'); titra('medium'); tolovlarYukla();
  } catch (e) { toast(e.message, 'xato'); }
}

function radForma(id) {
  modalOch(`
    <h3>Rad etish sababi</h3>
    <div class="maydon">
      <input id="radIzoh" placeholder="Masalan: chek o'qilmadi yoki summa kam">
      <div class="yordam">Bu matn o'quvchiga yuboriladi</div></div>
    <button class="btn xavf" onclick="radQil(${id})">Rad etish</button>
    <button class="btn ikkilamchi" style="margin-top:9px" onclick="modalYop()">Bekor</button>`);
}
async function radQil(id) {
  try {
    await post(`/admin/buyurtma/${id}/rad`, { izoh: $('#radIzoh').value.trim() });
    modalYop(); toast('Rad etildi', 'ok'); tolovlarYukla();
  } catch (e) { toast(e.message, 'xato'); }
}

/* ==========================================================================
   O'QUVCHILAR
   ========================================================================== */

async function oquvchilarYukla(q = '') {
  const el = $('#bOquvchilar');
  if (!el.querySelector('#qidir')) el.innerHTML = yuk;
  try {
    const { userlar } = await api('/admin/userlar?q=' + encodeURIComponent(q));
    el.innerHTML = `
      <div class="maydon">
        <input id="qidir" value="${esc(q)}" placeholder="🔍 Ism, login yoki telefon"
               oninput="qidirKutish(this.value)"></div>
      <div class="bolim-sarlavha"><h2>O'quvchilar</h2>
        <span class="soni">${userlar.length} ta</span></div>
      ${userlar.length ? userlar.map(u => `
        <div class="qatorcha" onclick="userOch(${u.id})" style="cursor:pointer">
          <div class="dars-raqam">${esc((u.ism || u.login || '?')[0].toUpperCase())}</div>
          <div class="qatorcha-info">
            <div class="qatorcha-nom">${esc(u.ism || '—')}
              ${u.bloklangan ? '<span class="belgi kutmoqda">Bloklangan</span>' : ''}
              ${u.qurilma > 2 ? '<span class="belgi kutmoqda">⚠️ ' + u.qurilma
                + ' qurilma</span>' : ''}</div>
            <div class="qatorcha-meta"><code>${esc(u.login)}</code>
              · ${esc(u.telefon || '—')} · ${u.kurslar} kurs</div>
          </div>
          <div class="dars-ikon">›</div>
        </div>`).join('')
        : bosh('👥', 'Topilmadi', 'Boshqa so\'z bilan qidiring.')}`;
    const inp = $('#qidir');
    if (q) { inp.focus(); inp.setSelectionRange(q.length, q.length); }
  } catch (e) { el.innerHTML = bosh('⚠️', 'Xatolik', e.message); }
}

let qv;
function qidirKutish(q) { clearTimeout(qv); qv = setTimeout(() => oquvchilarYukla(q), 350); }

async function userOch(uid) {
  try {
    const d = await api('/admin/user/' + uid);
    const u = d.user;
    if (!MAVZULAR.length) MAVZULAR = (await api('/admin/mavzular')).mavzular;
    modalOch(`
      <h3>${esc(u.ism || u.login)}</h3>
      <div class="karta" style="margin-bottom:12px">
        <div class="qatorcha-meta">Login: <code>${esc(u.login)}</code></div>
        <div class="qatorcha-meta">Telefon: ${esc(u.telefon || '—')}</div>
        <div class="qatorcha-meta">Telegram: ${u.tg_id
          ? '✅ ulangan' : '⚠️ ulanmagan'}</div>
        <div class="qatorcha-meta">Qurilmalar: ${d.qurilma}
          ${d.qurilma > 2 ? ' ⚠️ shubhali' : ''}</div>
        <div class="qatorcha-meta">Ro'yxat: ${sana(u.created_at)}</div>
      </div>

      <div class="bolim-sarlavha"><h2 style="font-size:15px">Ochiq kurslar</h2></div>
      ${d.kurslar.length ? d.kurslar.map(k => `
        <div class="qatorcha"><div class="qatorcha-info">
          <div class="qatorcha-nom">${esc(k.emoji)} ${esc(k.nom)}</div></div>
          <button class="ikon-btn"
            onclick="kirishOzgart(${uid},${k.id},1)">🗑</button></div>`).join('')
        : '<p class="kichik-matn">Hali kurs ochilmagan</p>'}

      <div class="maydon" style="margin-top:14px">
        <label>Qo'lda kurs ochish</label>
        <select id="berMavzu">
          ${MAVZULAR.map(m => `<option value="${m.id}">${esc(m.emoji)} ${esc(m.nom)}
            </option>`).join('')}
        </select></div>
      <button class="btn kichik" style="width:100%"
        onclick="kirishOzgart(${uid},+document.getElementById('berMavzu').value,0)">
        Kursni ochish</button>

      <div style="display:flex;gap:8px;margin-top:14px">
        <button class="btn ikkilamchi kichik" style="flex:1"
          onclick="parolForma(${uid})">🔑 Parolni tiklash</button>
        <button class="btn ${u.bloklangan ? 'ikkilamchi' : 'xavf'} kichik" style="flex:1"
          onclick="blokla(${uid},${u.bloklangan ? 0 : 1})">
          ${u.bloklangan ? '🔓 Blokdan chiqarish' : '🚫 Bloklash'}</button>
      </div>`);
  } catch (e) { toast(e.message, 'xato'); }
}

async function kirishOzgart(uid, mid, olib) {
  try {
    await post(`/admin/user/${uid}/kirish`, { mavzu_id: mid, olib_tashla: olib });
    toast(olib ? 'Kirish olib tashlandi' : 'Kurs ochildi', 'ok');
    userOch(uid);
  } catch (e) { toast(e.message, 'xato'); }
}

function parolForma(uid) {
  modalOch(`
    <h3>Yangi parol</h3>
    <div class="maydon"><input id="yangiParol" placeholder="Kamida 6 ta belgi">
      <div class="yordam">Yangi parolni o'quvchiga o'zingiz yetkazasiz</div></div>
    <button class="btn" onclick="parolSaqla(${uid})">Saqlash</button>`);
}
async function parolSaqla(uid) {
  try {
    await post(`/admin/user/${uid}/parol`, { parol: $('#yangiParol').value });
    modalYop(); toast('Parol yangilandi', 'ok');
  } catch (e) { toast(e.message, 'xato'); }
}

async function blokla(uid, blok) {
  try {
    await post(`/admin/user/${uid}/blok`,
      { blok, sabab: blok ? 'Qoidabuzarlik' : '' });
    toast(blok ? 'Bloklandi' : 'Blokdan chiqarildi', 'ok');
    modalYop(); oquvchilarYukla();
  } catch (e) { toast(e.message, 'xato'); }
}

/* ==========================================================================
   XAVFSIZLIK
   ========================================================================== */

async function xavfsizlikYukla() {
  const el = $('#bXavfsizlik'); el.innerHTML = yuk;
  try {
    const d = await api('/admin/xavfsizlik');
    const s = d.sozlama;
    el.innerHTML = `
      <div class="karta">
        <div style="font-weight:720;margin-bottom:11px">🛡 Faol himoya</div>
        ${[
          [s.protect_content, 'Saqlash va uzatish bloklangan',
           'Telegram videoni saqlash, uzatish va nusxa olishga yo\'l qo\'ymaydi'],
          [true, `Video ${s.video_ttl} daqiqadan keyin o'chadi`,
           'Chatlarda video to\'planib qolmaydi'],
          [true, `Kuniga ${s.kunlik_limit} ta video limiti`,
           'Ommaviy yuklab olishga urinish to\'xtatiladi'],
          [true, `Bitta darsni kuniga ${s.bir_video_limit} marta`,
           'Takroriy so\'rovlar cheklangan'],
          [true, 'Har videoda o\'quvchi imzosi',
           'Tarqalsa kim tarqatgani aniqlanadi'],
          [true, 'Login + Telegram bog\'lanishi',
           'Bir hisobdan bir necha odam kirsa aniqlanadi'],
        ].map(([ok, nom, izoh]) => `
          <div style="display:flex;gap:10px;padding:8px 0;align-items:flex-start">
            <span>${ok ? '✅' : '❌'}</span>
            <div><div style="font-size:13.5px;font-weight:620">${nom}</div>
              <div class="kichik-matn">${izoh}</div></div></div>`).join('')}
      </div>

      <div class="xabar ogoh" style="margin-top:12px">
        <span>ℹ️</span><span>Hech qanday tizim ekranni yozib olishni to'xtata olmaydi.
        Yuqoridagilar nusxa ko'chirishni qiyinlashtiradi va tarqatgan odamni
        aniqlash imkonini beradi.</span></div>

      <div class="bolim-sarlavha"><h2>⚠️ Ko'p qurilmali hisoblar</h2></div>
      ${d.kop_qurilma.length ? d.kop_qurilma.map(u => `
        <div class="qatorcha" onclick="userOch(${u.id})" style="cursor:pointer">
          <div class="qatorcha-info">
            <div class="qatorcha-nom">${esc(u.ism || u.login)}</div>
            <div class="qatorcha-meta"><code>${esc(u.login)}</code>
              · ${esc(u.telefon || '—')}</div></div>
          <div class="belgi kutmoqda">${u.n} qurilma</div></div>`).join('')
        : '<p class="kichik-matn">Shubhali hisob yo\'q — yaxshi.</p>'}

      <div class="bolim-sarlavha"><h2>📊 Haddan ziyod faollik</h2></div>
      ${d.shubhali.length ? d.shubhali.map(x => `
        <div class="qatorcha"><div class="qatorcha-info">
          <div class="qatorcha-nom">${esc(x.ism || x.login || '—')}</div>
          <div class="qatorcha-meta">${x.sana} · <code>${esc(x.login || '')}</code>
            </div></div>
          <div class="belgi kutmoqda">${x.n} video</div></div>`).join('')
        : '<p class="kichik-matn">Shubhali faollik yo\'q.</p>'}`;
  } catch (e) { el.innerHTML = bosh('⚠️', 'Xatolik', e.message); }
}

/* --- Boshlash ------------------------------------------------------------- */
(async () => {
  if (!TOKEN) { location.href = '/'; return; }
  try {
    const d = await api('/men');
    if (!d.user.admin) {
      document.body.innerHTML =
        `<div class="wrap">${bosh('🔒', 'Ruxsat yo\'q',
          'Bu sahifa faqat administrator uchun.')}</div>`;
      return;
    }
    statYukla();
  } catch (e) { location.href = '/'; }
})();
