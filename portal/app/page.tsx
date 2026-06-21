import { redirect } from "next/navigation";

// Authenticated entry point. Middleware bounces unauthenticated users to /login; signed-in users
// land on the command-centre overview.
export default function Home() {
  redirect("/overview");
}
