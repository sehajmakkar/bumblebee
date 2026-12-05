import { AssistantProvider } from "@/components/assistant-provider";
import { Hero, Nav } from "@/components/site/hero";
import { Apps } from "@/components/site/apps";
import { Faq, Footer, Hands, Listening, Pipeline, Status } from "@/components/site/sections";

export default function MarbleHome() {
  return (
    <AssistantProvider>
      <Nav />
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
