import { AssistantProvider } from "@/components/assistant-provider";
import { Hero, Nav } from "@/components/broski/hero";
import { Does, Faq, Footer, Picker, Safe } from "@/components/broski/sections";

export default function Home() {
  return (
    <AssistantProvider>
      <Nav />
      <main>
        <Hero />
        <Picker />
        <Does />
        <Safe />
        <Faq />
      </main>
      <Footer />
    </AssistantProvider>
  );
}
