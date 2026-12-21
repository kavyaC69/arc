import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "ARC — Adaptive Reasoning Core", description: "Enterprise intelligence and agentic automation platform." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }
