import type { Metadata } from "next";
import { OnboardingClient } from "@/app/onboarding/onboarding-client";

export const metadata: Metadata = {
  title: "Onboarding",
  description: "Sign in and connect Google Search Console.",
};

export default function OnboardingPage() {
  return <OnboardingClient />;
}
