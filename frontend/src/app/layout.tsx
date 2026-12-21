import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000"),
  title: "ARC — Adaptive Reasoning Core",
  description: "One intelligence. Multiple capabilities. Grounded answers for work you can verify.",
  applicationName: "ARC",
  openGraph: {
    title: "ARC — Adaptive Reasoning Core",
    description: "Ground your team’s work in knowledge you can verify.",
    siteName: "ARC",
    type: "website",
    images: [{ url: "/arc-preview.svg", width: 1200, height: 630, alt: "ARC — Adaptive Reasoning Core" }],
  },
  twitter: {
    card: "summary_large_image",
    title: "ARC — Adaptive Reasoning Core",
    description: "Ground your team’s work in knowledge you can verify.",
    images: ["/arc-preview.svg"],
  },
};
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }
