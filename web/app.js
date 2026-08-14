/* ==========================================================================
   Nodir Biologiya — o'quvchi ilovasi
   ========================================================================== */

const TG = window.Telegram?.WebApp;
let TOKEN = localStorage.getItem('nb_token') || '';
let MEN = null, joriyMavzu = null, chekFayl = null;

/* --- Telegram bilan sozlash ---------------------------------------------- */
if (TG) {
  TG.ready(); TG.expand();
  try { TG.setHeaderColor('#065f46'); TG.disableVerticalSwipes?.(); } catch(e){}
  if (TG.colorScheme === 'dark') document.body.classList.add('dark');
}
const INIT = TG?.initData || '';

/* --- Yordamchilar --------------------------------------------------------- */
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g,
  c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pul = n => (n || 0).toLocaleString('ru-RU').replace(/ /g, ' ');
const vaqt = s => s ? `${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}` : '—';

function titra(tur = 'light') {
  try { TG?.HapticFeedback?.impactOccurred(tur); } catch(e){}
}

let toastVaqt;
function toast(matn, tur = '') {
  const t = $('#toast');
  t.textContent = matn;
  t.className = 'toast kor ' + tur;
  clearTimeout(toastVaqt);
  toastVaqt = setTimeout(() => t.className = 'toast', 3200);
}

function modalOch(html) {
  $('#modal').innerHTML = '<div class="modal-dast"></div>' + html;
  $('#modalFon').classList.add('kor');
}
function modalYop() { $('#modalFon').classList.remove('kor'); }

/* --- API ------------------------------------------------------------------ */
async function api(yol, sozlama = {}) {
  const h = sozlama.headers || {};
  if (TOKEN) h['Authorization'] = 'Bearer ' + TOKEN;
  if (sozlama.body && !(sozlama.body instanceof FormData))
    h['Content-Type'] = 'application/json';

  const r = await fetch('/api' + yol, { ...sozlama, headers: h });
  let d = {};
  try { d = await r.json(); } catch(e){}

  if (r.status === 401) { chiqishOql(); throw new Error('Sessiya tugadi'); }
  if (!r.ok) throw new Error(d.xato || 'Xatolik yuz berdi');
  return d;
}
const jsonPost = (yol, obj) =>
  api(yol, { method: 'POST', body: JSON.stringify(obj) });

/* ==========================================================================
   AUTENTIFIKATSIYA
   ========================================================================== */

function authRejim(rejim) {
  const kirishMi = rejim === 'kirish';
  $('#formKirish').style.display = kirishMi ? '' : 'none';
  $('#formRoyxat').style.display = kirishMi ? 'none' : '';
  $('#tabKirish').classList.toggle('faol', kirishMi);
  $('#tabRoyxat').classList.toggle('faol', !kirishMi);
  $('#authSarlavha').textContent = kirishMi ? 'Xush kelibsiz' : 'Ro\'yxatdan o\'tish';
  $('#authTavsif').textContent = kirishMi
    ? 'Davom etish uchun hisobingizga kiring'
    : 'Bir marta to\'ldirasiz — keyin login bilan kirasiz';
}

async function kirish(e) {
  e.preventDefault();
  const f = e.target, btn = f.querySelector('button');
  btn.disabled = true; btn.textContent = 'Tekshirilmoqda...';
  try {
    const d = await jsonPost('/kirish', {
      login: f.login.value.trim(), parol: f.parol.value, init_data: INIT
    });
    TOKEN = d.token; localStorage.setItem('nb_token', TOKEN);
    titra('medium'); await boshla();
  } catch (err) {
    toast(err.message, 'xato'); titra('heavy');
  } finally {
    btn.disabled = false; btn.textContent = 'Kirish';
  }
}

