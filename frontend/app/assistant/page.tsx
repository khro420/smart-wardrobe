import AssistantNavigation from "@/components/AssistantNavigation";
import Layout from "@/components/Layout";
import OutfitAssistant from "@/components/OutfitAssistant";
export default async function AssistantPage({searchParams}:{searchParams:Promise<Record<string,string|string[]|undefined>>}) {
  const query=await searchParams;
  // This reveals an existing research client only. Its authenticated backend
  // opt-in, owner restrictions and independent authorization still apply.
  const developmentCandidate=process.env.NODE_ENV==="development"&&query.development==="recommender";
  return <Layout><AssistantNavigation/><OutfitAssistant developmentCandidate={developmentCandidate}/></Layout>;
}
