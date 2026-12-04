import { AssistantProvider } from "@/components/assistant-provider";
import { BuildLog, Faq, FinalCta, Footer } from "@/components/sections/closing";
import { Hero, Modes, Nav } from "@/components/sections/hero";
import { Mac, Safety } from "@/components/sections/mac";
import { MakeItYours } from "@/components/sections/make-it-yours";
import { Voice } from "@/components/sections/voice";

export default function Home() {
  return (
    <AssistantProvider>
      <Nav />
      <main>
        <Hero />
        <Modes />
        <MakeItYours />
        <Voice />
        <Mac />
        <Safety />
        <BuildLog />
        <Faq />
        <FinalCta />
      </main>
      <Footer />
    </AssistantProvider>
  );
}
