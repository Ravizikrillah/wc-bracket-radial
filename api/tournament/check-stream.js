export default async function handler(req, res) {
  const { url } = req.query;
  if (!url) {
    return res.status(400).json({ error: "Missing url parameter" });
  }

  // Bypass SSL verification globally for this function execution context
  process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 3000); // 3-second timeout

    const response = await fetch(url, {
      method: "GET",
      headers: {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36"
      },
      signal: controller.signal
    });

    clearTimeout(timeoutId);

    // If it's a 404, the channel is definitely not available.
    // If it's 403 (Forbidden) or similar (like Cloudflare block), it means the page exists and is active.
    const available = response.status !== 404;
    res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
    return res.status(200).json({ available });
  } catch (error) {
    console.warn(`[check-stream] Error checking ${url}:`, error.message);
    
    // Check if the error is an SSL or certificate error
    const errMessage = (error.message || "").toLowerCase();
    if (errMessage.includes("ssl") || errMessage.includes("certificate") || errMessage.includes("cert") || errMessage.includes("depth zero")) {
      // SSL error means the server is online but certificate verification failed
      res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
      return res.status(200).json({ available: true });
    }
    
    // Otherwise assume down (unreachable, timeout, DNS fail, etc.)
    res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
    return res.status(200).json({ available: false });
  }
}
