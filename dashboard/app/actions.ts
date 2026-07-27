"use server";

import { createClient } from "@/lib/supabase/server";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

// Queue a loop run. The RLS INSERT policy pins status='queued' &
// requested_by='dashboard'; the local poller claims + executes it.
export async function triggerJob(formData: FormData) {
  const loop = String(formData.get("loop") || "");
  if (!loop) return;
  const supabase = await createClient();
  const { error } = await supabase
    .from("jobs")
    .insert({ loop, requested_by: "dashboard", status: "queued" });
  if (error) throw new Error(error.message);
  revalidatePath("/");
}

// Decide a pending approval. Goes through the decide_approval RPC — the ONLY
// path the signed-in user has to touch approvals (no raw UPDATE policy). The
// RPC flips pending -> approved|rejected; the local poller does the actioning.
export async function decideApproval(formData: FormData) {
  const id = String(formData.get("id") || "");
  const decision = String(formData.get("decision") || "");
  const note = String(formData.get("note") || "").trim() || null;
  if (!id || !decision) return;
  const supabase = await createClient();
  const { error } = await supabase.rpc("decide_approval", {
    p_id: id,
    p_decision: decision,
    p_note: note,
  });
  if (error) throw new Error(error.message);
  revalidatePath("/approvals");
  revalidatePath("/");
}

export async function logout() {
  const supabase = await createClient();
  await supabase.auth.signOut();
  redirect("/login");
}
