import { AssistantProvider } from "@/components/assistant-provider";
import { Hero } from "@/components/site/hero";
import { Catalogue, Collection, Finale, Pointing, Staircase, Tablets, Temple, Visitors } from "@/components/site/museum";

// The site is a museum: the hero is the entrance, each section a room.
export default function Home() {
  return (
    <AssistantProvider>
      <main>
        <Hero art="marble" />
        <Collection />
        <Pointing />
        <Temple />
        <Tablets />
        <Staircase />
        <Catalogue />
        <Visitors />
      </main>
      <Finale />
    </AssistantProvider>
  );
}
