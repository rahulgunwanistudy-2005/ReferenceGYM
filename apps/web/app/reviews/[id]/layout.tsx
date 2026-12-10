import type { Metadata } from "next";
import { ReviewShell } from "@/components/review/review-shell";

export const metadata: Metadata = { title: "Your review", robots: { index: false } };

export default async function ReviewLayout({
  params,
  children,
}: {
  params: Promise<{ id: string }>;
  children: React.ReactNode;
}) {
  const { id } = await params;
  return <ReviewShell id={id}>{children}</ReviewShell>;
}