async function royxat(e) {
  e.preventDefault();
  const f = e.target, btn = f.querySelector('button');
  btn.disabled = true; btn.textContent = 'Yaratilmoqda...';
  try {
    const d = await jsonPost('/royxat', {
      ism: f.ism.value.trim(), telefon: f.telefon.value.trim(),
      login: f.login.value.trim(), parol: f.parol.value, init_data: INIT
    });
    TOKEN = d.token; localStorage.setItem('nb_token', TOKEN);
    toast('Ro\'yxatdan o\'tdingiz!', 'ok'); titra('medium');
    await boshla();
  } catch (err) {
    toast(err.message, 'xato'); titra('heavy');
  } finally {
    btn.disabled = false; btn.textContent = 'Ro\'yxatdan o\'tish';
  }
}

function chiqishOql() {
  TOKEN = ''; MEN = null; localStorage.removeItem('nb_token');
  $('#ilova').style.display = 'none';
  $('#auth').style.display = '';
}

async function chiqish() {
  try { await api('/chiqish', { method: 'POST' }); } catch(e){}
  chiqishOql();
}

/* ==========================================================================
   NAVIGATSIYA
   ========================================================================== */

const SAHIFALAR = {
  katalog: ['Kurslar', 'Mavzuni tanlang va darslarni boshlang'],
  mavzu:   ['Kurs', ''],
  tolov:   ['To\'lov', 'To\'lovni amalga oshiring va chekni yuklang'],
  mening:  ['Mening kurslarim', 'Sotib olingan darslar'],
  profil:  ['Profil', 'Hisobingiz haqida']
};

function korsat(nom) {
  document.querySelectorAll('.bolim').forEach(b => b.classList.remove('faol'));
  const b = $('#b' + nom[0].toUpperCase() + nom.slice(1));
  if (b) b.classList.add('faol');

  ['Katalog','Mening','Profil'].forEach(n => {
    const el = $('#n' + n);
    if (el) el.classList.toggle('faol', n.toLowerCase() === nom);
  });

  const [s, t] = SAHIFALAR[nom] || ['', ''];
  $('#sahifaNom').textContent = s;
  $('#sahifaTavsif').textContent = t;
  window.scrollTo({ top: 0, behavior: 'smooth' });

  if (nom === 'katalog') { reklamaYukla(); katalogYukla(); }
  if (nom === 'mening') meningYukla();
  if (nom === 'profil') profilYukla();
}

/* ==========================================================================
   KATALOG
   ========================================================================== */

async function reklamaYukla() {
  const el = $('#reklama');
  try {
    const { bannerlar } = await api('/bannerlar');
    if (!bannerlar.length) { el.innerHTML = ''; return; }
    el.innerHTML = `
      <div class="reklama-karusel" id="reklamaKarusel" onscroll="reklamaNuqtaYangila()">
        ${bannerlar.map(b => `
          <div class="reklama-slayd" style="background-image:url('/bannerlar/${esc(b.rasm)}')">
            ${b.havola ? `<button class="reklama-batafsil"
              onclick="reklamaOch('${esc(b.havola)}')">Batafsil →</button>` : ''}
          </div>`).join('')}
      </div>
      ${bannerlar.length > 1 ? `<div class="reklama-nuqtalar" id="reklamaNuqtalar">
        ${bannerlar.map((_, i) => `<span class="${i === 0 ? 'faol' : ''}"></span>`).join('')}
      </div>` : ''}`;
  } catch (e) { el.innerHTML = ''; }
}

function reklamaNuqtaYangila() {
  const k = $('#reklamaKarusel'), n = $('#reklamaNuqtalar');
  if (!k || !n) return;
  const i = Math.round(k.scrollLeft / k.clientWidth);
  n.querySelectorAll('span').forEach((s, j) => s.classList.toggle('faol', j === i));
}

function reklamaOch(havola) {
  titra();
  if (TG?.openLink) TG.openLink(havola);
  else window.open(havola, '_blank');
}

