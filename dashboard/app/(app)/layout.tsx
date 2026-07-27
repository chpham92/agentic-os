import Nav from "@/components/Nav";
import { createClient } from "@/lib/supabase/server";

// Wraps the authenticated pages with the nav. Middleware guarantees a signed-in
// user here; login lives outside this route group so it renders bare.
export const dynamic = "force-dynamic";

export default async function AppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const supabase = await createClient();
  const { count } = await supabase
    .from("approvals")
    .select("*", { count: "exact", head: true })
    .eq("status", "pending");

  return (
    <>
      <Nav pending={count ?? 0} />
      <main className="shell">{children}</main>
    </>
  );
}
