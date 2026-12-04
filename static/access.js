/* The shared page (dashboard.json "access"): what everyone sees, and a sign-in for game masters. This file only shows or
 * hides things: the server checks every request again (webapp/access.py). The password stays in this page: it proves it
 * knows it (SRP with the game's own salt), and never sends it. */
const ACCESS_WORDS = {
  en: { signIn: "GM sign-in", signOut: "Sign out", title: "GM sign-in", help: "Use your account of the game. Your password is not sent: this page only proves that you know it.",
    account: "Account", password: "Password", go: "Sign in", close: "Close", checking: "Checking…", level: n => "GM level " + n,
    away: "Sign-in only works from the local network or a VPN.", needed: "Sign in with a game master account to open this page.", failed: "The dashboard did not answer.",
    realms: "Realms", realm: "Realm", state: "State", players: "Players", bots: "Bots", running: "Running", stopped: "Stopped",
    soonTitle: "Coming later", soon: ["Restart with a countdown", "Tickets and feedback from the game", "Bot minds and settings from another machine"] },
  fr: { signIn: "Connexion GM", signOut: "Se déconnecter", title: "Connexion GM", help: "Utilise ton compte du jeu. Ton mot de passe n’est pas envoyé : cette page prouve seulement que tu le connais.",
    account: "Compte", password: "Mot de passe", go: "Se connecter", close: "Fermer", checking: "Vérification…", level: n => "GM niveau " + n,
    away: "La connexion marche seulement depuis le réseau local ou un VPN.", needed: "Connecte-toi avec un compte de maître de jeu pour ouvrir cette page.", failed: "Le dashboard n’a pas répondu.",
    realms: "Royaumes", realm: "Royaume", state: "État", players: "Joueurs", bots: "Bots", running: "En marche", stopped: "Arrêté",
    soonTitle: "À venir", soon: ["Redémarrage avec compte à rebours", "Tickets et retours envoyés du jeu", "Minds et réglages depuis une autre machine"] },
};
const XW = () => ACCESS_WORDS[lang] || ACCESS_WORDS.en;
let ME = { level: 0, may: [], home: true };
document.body.classList.add("shared");       // the auction house bot's buttons stay on the server's own page

