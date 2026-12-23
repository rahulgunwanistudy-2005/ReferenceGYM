import type { Metadata, Viewport } from "next";
import { IBM_Plex_Mono, Newsreader, Schibsted_Grotesk } from "next/font/google";
import { SiteFooter, SiteHeader } from "@/components/site";
import { WakeApi } from "@/components/wake-api";
import { PITCH } from "@/lib/copy";
import "./globals.css";

const newsreader = Newsreader({
  subsets: ["latin"],
  style: ["normal", "italic"],
  variable: "--font-newsreader",
  axes: ["opsz"],
});
const schibsted = Schibsted_Grotesk({ subsets: ["latin"], variable: "--font-schibsted" });
const plex = IBM_Plex_Mono({ subsets: ["latin"], weight: ["400", "500"], variable: "--font-plex" });

const site = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(site),
  title: { default: "Referee Gym", template: "%s – Referee Gym" },
  description: PITCH,
  openGraph: { title: "Referee Gym", description: PITCH, type: "website" },
};

export const viewport: Viewport = { themeColor: "#dbe0db" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${newsreader.variable} ${schibsted.variable} ${plex.variable}`}>
      <body>
        <a className="button skip" href="#main">
          Skip to content
        </a>
        <SiteHeader />
        <main id="main">{children}</main>
        <SiteFooter />
        <WakeApi />
      </body>
    </html>
  );
}