async function katalogYukla() {
  const el = $('#katalogRoyxat');
  try {
    const { mavzular } = await api('/mavzular');
    if (!mavzular.length) {
      el.innerHTML = bosh('🌱', 'Kurslar tayyorlanmoqda',
        'Tez orada birinchi mavzular joylanadi.');
      return;
    }
    el.innerHTML = `<div class="kurslar">${mavzular.map(kursKartochka).join('')}</div>`;
  } catch (e) {
    el.innerHTML = bosh('⚠️', 'Yuklanmadi', e.message);
  }
}

function kursKartochka(m) {
  let belgi = '', narx = `<span class="narx">${pul(m.narx)} so'm</span>`;
  if (m.sotib_olingan) {
    belgi = '<span class="belgi ochiq">✓ Ochiq</span>'; narx = '';
  } else if (m.kutmoqda) {
    belgi = '<span class="belgi kutmoqda">⏳ Tekshiruvda</span>'; narx = '';
  } else if (!m.narx) {
    belgi = '<span class="belgi bepul">Bepul</span>'; narx = '';
  }
  return `
  <div class="kurs" onclick="mavzuOch(${m.id})">
    <div class="kurs-ikon">${esc(m.emoji || '🧬')}</div>
    <div class="kurs-info">
      <div class="kurs-nom">${esc(m.nom)}</div>
      <div class="kurs-tavsif">${esc(m.tavsif || '')}</div>
      <div class="kurs-meta">
        <span class="meta">🎬 ${m.video_soni} dars</span>
        ${m.jami_daqiqa ? `<span class="meta">⏱ ${m.jami_daqiqa} daq</span>` : ''}
        ${belgi} ${narx}
      </div>
    </div>
  </div>`;
}

const bosh = (ikon, nom, matn) =>
  `<div class="bosh"><div class="bosh-ikon">${ikon}</div>
   <h3>${esc(nom)}</h3><p>${esc(matn)}</p></div>`;

/* ==========================================================================
   MAVZU
   ========================================================================== */

async function mavzuOch(mid) {
  joriyMavzu = mid;
  korsat('mavzu');
  const el = $('#mavzuTafsilot');
  el.innerHTML = '<div class="yuklanmoqda"><div class="spinner"></div></div>';
  try {
    const d = await api('/mavzu/' + mid);
    const m = d.mavzu;
    $('#sahifaNom').textContent = m.nom;
    $('#sahifaTavsif').textContent = `${d.videolar.length} ta dars`;

    let amal = '';
    if (d.sotib_olingan) {
      amal = `<div class="xabar ok"><span>✅</span><span>Bu kurs sizda ochiq.
        Darsni bosing — videoni botga yuboraman.</span></div>`;
    } else if (d.kutmoqda) {
      amal = `<div class="xabar ogoh"><span>⏳</span><span>To'lovingiz tekshirilmoqda.
        Tasdiqlangach xabar beraman — odatda bir necha soat ichida.</span></div>`;
    } else if (m.narx > 0) {
      amal = `
      <div class="karta" style="margin-bottom:14px">
        <div style="display:flex;justify-content:space-between;align-items:center;
                    margin-bottom:13px">
          <span style="font-size:13px;color:var(--text-2);font-weight:600">Kurs narxi</span>
          <span class="summa">${pul(m.narx)}</span>
        </div>
        <button class="btn" onclick="tolovOch(${m.id})">🔓 Kursni ochish</button>
      </div>`;
    }

    el.innerHTML = `
      <div class="karta" style="margin-bottom:14px">
        <div style="display:flex;gap:13px;align-items:flex-start">
          <div class="kurs-ikon">${esc(m.emoji || '🧬')}</div>
          <div style="flex:1">
            <div style="font-size:16px;font-weight:750;margin-bottom:5px">
              ${esc(m.nom)}</div>
            <div style="font-size:13px;color:var(--text-2);line-height:1.5">
              ${esc(m.tavsif || '')}</div>
          </div>
        </div>
      </div>
      ${amal}
      <div class="bolim-sarlavha">
        <h2>Darslar</h2><span class="soni">${d.videolar.length} ta</span>
      </div>
      <div class="darslar">${
        d.videolar.length
          ? d.videolar.map((v, i) => darsQator(v, i + 1)).join('')
          : bosh('🎬', 'Darslar tayyorlanmoqda', 'Tez orada qo\'shiladi.')
      }</div>`;
  } catch (e) {
    el.innerHTML = bosh('⚠️', 'Yuklanmadi', e.message);
  }
}

