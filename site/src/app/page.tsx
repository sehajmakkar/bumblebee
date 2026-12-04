import { Customize } from "@/components/sections/customize";
import { Features } from "@/components/sections/features";
import { Footer } from "@/components/sections/footer";
import { Hero } from "@/components/sections/hero";
import { Join } from "@/components/sections/join";
import { Marquee } from "@/components/sections/marquee";
import { Nav } from "@/components/sections/nav";
import { Poster } from "@/components/sections/poster";
import { Principles } from "@/components/sections/principles";
import { Turn } from "@/components/sections/turn";

export default function Page() {
  return (
    <main>
      <Nav />
      <Hero />
      <Marquee />
      <Turn />
      <Customize />
      <Features />
      <Principles />
      <Poster />
      <Join />
      <Footer />
    </main>
  );
}