// The realm shown, on every question to the server (the private page does the same).
{
  const ask = window.fetch.bind(window);
  window.fetch = (url, options) => ask(typeof url === "string" && url.startsWith("/api/") && !/[?&]realm=/.test(url)
    ? url + (url.includes("?") ? "&" : "?") + "realm=" + REALM : url, options);
}
async function accessPost(path, body) {
  try {
    const answer = await fetch("/api/" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
    return await answer.json();
  } catch (error) { return { error: XW().failed }; }
}

/* ---------------- the proof ---------------- */
function sha1Bytes(bytes) {
  const size = ((bytes.length + 8 >> 6) + 1) * 64, data = new Uint8Array(size), view = new DataView(data.buffer), w = new Int32Array(80);
  data.set(bytes); data[bytes.length] = 0x80; view.setUint32(size - 4, bytes.length * 8);
  const h = [0x67452301, 0xEFCDAB89 | 0, 0x98BADCFE | 0, 0x10325476, 0xC3D2E1F0 | 0], turn = (x, n) => x << n | x >>> 32 - n;
  for (let at = 0; at < size; at += 64) {
    for (let i = 0; i < 80; i++) w[i] = i < 16 ? view.getInt32(at + i * 4) : turn(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1);
    let [a, b, c, d, e] = h;
    for (let i = 0; i < 80; i++) {
      const f = i < 20 ? (b & c | ~b & d) + 0x5A827999 : i < 40 ? (b ^ c ^ d) + 0x6ED9EBA1 : i < 60 ? (b & c | b & d | c & d) + 0x8F1BBCDC : (b ^ c ^ d) + 0xCA62C1D6;
      const next = turn(a, 5) + f + e + w[i] | 0;
      e = d; d = c; c = turn(b, 30); b = a; a = next;
    }
    h[0] = h[0] + a | 0; h[1] = h[1] + b | 0; h[2] = h[2] + c | 0; h[3] = h[3] + d | 0; h[4] = h[4] + e | 0;
  }
  const out = new Uint8Array(20), write = new DataView(out.buffer);
  h.forEach((value, i) => write.setInt32(i * 4, value));
  return out;
}
const hexOf = bytes => Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("");
const textBytes = text => new TextEncoder().encode(text);
const sha1Hex = text => hexOf(sha1Bytes(textBytes(text)));
const SRP_N = BigInt("0x894B645E89E1535BBDAD5B8B290650530801B18EBFBF5E8FAB3C82872A3E9BB7");
function powMod(base, exponent) {
  let out = 1n; base %= SRP_N;
  for (; exponent > 0n; exponent >>= 1n) { if (exponent & 1n) out = out * base % SRP_N; base = base * base % SRP_N; }
  return out;
}
const hex64 = value => value.toString(16).padStart(64, "0");
// The game puts only the letters a to z in capitals.
const gameUpper = text => text.replace(/[a-z]/g, c => c.toUpperCase());
function srpProof(name, password, salt, B) {
  const inner = sha1Bytes(textBytes(name + ":" + gameUpper(password))), salted = new Uint8Array(salt.length / 2 + 20);
  for (let i = 0; i < salt.length / 2; i++) salted[i] = parseInt(salt.substr(i * 2, 2), 16);
  salted.set(inner, salt.length / 2);
  const x = BigInt("0x" + hexOf(sha1Bytes(salted).reverse())), a = BigInt("0x" + hexOf(crypto.getRandomValues(new Uint8Array(32))));
  const A = hex64(powMod(7n, a)), u = BigInt("0x" + sha1Hex(A + B));
  const base = ((BigInt("0x" + B) - 3n * powMod(7n, x)) % SRP_N + SRP_N) % SRP_N;
  return { A: A, proof: sha1Hex(name + ":" + A + ":" + B + ":" + hex64(powMod(base, a + u * x))) };
}

/* ---------------- signing in and out ---------------- */
const accessBox = document.createElement("div");
accessBox.className = "access-box";
document.getElementById("langButton").before(accessBox);
const accessDialog = document.createElement("dialog");
accessDialog.className = "access-dialog";
document.body.append(accessDialog);

function renderAccess() {
  const words = XW();
  accessBox.innerHTML = ME.level ? '<span class="pill"><b>' + esc(ME.name) + '</b> <span class="meta">' + esc(words.level(ME.level)) + '</span></span><button class="btn small" type="button" data-access="out">' + esc(words.signOut) + "</button>"
    : '<button class="btn small gold" type="button" data-access="in">' + esc(words.signIn) + "</button>";
  for (const link of document.querySelectorAll('.nav-link[href="#gm"]')) link.hidden = !ME.level;
}
function openSignIn() {
  const words = XW();
  accessDialog.innerHTML = '<form method="dialog"><h2>' + esc(words.title) + "</h2><p>" + esc(ME.home ? words.help : words.away) + "</p>" + (ME.home ?
    '<label>' + esc(words.account) + '<input name="account" autocomplete="username" maxlength="32" required></label><label>' + esc(words.password) +
    '<input name="password" type="password" autocomplete="current-password" maxlength="128" required></label>' : "") +
    '<p class="access-error" role="alert"></p><div class="gm-buttons">' + (ME.home ? '<button class="btn" type="submit">' + esc(words.go) + "</button>" : "") +
    '<button class="btn small" type="button" data-access="close">' + esc(words.close) + "</button></div></form>";
  accessDialog.showModal();
}
accessDialog.addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.target, out = form.querySelector(".access-error"), button = form.querySelector("[type=submit]");
  const name = gameUpper(form.elements.account.value.trim()), password = form.elements.password.value;
  if (button.disabled) return;
  button.disabled = true;
  out.textContent = XW().checking;
  let answer = await accessPost("login/start", { account: name });
  if (!answer.error) {
    const proof = srpProof(name, password, answer.salt, answer.B);
    answer = await accessPost("login", { id: answer.id, A: proof.A, proof: proof.proof });
  }
  form.elements.password.value = "";
  button.disabled = false;
  if (answer.error) { out.textContent = answer.error; return; }
  accessDialog.close();
  await loadMe();
});
document.addEventListener("click", async event => {
  const button = event.target.closest("[data-access]");
  if (!button) return;
  if (button.dataset.access === "in") openSignIn();
  if (button.dataset.access === "close") accessDialog.close();
  if (button.dataset.access === "out") { await accessPost("logout"); await loadMe(); }
});
async function loadMe() {
  const before = ME.level + ME.may.join();
  try { ME = await (await fetch("/api/me", { cache: "no-store" })).json(); } catch (error) { return; }
  renderAccess();
  if (before !== ME.level + ME.may.join()) showShared();
}

