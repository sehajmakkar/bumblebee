import { AssistantProvider } from "@/components/assistant-provider";
import { Actions } from "@/components/site/actions";
import { Hero } from "@/components/site/hero";
import { Collection, Finale, Listening, Pointing, Turn, Visitors } from "@/components/site/museum";

// The site is a museum: the hero is the entrance, each section a room.
export default function Home() {
  return (
    <AssistantProvider>
      <main>
        <Hero art="marble" />
        <Collection />
        <Pointing />
        <Turn />
        <Listening />
        <Actions />
        <Visitors />
      </main>
      <Finale />
    </AssistantProvider>
  );
}
