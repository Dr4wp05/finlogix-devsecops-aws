"use strict";

// El JWT vive SOLO en memoria: nunca localStorage ni sessionStorage.
let jwtToken = null;
let jwtExpiresAt = 0;
let expiryTimer = null;

const els = {
  form: document.getElementById("login-form"),
  username: document.getElementById("username"),
  password: document.getElementById("password"),
  session: document.getElementById("session-info"),
  logout: document.getElementById("logout"),
  healthBtn: document.getElementById("health-check"),
  healthStatus: document.getElementById("health-status"),
  liqBtn: document.getElementById("load-liqu"),
  liqStatus: document.getElementById("liq-status"),
  liqList: document.getElementById("liq-list"),
};

function setStatus(element, message, isError = false) {
  element.textContent = String(message);
  element.classList.toggle("error", Boolean(isError));
}

function isTokenValid() {
  return Boolean(jwtToken) && Date.now() < jwtExpiresAt;
}

function clearSession() {
  jwtToken = null;
  jwtExpiresAt = 0;
  if (expiryTimer) {
    clearTimeout(expiryTimer);
    expiryTimer = null;
  }
  els.logout.hidden = true;
  els.liqList.replaceChildren();
  setStatus(els.session, "Sesión no iniciada.");
}

function scheduleExpiry(seconds) {
  if (expiryTimer) {
    clearTimeout(expiryTimer);
    expiryTimer = null;
  }
  if (!seconds || seconds <= 0) {
    return;
  }
  expiryTimer = setTimeout(() => {
    clearSession();
    setStatus(els.session, "Sesión expirada.", true);
  }, seconds * 1000);
}

async function parseJson(response) {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

function formatClp(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) {
    return "$ -";
  }
  return new Intl.NumberFormat("es-CL", {
    style: "currency",
    currency: "CLP",
    maximumFractionDigits: 0,
  }).format(number);
}

// Todo nodo dinámico se construye con createElement/textContent (anti-XSS).
function renderLiquidaciones(items) {
  els.liqList.replaceChildren();
  for (const item of items) {
    const li = document.createElement("li");
    li.className = "liq-item";

    const title = document.createElement("h3");
    title.textContent = `${item.id} · ${item.periodo}`;
    li.appendChild(title);

    const meta = document.createElement("p");
    meta.className = "muted";
    meta.textContent = `${item.transportista} (${item.rut}) · Estado: ${item.estado}`;
    li.appendChild(meta);

    const amount = document.createElement("p");
    amount.className = "amount";
    amount.textContent = formatClp(item.monto_clp);
    li.appendChild(amount);

    const guias = document.createElement("ul");
    for (const guia of Array.isArray(item.guias) ? item.guias : []) {
      const guiaItem = document.createElement("li");
      guiaItem.textContent =
        `Guía ${guia.folio}: ${guia.origen} → ${guia.destino} · ` +
        formatClp(guia.monto_clp);
      guias.appendChild(guiaItem);
    }
    li.appendChild(guias);
    els.liqList.appendChild(li);
  }
}

els.form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setStatus(els.session, "Autenticando...");
  try {
    const response = await fetch("/api/v1/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: els.username.value,
        password: els.password.value,
      }),
    });
    const data = await parseJson(response);
    if (!response.ok || !data || !data.access_token) {
      throw new Error("Credenciales inválidas.");
    }
    jwtToken = data.access_token;
    jwtExpiresAt = Date.now() + Number(data.expires_in || 0) * 1000;
    els.password.value = "";
    els.logout.hidden = false;
    scheduleExpiry(Number(data.expires_in || 0));
    setStatus(els.session, "Sesión iniciada.");
  } catch (error) {
    clearSession();
    setStatus(els.session, error.message || "Error de autenticación.", true);
  }
});

els.logout.addEventListener("click", () => {
  clearSession();
});

els.healthBtn.addEventListener("click", async () => {
  setStatus(els.healthStatus, "Consultando...");
  try {
    const response = await fetch("/health", {
      headers: { Accept: "application/json" },
    });
    const data = await parseJson(response);
    if (!response.ok || !data) {
      throw new Error("Servicio no disponible.");
    }
    setStatus(els.healthStatus, `Estado: ${data.status} (${data.service}).`);
  } catch (error) {
    setStatus(els.healthStatus, error.message || "Servicio no disponible.", true);
  }
});

els.liqBtn.addEventListener("click", async () => {
  if (!isTokenValid()) {
    clearSession();
    setStatus(els.liqStatus, "Debe iniciar sesión nuevamente.", true);
    return;
  }
  setStatus(els.liqStatus, "Cargando...");
  try {
    const response = await fetch("/api/v1/liquidaciones", {
      headers: {
        Authorization: `Bearer ${jwtToken}`,
        Accept: "application/json",
      },
    });
    if (response.status === 401) {
      clearSession();
      throw new Error("Sesión expirada o token inválido.");
    }
    const data = await parseJson(response);
    if (!response.ok || !data) {
      throw new Error("No fue posible cargar las liquidaciones.");
    }
    renderLiquidaciones(Array.isArray(data.items) ? data.items : []);
    setStatus(els.liqStatus, `Total: ${data.total ?? 0} liquidaciones.`);
  } catch (error) {
    setStatus(
      els.liqStatus,
      error.message || "Error al cargar liquidaciones.",
      true,
    );
  }
});

clearSession();
setStatus(els.healthStatus, "Sin verificar.");
