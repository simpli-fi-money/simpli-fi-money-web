import { createClient } from "@supabase/supabase-js";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default async function handler(request, response) {
  if (request.method !== "POST") {
    response.setHeader("Allow", "POST");
    return response.status(405).json({ error: "Method not allowed." });
  }

  const { email, company = "", website = "" } = request.body ?? {};
  if (website) return response.status(200).json({ ok: true });
  if (typeof email !== "string" || !EMAIL_PATTERN.test(email) || email.length > 254) {
    return response.status(400).json({ error: "Enter a valid email address." });
  }

  const url = process.env.SUPABASE_URL;
  const serviceRoleKey = process.env.SUPABASE_SERVICE_ROLE_KEY;
  if (!url || !serviceRoleKey) {
    return response.status(503).json({ error: "Early access is not configured yet." });
  }

  const supabase = createClient(url, serviceRoleKey, {
    auth: { persistSession: false, autoRefreshToken: false }
  });
  const { error } = await supabase.from("early_access_requests").upsert(
    {
      email: email.trim().toLowerCase(),
      company: typeof company === "string" ? company.trim().slice(0, 120) : "",
      product: "simpli-fi-admin",
      source: "simpli-fi-money-web"
    },
    { onConflict: "email,product" }
  );

  if (error) {
    console.error("early_access_insert_failed", { code: error.code });
    return response.status(500).json({ error: "We could not save that request. Try again shortly." });
  }
  return response.status(200).json({ ok: true });
}