function darsQator(v, n) {
  const ochiq = v.ochiq;
  return `
  <div class="dars ${ochiq ? 'ochiq' : 'yopiq'}"
       ${ochiq ? `onclick="videoOl(${v.id},this)"` : ''}>
    <div class="dars-raqam">${n}</div>
    <div class="dars-info">
      <div class="dars-nom">${esc(v.nom)}</div>
      <div class="dars-meta">
        ${vaqt(v.davomiylik)}${v.bepul ? ' · Bepul' : ''}
        ${v.tavsif ? ' · ' + esc(v.tavsif.slice(0, 40)) : ''}
      </div>
    </div>
    <div class="dars-ikon">${ochiq ? '▶️' : '🔒'}</div>
  </div>`;
}

/* --- Video so'rash -------------------------------------------------------- */
async function videoOl(vid, el) {
  const ikon = el.querySelector('.dars-ikon');
  const eski = ikon.textContent;
  ikon.textContent = '⏳';
  titra();
  try {
    const d = await api(`/video/${vid}/yuborish`, { method: 'POST' });
    ikon.textContent = '✅';
    titra('medium');
    modalOch(`
      <h3>🎬 Dars yuborildi</h3>
      <p style="font-size:14px;color:var(--text-2);line-height:1.6;margin:0 0 16px">
        Video <b>Telegram chatiga</b> yuborildi. Ilovani yopib, bot bilan
        suhbatga o'ting.
      </p>
      <div class="xabar ogoh" style="margin-bottom:16px">
        <span>🔒</span>
        <span>Video himoyalangan: saqlab yoki uzatib bo'lmaydi va
        <b>${d.ttl} daqiqadan keyin</b> o'chadi. Kerak bo'lsa qaytadan so'rang.</span>
      </div>
      <button class="btn" onclick="botgaOt()">Chatga o'tish</button>
      <button class="btn ikkilamchi" style="margin-top:9px" onclick="modalYop()">
        Yopish</button>`);
  } catch (e) {
    ikon.textContent = eski;
    toast(e.message, 'xato');
    titra('heavy');
  }
}

function botgaOt() { modalYop(); TG?.close(); }

/* ==========================================================================
   TO'LOV
   ========================================================================== */

async function tolovOch(mid) {
  joriyMavzu = mid; chekFayl = null;
  korsat('tolov');
  const el = $('#tolovTafsilot');
  el.innerHTML = '<div class="yuklanmoqda"><div class="spinner"></div></div>';
  try {
    const d = await api('/tolov/' + mid);
    $('#sahifaNom').textContent = 'To\'lov';
    el.innerHTML = `
      <div class="karta">
        <div style="font-size:13px;color:var(--text-2);font-weight:600">Kurs</div>
        <div style="font-size:16px;font-weight:750;margin:4px 0 14px">
          ${esc(d.mavzu.nom)}</div>
        <div style="font-size:13px;color:var(--text-2);font-weight:600">To'lov summasi</div>
        <div class="summa">${pul(d.narx)} <span style="font-size:16px">so'm</span></div>
      </div>

      <div class="karta">
        <div style="font-size:13px;color:var(--text-2);font-weight:600;margin-bottom:2px">
          Quyidagi kartaga o'tkazing</div>
        <div class="karta-raqam">
          <span>${esc(d.karta)}</span>
          <button class="ikon-btn" onclick="nusxa('${esc(d.karta)}')">📋</button>
        </div>
        <div style="font-size:13px;color:var(--text-2)">${esc(d.egasi)}</div>
      </div>

      <div class="xabar info" style="margin-top:12px">
        <span>ℹ️</span>
        <span><b>Muhim:</b> to'lov izohiga <b>loginingizni</b> yozing —
        shunda tezroq tasdiqlanadi.</span>
      </div>

      <div class="bolim-sarlavha"><h2>Chekni yuklang</h2></div>
      <label class="fayl-maydon" id="faylMaydon">
        <input type="file" accept="image/*,.pdf" onchange="chekTanlandi(this)">
        <div class="fayl-ikon">📸</div>
        <div style="font-weight:650;font-size:14px" id="faylNom">
          Chek rasmini tanlang</div>
        <div class="kichik-matn" style="margin-top:5px">
          To'lov kvitansiyasi skrinshoti (jpg, png yoki pdf)</div>
      </label>

      <button class="btn" id="btnYubor" style="margin-top:14px" disabled
              onclick="chekYubor()">Chekni yuborish</button>
      <p class="kichik-matn" style="text-align:center;margin-top:12px">
        Tasdiqlangach kurs avtomatik ochiladi va sizga xabar keladi.</p>`;
  } catch (e) {
    el.innerHTML = bosh('⚠️', 'Yuklanmadi', e.message);
  }
}

