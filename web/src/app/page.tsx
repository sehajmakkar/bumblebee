import { AssistantProvider } from "@/components/assistant-provider";
import { AsciiFilm } from "@/components/film/ascii-film";
import { JoinScene, NameScene, TitleScene } from "@/components/film/scenes";

// v2 prototype: the signature visual + three scenes. The rest of the story
// (voice numbers, hands on your Mac, safety, credits) comes after sign-off.
export default function Home() {
  return (
    <AssistantProvider>
      <AsciiFilm />
      <main>
        <TitleScene />
        <NameScene />
        <JoinScene />
      </main>
    </AssistantProvider>
  );
}
