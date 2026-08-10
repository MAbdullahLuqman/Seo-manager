import type { Metadata } from "next";
import { AuthProvider } from "@/context/AuthContext";
import { AppSidebar, MobileNav } from "@/components/app-sidebar";
import "@/styles.css";

export const metadata: Metadata = {
  title: {
    default: "Searchlight - SEO Management Dashboard",
    template: "%s - Searchlight SEO Console",
  },
  description:
    "A clean dashboard for Google Search Console and Google Analytics data backed by PostgreSQL.",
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