function nusxa(matn) {
  const t = matn.replace(/\s/g, '');
  navigator.clipboard?.writeText(t)
    .then(() => { toast('Karta raqami nusxalandi', 'ok'); titra(); })
    .catch(() => toast('Nusxalanmadi', 'xato'));
}

function chekTanlandi(inp) {
  const f = inp.files[0];
  if (!f) return;
  if (f.size > 10 * 1024 * 1024) { toast('Fayl 10 MB dan katta', 'xato'); return; }
  chekFayl = f;
  $('#faylNom').textContent = f.name.length > 32 ? f.name.slice(0, 30) + '…' : f.name;
  $('#faylMaydon').classList.add('bor');
  $('#faylMaydon').querySelector('.fayl-ikon').textContent = '✅';
  $('#btnYubor').disabled = false;
  titra();
}

async function chekYubor() {
  if (!chekFayl) return;
  const btn = $('#btnYubor');
  btn.disabled = true; btn.textContent = 'Yuborilmoqda...';
  try {
    const fd = new FormData();
    fd.append('mavzu_id', joriyMavzu);
    fd.append('chek', chekFayl);
    await api('/buyurtma', { method: 'POST', body: fd });
    titra('medium');
    modalOch(`
      <h3>✅ Chek qabul qilindi</h3>
      <p style="font-size:14px;color:var(--text-2);line-height:1.6;margin:0 0 18px">
        To'lovingiz tekshirilmoqda. Tasdiqlangach kurs avtomatik ochiladi va
        sizga Telegram orqali xabar keladi.
      </p>
      <button class="btn" onclick="modalYop();korsat('katalog')">Tushunarli</button>`);
  } catch (e) {
    toast(e.message, 'xato');
    btn.disabled = false; btn.textContent = 'Chekni yuborish';
  }
}

/* ==========================================================================
   MENING KURSLARIM
   ========================================================================== */

async function meningYukla() {
  const el = $('#meningRoyxat');
  try {
    const { mavzular } = await api('/mening');
    if (!mavzular.length) {
      el.innerHTML = bosh('📚', 'Hali kurs yo\'q',
        'Kurslar bo\'limidan mavzu tanlang va sotib oling.') +
        `<div style="padding:0 20px"><button class="btn"
          onclick="korsat('katalog')">Kurslarni ko'rish</button></div>`;
      return;
    }
    el.innerHTML = `<div class="kurslar">${mavzular.map(m => `
      <div class="kurs" onclick="mavzuOch(${m.id})">
        <div class="kurs-ikon">${esc(m.emoji || '🧬')}</div>
        <div class="kurs-info">
          <div class="kurs-nom">${esc(m.nom)}</div>
          <div class="kurs-meta">
            <span class="meta">🎬 ${m.video_soni} dars</span>
            <span class="belgi ochiq">✓ Ochiq</span>
            ${m.muddat ? `<span class="meta">📅 ${m.muddat.slice(0,10)} gacha</span>` : ''}
          </div>
        </div>
      </div>`).join('')}</div>`;
  } catch (e) {
    el.innerHTML = bosh('⚠️', 'Yuklanmadi', e.message);
  }
}

