import { AssistantProvider } from "@/components/assistant-provider";
import { Hero } from "@/components/site/hero";
import { Apps } from "@/components/site/apps";
import { Faq, Footer, Hands, Listening, Pipeline, Status } from "@/components/site/sections";

export default function Home() {
  return (
    <AssistantProvider>
      <main>
        <Hero art="marble" />
        <Apps />
        <Pipeline />
        <Listening />
        <Hands />
        <Status />
        <Faq />
      </main>
      <Footer />
    </AssistantProvider>
  );
}
