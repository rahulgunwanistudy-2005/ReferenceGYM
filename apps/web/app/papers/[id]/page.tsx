import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ReviewDesk } from "@/components/desk/review-desk";
import { catalogue, PRACTICE_ID, readPaper } from "@/lib/data";

type Props = { params: Promise<{ id: string }> };

export const dynamicParams = false;
export const generateStaticParams = () => catalogue.map(({ id }) => ({ id }));

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const paper = catalogue.find((p) => p.id === id);
  // Seeded papers must never be mistaken for the published article in a search result.
  return { title: `Review: ${paper?.title ?? "paper"}`, robots: { index: false } };
}

export default async function ReviewPage({ params }: Props) {
  const { id } = await params;
  const paper = await readPaper(id);
  if (!paper) notFound();
  return <ReviewDesk paper={paper} sample={id === PRACTICE_ID} />;
}
