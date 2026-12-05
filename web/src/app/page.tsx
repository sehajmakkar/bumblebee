import { AssistantProvider } from "@/components/assistant-provider";
import { Hero, Nav } from "@/components/site/hero";
import { Faq, Footer, Hands, Listening, Pipeline, Status } from "@/components/site/sections";

export default function Home() {
  return (
    <AssistantProvider>
      <Nav />
      <main>
        <Hero />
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