/* ---------------- the pages the shared page adds ---------------- */
let sharedTimer = null;
async function renderRealmStates() {
  const host = document.getElementById("serverPage"), words = XW();
  let list = [];
  try { list = (await (await fetch("realms.json", { cache: "no-store" })).json()).realms || []; } catch (error) { return; }
  if (PAGE !== "server" || ME.level >= 3) return;
  const cell = value => value === null || value === undefined ? "–" : num(value);
  host.innerHTML = '<section class="card"><h2>' + esc(words.realms) + '</h2><div class="scroll"><table><thead><tr><th>' + esc(words.realm) + "</th><th>" + esc(words.state) +
    '</th><th class="r">' + esc(words.players) + '</th><th class="r">' + esc(words.bots) + "</th></tr></thead><tbody>" + list.map(r => "<tr><td><b>" + esc(r.name) +
    '</b></td><td><span class="dot ' + (r.running ? "live" : "off") + '"></span> ' + esc(r.running ? words.running : words.stopped) + '</td><td class="r">' + cell(r.players) +
    '</td><td class="r">' + cell(r.bots) + "</td></tr>").join("") + "</tbody></table></div></section>";
}
function showShared() {
  clearInterval(sharedTimer);
  showServerPage("");
  if (PAGE === "armory") renderArmory();
  if (PAGE === "market") showServerPage("market");
  if (PAGE === "server" && ME.level >= 3) showServerPage("server");
  if (PAGE === "server" && ME.level < 3) { renderRealmStates(); sharedTimer = setInterval(renderRealmStates, 30000); }
  if (PAGE === "gm" && ME.level) showServerPage("gm");
  if (PAGE === "gm" && !ME.level) { GMDATA = null; document.getElementById("gmPage").innerHTML = '<div class="banner">' + esc(XW().needed) + "</div>"; }
}
// Only the actions this account may do, and what is not there yet, said as such.
function trimGm() {
  const host = document.getElementById("gmPage"), words = XW();
  for (const button of host.querySelectorAll("[data-gm]")) if (!ME.may.includes(button.dataset.gm)) button.remove();
  for (const row of host.querySelectorAll(".gm-row")) if (!row.querySelector("[data-gm]")) row.remove();
  if (host.querySelector(".gm-console")) host.insertAdjacentHTML("beforeend", '<section class="card"><h2>' + esc(words.soonTitle) + "</h2><ul>" + words.soon.map(s => "<li>" + esc(s) + "</li>").join("") + "</ul></section>");
}

document.addEventListener("DOMContentLoaded", () => {
  const draw = renderGm;
  renderGm = () => { if (!ME.level) return; draw(); trimGm(); };
  window.addEventListener("hashchange", showShared);
  document.getElementById("langButton").addEventListener("click", () => { renderAccess(); showShared(); });
  renderAccess();
  showShared();
  loadMe();
  setInterval(() => { if (!document.hidden) loadMe(); }, 60000);
});
