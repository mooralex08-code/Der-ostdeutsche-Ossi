const config = JSON.parse(document.getElementById("config")!.textContent!);
const cloud = !!(config.url || config.key);
const storageKey = "lumiro.v1:" + location.pathname.replace(/index\.html$/, "");
let token = "",
  email = "";
async function api(op: string, body: any = {}): Promise<any> {
  try {
    if (!cloud) {
      if (config.snapshot) return { data: config.snapshot, admin: false };
      const prev = JSON.parse(localStorage.getItem(storageKey) || '{"rev":0}');
      if (op === "save") {
        if (body.rev !== prev.rev)
          return { error: "Änderung in einem anderen Tab. Bitte neu laden." };
        localStorage.setItem(
          storageKey,
          JSON.stringify({ data: body.data, rev: prev.rev + 1 }),
        );
        return { admin: true, data: body.data, rev: prev.rev + 1 };
      }
      return { data: config.backup, ...prev, admin: true };
    }
    if (!/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(config.url) || !config.key)
      return { error: "Supabase-Konfiguration unvollständig." };
    async function request(path: string, method = "GET", payload?: any) {
      const res = await fetch(config.url + path, {
        method,
        headers: {
          apikey: config.key,
          "Content-Type": "application/json",
          ...(token ? { Authorization: "Bearer " + token } : {}),
          ...(method === "PATCH" ? { Prefer: "return=representation" } : {}),
        },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw Error(String(res.status));
      return res.status === 204 ? null : res.json();
    }
    if (op === "send") {
      email = body.email.trim().toLowerCase();
      await request("/auth/v1/otp", "POST", { email, create_user: false });
      return { sent: true };
    }
    if (op === "verify") {
      const r = await request("/auth/v1/verify", "POST", {
        email,
        token: body.code,
        type: "email",
      });
      token = r.access_token;
      return { ok: true };
    }
    if (op === "logout") {
      try {
        await request("/auth/v1/logout?scope=local", "POST");
      } finally {
        token = "";
      }
      return { locked: true };
    }
    if (!token) return { locked: true };
    const route = "/rest/v1/lumiro?id=eq.1";
    const [row] =
      op === "save"
        ? await request(route + "&rev=eq." + body.rev, "PATCH", {
            data: body.data,
            rev: body.rev + 1,
          })
        : await request(route);
    if (!row)
      return { error: "Plan nicht verfügbar oder geändert. Bitte neu laden." };
    const admin = await request("/rest/v1/rpc/lumiro_admin", "POST", {});
    return { admin, email, data: row.data, rev: row.rev };
  } catch (e) {
    if (!cloud)
      return {
        error:
          "Lokaler Speicher nicht verfügbar. Bitte Browser-Einstellungen prüfen.",
      };
    if (String(e) === "Error: 401") token = "";
    return {
      error:
        op === "verify"
          ? "Code ungültig oder abgelaufen."
          : op === "send"
            ? "Versand fehlgeschlagen. Prüfe Adresse und Wartezeit."
            : "Verbindung fehlgeschlagen. Bitte neu anmelden oder die Konfiguration prüfen.",
    };
  }
}
function publish(data: any, backup = false) {
  const doc = document.documentElement.cloneNode(true) as HTMLElement;
  doc.querySelector("#root")!.replaceChildren();
  doc.querySelector("#config")!.textContent = JSON.stringify(
    backup ? { backup: data } : { snapshot: data },
  ).replaceAll("<", "\\u003c");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(["<!doctype html>", doc.outerHTML], { type: "text/html" }),
  );
  a.download = backup ? "lumiro-" + Date.now() + ".html" : "index.html";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}
export { api, publish, cloud };
