// 在已登录的 https://web.plaud.cn 页面里，打开 DevTools → Console，粘贴整段回车。
// 找到令牌后会直接复制到剪贴板，控制台只显示首尾几位；再写进 plaud 目录的 .env：PLAUD_TOKEN=<粘贴>（权限 600）。
// 先在本地存储里找；找不到就监听页面接下来发出的请求，从 Authorization 请求头里取。
(() => {
  const JWT = /^(?:bearer\s+)?(eyJ[\w-]+\.[\w-]+\.[\w-]+)$/i;
  const mask = (t) => `${t.slice(0, 8)}…${t.slice(-6)}（共 ${t.length} 位）`;
  const done = (token, from) => {
    token = token.replace(/^bearer\s+/i, "").trim();
    try { copy(token); } catch { navigator.clipboard?.writeText(token).catch(() => {}); }
    console.log(`%c✅ 已复制 Plaud 令牌到剪贴板 ${mask(token)}  来源：${from}`, "color:#16a34a;font-weight:bold");
    console.log("下一步：在 plaud 目录的 .env 里写一行 PLAUD_TOKEN=<粘贴>。别把令牌发给任何人。");
    return true;
  };

  // 1) 本地存储：值本身是 JWT，或值是 JSON 且里面某个字段是 JWT
  const scan = (value, depth = 0) => {
    if (typeof value === "string") {
      const m = value.trim().match(JWT);
      if (m) return m[1];
      if (depth < 3 && /^[[{]/.test(value.trim())) {
        try { return scan(JSON.parse(value), depth + 1); } catch { return null; }
      }
      return null;
    }
    if (value && typeof value === "object" && depth < 4) {
      for (const v of Object.values(value)) { const hit = scan(v, depth + 1); if (hit) return hit; }
    }
    return null;
  };
  for (const [name, store] of [["localStorage", localStorage], ["sessionStorage", sessionStorage]]) {
    for (let i = 0; i < store.length; i++) {
      const key = store.key(i);
      const hit = scan(store.getItem(key) || "");
      if (hit) return done(hit, `${name}.${key}`);
    }
  }
  for (const part of document.cookie.split(";")) {
    const [key, ...rest] = part.trim().split("=");
    const hit = scan(decodeURIComponent(rest.join("=") || ""));
    if (hit) return done(hit, `cookie.${key}`);
  }

  // 2) 兜底：拦截接下来的 fetch / XHR，抓第一个 Authorization 头
  let caught = false;
  const grab = (value, from) => {
    if (caught || !value || !/^bearer\s+\S{20,}/i.test(String(value))) return;
    caught = true;
    done(String(value), from);
  };
  const headerOf = (h) => {
    if (!h) return null;
    if (h instanceof Headers) return h.get("authorization");
    if (Array.isArray(h)) return (h.find(([k]) => /^authorization$/i.test(k)) || [])[1];
    return Object.entries(h).find(([k]) => /^authorization$/i.test(k))?.[1];
  };
  const origFetch = window.fetch;
  window.fetch = function (input, init) {
    grab(headerOf(init?.headers) || (input instanceof Request ? input.headers.get("authorization") : null), "fetch 请求头");
    return origFetch.apply(this, arguments);
  };
  const origSet = XMLHttpRequest.prototype.setRequestHeader;
  XMLHttpRequest.prototype.setRequestHeader = function (k, v) {
    if (/^authorization$/i.test(k)) grab(v, "XHR 请求头");
    return origSet.apply(this, arguments);
  };
  console.log("%c本地存储里没找到令牌，已开始监听请求：随便点开一条录音或切换一下列表（不要刷新页面）。", "color:#d97706;font-weight:bold");
})();
