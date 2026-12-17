/* Acceso con usuario y contraseña (Firebase Authentication, API REST, sin librerías ni CDN).
   Lo usan la app de terreno (app/src.html) y el generador de informes (informe/web/src.html): ambos build.py lo insertan.
   - Cada persona tiene su usuario (correo + contraseña); se crean y desactivan en la consola de Firebase → Authentication.
   - El ingreso queda recordado en el dispositivo (localStorage "bch_sesion", compartido por la app y el generador):
     se pide una sola vez. Sin señal se entra igual con la sesión guardada.
   - Con señal se renueva el token en segundo plano: si el usuario fue desactivado o borrado, se cierra la sesión.
   - BCHAcceso.token() da el token para Firestore (las reglas exigen usuario conectado).
   - Perfiles (Firestore usuarios/<correo> = {rol, nombre}): "tecnico" (app de terreno), "ingeniero" (app + generador),
     "admin" (todo + página de administración). Sin perfil no se entra. El perfil se guarda en la sesión para usarlo sin señal
     y se actualiza cada vez que hay señal.
   Ver proyecto/FIREBASE.md. */
(function (G) {
"use strict";
const CLAVE = "bch_sesion";
const ERRORES = {
  INVALID_LOGIN_CREDENTIALS: "Correo o contraseña incorrectos.", INVALID_PASSWORD: "Correo o contraseña incorrectos.",
  EMAIL_NOT_FOUND: "Correo o contraseña incorrectos.", INVALID_EMAIL: "El correo no es válido.",
  USER_DISABLED: "Este usuario está desactivado. Habla con el Departamento de Ingeniería.",
  TOO_MANY_ATTEMPTS_TRY_LATER: "Demasiados intentos. Espera unos minutos y vuelve a probar.",
  OPERATION_NOT_ALLOWED: "El ingreso con correo y contraseña no está activado en Firebase.",
  MISSING_PASSWORD: "Falta la contraseña.",
};
const ROLES = {tecnico: "Técnico", ingeniero: "Ingeniero", admin: "Administrador"};
const FIN_SESION = ["USER_DISABLED", "USER_NOT_FOUND", "TOKEN_EXPIRED", "INVALID_REFRESH_TOKEN", "INVALID_ID_TOKEN"];
let cfg = null, renovando = null;

const leer = () => { try { return JSON.parse(localStorage.getItem(CLAVE) || "null"); } catch (e) { return null; } };
const guardar = s => { try { localStorage.setItem(CLAVE, JSON.stringify(s)); } catch (e) {} };

async function post(url, cuerpo, form) {
  const ac = new AbortController(), t = setTimeout(() => ac.abort(), 10000);
  try {
    const r = await fetch(url, {method: "POST", signal: ac.signal,
      headers: {"Content-Type": form ? "application/x-www-form-urlencoded" : "application/json"},
      body: form ? new URLSearchParams(cuerpo).toString() : JSON.stringify(cuerpo)});
    const j = await r.json().catch(() => ({}));
    if (!r.ok) {
      const m = String((j.error && j.error.message) || r.status);
      const e = new Error(m.split(" ")[0].replace(/:$/, "")); e.detalle = m; e.http = r.status; throw e;
    }
    return j;
  } finally { clearTimeout(t); }
}
const mensaje = e => {
  if (e.name === "AbortError" || e.name === "TypeError") return "Sin conexión. Para el primer ingreso se necesita señal o internet.";
  if (ERRORES[e.message]) return ERRORES[e.message];
  if (/API_KEY|blocked|PERMISSION_DENIED/i.test(e.detalle || e.message)) return "La clave de Firebase no permite el inicio de sesión (revisar las APIs permitidas en Google Cloud).";
  return "No se pudo ingresar (" + e.message + ").";
};

async function ingresar(email, clave) {
  const j = await post("https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=" + cfg.apiKey,
    {email, password: clave, returnSecureToken: true});
  const s = {email: (j.email || "").toLowerCase(), uid: j.localId, nombre: "", rol: "", refresh: j.refreshToken, id: j.idToken, exp: Date.now() + (+j.expiresIn - 60) * 1000};
  guardar(s);
  return s;
}

async function renovar() {
  const s = leer();
  if (!s) return null;
  if (!renovando) renovando = (async () => {
    try {
      const j = await post("https://securetoken.googleapis.com/v1/token?key=" + cfg.apiKey, {grant_type: "refresh_token", refresh_token: s.refresh}, true);
      const n = Object.assign({}, s, {refresh: j.refresh_token, id: j.id_token, exp: Date.now() + (+j.expires_in - 60) * 1000});
      guardar(n);
      return n;
    } catch (e) {
      if (FIN_SESION.includes(e.message)) { salir(ERRORES[e.message] || "Tu sesión terminó. Vuelve a ingresar."); }
      return null;
    } finally { renovando = null; }
  })();
  return renovando;
}

// token vigente para Firestore (null si no hay sesión o no hay señal)
async function token() {
  const s = leer();
  if (!s) return null;
  if (s.id && s.exp > Date.now()) return s.id;
  const n = await renovar();
  return n ? n.id : null;
}

// perfil del usuario en Firestore: {rol, nombre} | null si no tiene | undefined si no se pudo consultar (sin señal)
async function perfilRemoto() {
  const s = leer(), tk = await token();
  if (!s || !tk) return undefined;
  const ac = new AbortController(), t = setTimeout(() => ac.abort(), 10000);
  try {
    const r = await fetch("https://firestore.googleapis.com/v1/projects/" + cfg.projectId + "/databases/(default)/documents/usuarios/"
      + encodeURIComponent(s.email.toLowerCase()) + "?key=" + cfg.apiKey, {headers: {Authorization: "Bearer " + tk}, signal: ac.signal});
    if (r.status === 404 || r.status === 403) return null;
    if (!r.ok) return undefined;
    const f = (await r.json()).fields || {};
    const rol = f.rol && f.rol.stringValue;
    return ROLES[rol] ? {rol, nombre: (f.nombre && f.nombre.stringValue) || ""} : null;
  } catch (e) { return undefined; } finally { clearTimeout(t); }
}
async function actualizarPerfil() {
  const p = await perfilRemoto();
  if (p === undefined) return leer();
  const s = leer(); if (!s) return null;
  s.rol = p ? p.rol : ""; s.nombre = p ? p.nombre : "";
  guardar(s);
  return s;
}

function salir(aviso) {
  try { localStorage.removeItem(CLAVE); if (aviso) sessionStorage.setItem("bch_aviso", aviso); } catch (e) {}
  location.reload();
}

const CSS = `.bch-gate{position:fixed;inset:0;z-index:1000;background:#F5F4ED;display:flex;align-items:center;justify-content:center;padding:24px 16px;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:#0C1A48}
.bch-gate form{width:100%;max-width:380px;background:#fff;border:1px solid #D9DCE3;border-radius:10px;padding:24px 20px;display:flex;flex-direction:column;gap:12px}
.bch-gate img{height:56px;align-self:center;margin-bottom:4px}
.bch-gate h1{font-size:18px;margin:0;text-align:center}
.bch-gate p{margin:0;font-size:14px;color:#55607A;text-align:center;line-height:1.4}
.bch-gate label{font-size:13px;font-weight:600;display:flex;flex-direction:column;gap:4px}
.bch-gate input{font:inherit;font-size:16px;padding:11px 12px;border:1px solid #E8D9A8;background:#FFFBEA;color:#0C1A48;border-radius:8px;width:100%;box-sizing:border-box}
.bch-gate button{font:inherit;font-weight:700;font-size:16px;padding:12px;border:0;border-radius:8px;background:#003F94;color:#fff;cursor:pointer}
.bch-gate button:disabled{opacity:.6}
.bch-gate .bch-link{background:none;color:#003F94;font-size:13px;font-weight:600;padding:2px;text-decoration:underline}
.bch-gate .bch-err{color:#A3222D;font-weight:600}
.bch-gate .bch-ok{color:#1E7B46;font-weight:600}`;

/* Muestra la pantalla de ingreso si no hay sesión guardada y revisa el perfil. Resuelve con la sesión {email, uid, nombre, rol}.
   op: {firebase: {apiKey, projectId}, logo, titulo, texto, roles: perfiles que pueden entrar (por defecto los tres)} */
function iniciar(op) {
  cfg = op.firebase;
  const roles = op.roles || Object.keys(ROLES);
  const st = document.createElement("style"); st.textContent = CSS; document.head.appendChild(st);
  return pedirIngreso(op).then(async s => {
    let sinSenal = false;
    if (!s.rol) {                                           // primera vez: hay que conocer el perfil
      const p = await perfilRemoto();
      if (p === undefined) sinSenal = true;
      else { s = leer() || s; s.rol = p ? p.rol : ""; s.nombre = p ? p.nombre : ""; guardar(s); }
    }
    else if (navigator.onLine) actualizarPerfil().then(n => { if (n && !roles.includes(n.rol)) location.reload(); });   // con señal: se actualiza en segundo plano
    if (s.rol && roles.includes(s.rol)) return s;
    return new Promise(() => sinAcceso(op, s, sinSenal));             // no entra
  });
}

function sinAcceso(op, s, sinSenal) {
  const g = document.createElement("div"); g.className = "bch-gate";
  g.innerHTML = `<form><img src="${op.logo}" alt="Bombas Chile"><h1></h1><p class="bch-txt"></p><button type="button">Cerrar sesión</button><button type="button" class="bch-link">Reintentar</button></form>`;
  g.querySelector("h1").textContent = op.titulo;
  g.querySelector(".bch-txt").textContent = s.rol
    ? `Tu perfil (${ROLES[s.rol]}) no tiene acceso a esta página. Si lo necesitas, pídeselo al administrador.`
    : (sinSenal ? "No se pudo revisar tu perfil: se necesita señal o internet la primera vez. Presiona Reintentar cuando tengas conexión." : `El usuario ${s.email} todavía no tiene un perfil asignado. Pídele al administrador que te lo asigne.`);
  g.querySelector("button").onclick = () => salir();
  g.querySelector(".bch-link").onclick = () => location.reload();
  document.body.appendChild(g);
}

function pedirIngreso(op) {
  const s = leer();
  if (s && s.refresh) {
    if (navigator.onLine) renovar();   // en segundo plano: cierra la sesión si el usuario fue desactivado
    return Promise.resolve(s);
  }
  return new Promise(res => {
    const g = document.createElement("div"); g.className = "bch-gate";
    let aviso = ""; try { aviso = sessionStorage.getItem("bch_aviso") || ""; sessionStorage.removeItem("bch_aviso"); } catch (e) {}
    g.innerHTML = `<form autocomplete="on" novalidate>
      <img src="${op.logo}" alt="Bombas Chile"><h1></h1><p class="bch-txt"></p>
      <label>Correo<input name="email" type="email" autocomplete="username" required></label>
      <label>Contraseña<input name="clave" type="password" autocomplete="current-password" required></label>
      <p class="bch-err" hidden></p>
      <button type="submit">Entrar</button>
      <button type="button" class="bch-link">¿Olvidaste tu contraseña?</button></form>`;
    g.querySelector("h1").textContent = op.titulo;
    g.querySelector(".bch-txt").textContent = op.texto || "Uso interno de Bombas Chile. Ingresa con tu usuario: se pide una sola vez en este dispositivo.";
    const f = g.querySelector("form"), err = g.querySelector(".bch-err"), btn = f.querySelector("button[type=submit]");
    const msj = (t, ok) => { err.textContent = t; err.className = ok ? "bch-ok" : "bch-err"; err.hidden = !t; };
    if (aviso) msj(aviso);
    document.body.appendChild(g);
    setTimeout(() => f.email.focus(), 50);
    f.addEventListener("submit", async ev => {
      ev.preventDefault(); msj("");
      const email = f.email.value.trim();
      if (!email || !f.clave.value) { msj("Ingresa tu correo y tu contraseña."); return; }
      btn.disabled = true; btn.textContent = "Entrando…";
      try { const ses = await ingresar(email, f.clave.value); g.remove(); res(ses); }
      catch (e) { msj(mensaje(e)); f.clave.select(); }
      finally { btn.disabled = false; btn.textContent = "Entrar"; }
    });
    g.querySelector(".bch-link").addEventListener("click", async () => {
      const email = f.email.value.trim();
      if (!email) { msj("Escribe tu correo y vuelve a presionar «¿Olvidaste tu contraseña?»."); f.email.focus(); return; }
      try {
        await post("https://identitytoolkit.googleapis.com/v1/accounts:sendOobCode?key=" + cfg.apiKey, {requestType: "PASSWORD_RESET", email});
        msj("Si el correo tiene usuario, te llegará un mensaje para crear una contraseña nueva. Revisa también el spam.", true);
      } catch (e) { msj(e.message === "EMAIL_NOT_FOUND" ? "Si el correo tiene usuario, te llegará un mensaje para crear una contraseña nueva." : mensaje(e), e.message === "EMAIL_NOT_FOUND"); }
    });
  });
}

G.BCHAcceso = {iniciar, token, salir, sesion: leer, ROLES};
})(window);
