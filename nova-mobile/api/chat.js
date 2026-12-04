const buckets = new Map();

export default async function handler(req, res) {
  const origin = req.headers.origin || "";
  const allowed = new Set(["https://nova-mobile-dedkil621.vercel.app", "capacitor://localhost", "https://localhost", "http://localhost"]);
  if (allowed.has(origin)) res.setHeader("Access-Control-Allow-Origin", origin);
  res.setHeader("Vary", "Origin");
  res.setHeader("Access-Control-Allow-Methods", "POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type");
  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method !== "POST") return res.status(405).json({ error: "Method not allowed" });
  if (origin && !allowed.has(origin)) {
    return res.status(403).json({ error: "Origin not allowed" });
  }
  const ip = String(req.headers["x-forwarded-for"] || "unknown").split(",")[0].trim();
  const now = Date.now();
  const bucket = buckets.get(ip) || { start: now, count: 0 };
  if (now - bucket.start > 60000) { bucket.start = now; bucket.count = 0; }
  bucket.count += 1;
  buckets.set(ip, bucket);
  if (bucket.count > 15) return res.status(429).json({ error: "Слишком много запросов. Подожди минуту." });
  const key = process.env.GROQ_API_KEY;
  if (!key) return res.status(503).json({ error: "Сервер NOVA пока не подключён: в Vercel нужно добавить GROQ_API_KEY." });
  const body = req.body || {};
  const messages = Array.isArray(body.messages) ? body.messages : [];
  if (!messages.length || messages.length > 30) return res.status(400).json({ error: "Некорректная история чата." });
  const safe = messages.slice(-20).map(m => ({
    role: m.role === "assistant" ? "assistant" : "user",
    content: String(m.content || "").slice(0, 6000)
  }));
  try {
    const upstream = await fetch("https://api.groq.com/openai/v1/chat/completions", {
      method: "POST",
      headers: { "Authorization": "Bearer " + key, "Content-Type": "application/json" },
      body: JSON.stringify({
        model: "llama-3.3-70b-versatile",
        messages: [{ role: "system", content: "Ты NOVA — полезный, дружелюбный ИИ-помощник. Отвечай на русском, естественно и по делу. Учитывай контекст переписки. Если не знаешь — честно скажи." }, ...safe],
        temperature: 0.7,
        max_tokens: 1200
      })
    });
    const data = await upstream.json();
    if (!upstream.ok) return res.status(502).json({ error: data.error?.message || "ИИ-сервер временно недоступен." });
    return res.status(200).json({ reply: data.choices?.[0]?.message?.content || "Не удалось получить ответ." });
  } catch (e) {
    return res.status(502).json({ error: "Не удалось связаться с ИИ-сервером." });
  }
}