/* ==========================================================================
   PROFIL
   ========================================================================== */

async function profilYukla() {
  const el = $('#profilTafsilot');
  try {
    const d = await api('/men');
    MEN = d.user;
    const tgOk = !!MEN.tg_id;
    el.innerHTML = `
      <div class="karta" style="text-align:center">
        <div class="kurs-ikon" style="margin:0 auto 12px;width:64px;height:64px;
             font-size:30px">👤</div>
        <div style="font-size:18px;font-weight:760">${esc(MEN.ism || '')}</div>
        <div style="font-size:13px;color:var(--text-2);margin-top:3px">
          <code>${esc(MEN.login)}</code></div>
      </div>

      <div class="karta">
        <div class="qatorcha" style="border:none;padding:9px 0;background:none">
          <span>📞</span><div class="qatorcha-info">
            <div class="qatorcha-nom">${esc(MEN.telefon || '—')}</div>
            <div class="qatorcha-meta">Telefon raqam</div></div>
        </div>
        <div class="qatorcha" style="border:none;padding:9px 0;background:none">
          <span>${tgOk ? '✅' : '⚠️'}</span><div class="qatorcha-info">
            <div class="qatorcha-nom">${tgOk ? 'Telegram ulangan' : 'Telegram ulanmagan'}</div>
            <div class="qatorcha-meta">${tgOk
              ? 'Videolar shu akkauntga yuboriladi'
              : 'Ulanmasa video yuborilmaydi'}</div></div>
        </div>
        <div class="qatorcha" style="border:none;padding:9px 0;background:none">
          <span>📱</span><div class="qatorcha-info">
            <div class="qatorcha-nom">${d.qurilma} ta qurilma</div>
            <div class="qatorcha-meta">Hisobingizga kirilgan qurilmalar</div></div>
        </div>
      </div>

      ${!tgOk ? `<button class="btn" style="margin-top:12px" onclick="tgUlash()">
        Telegram akkauntni ulash</button>` : ''}

      <div class="xabar ogoh" style="margin-top:14px">
        <span>🔒</span>
        <span>Login va parolni <b>hech kimga bermang</b>. Bir hisobdan bir necha
        odam foydalansa tizim buni aniqlaydi va hisob bloklanadi.</span>
      </div>

      ${MEN.admin ? `<button class="btn ikkilamchi" style="margin-top:12px"
        onclick="location.href='/admin.html'">🛠 Admin panel</button>` : ''}

      <button class="btn ikkilamchi" style="margin-top:12px" onclick="chiqish()">
        Chiqish</button>

      <p class="kichik-matn" style="text-align:center;margin-top:20px">
        Nodir Biologiya · Azimov Nodir</p>`;
  } catch (e) {
    el.innerHTML = bosh('⚠️', 'Yuklanmadi', e.message);
  }
}

async function tgUlash() {
  try {
    await jsonPost('/telegram-ulash', { init_data: INIT });
    toast('Telegram ulandi', 'ok'); profilYukla();
  } catch (e) { toast(e.message, 'xato'); }
}

/* ==========================================================================
   BOSHLASH
   ========================================================================== */

async function boshla() {
  try {
    const d = await api('/men');
    MEN = d.user;
    $('#auth').style.display = 'none';
    $('#ilova').style.display = '';
    $('#salomIsm').textContent = MEN.ism || MEN.login;
    korsat('katalog');
  } catch (e) {
    chiqishOql();
  }
}

(async () => {
  if (TOKEN) await boshla();
  else $('#auth').style.display = '';
})();
