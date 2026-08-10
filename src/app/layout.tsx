import type { Metadata } from "next";
import { AuthProvider } from "@/context/AuthContext";
import { AppSidebar, MobileNav } from "@/components/app-sidebar";
import "@/styles.css";

export const metadata: Metadata = {
  title: {
    default: "Searvo - SEO Workflow Manager",
    template: "%s - Searvo",
  },
  description:
    "Klarai's SEO workflow manager for Search Console and Analytics workflows backed by PostgreSQL.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="dark">
      <body>
        <AuthProvider>
          <div className="flex min-h-screen w-full bg-background">
            <AppSidebar />
            <div className="flex min-w-0 flex-1 flex-col">
              <MobileNav />
              <main className="flex-1 px-4 py-6 md:px-8 md:py-8">{children}</main>
            </div>
          </div>
        </AuthProvider>
      </body>
    </html>
  );
}
