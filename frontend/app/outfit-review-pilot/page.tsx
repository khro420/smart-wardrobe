import { notFound } from "next/navigation";
import Layout from "@/components/Layout";
import OutfitReviewPilot from "@/components/OutfitReviewPilot";

export const dynamic = "force-dynamic";
export default function OutfitReviewPilotPage() {
  if (process.env.NODE_ENV !== "development") notFound();
  return <Layout><OutfitReviewPilot /></Layout>;
}
