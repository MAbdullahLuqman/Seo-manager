import type { Metadata } from "next";
import { LoginClient } from "@/app/login/login-client";

export const metadata: Metadata = {
  title: "Login",
  description: "Sign in with Google to connect Search Console.",
};

export default function LoginPage() {
  return <LoginClient />;
}
