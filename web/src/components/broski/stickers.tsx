"use client";

import {
  BananaCatSunglasses,
  Dolphin,
  DumplingCat,
  FlameCat,
  FlapjackOctopus,
  JuiceBoxCat,
  PinkCrocGoldStar,
  PinkDino,
  PopcornCat,
  SeaTurtle,
  SleepyFox,
  Snail,
  type NamedStickerProps,
} from "trazo-stickers";
import type { PartnerId } from "@/config/site";

const map: Record<PartnerId, React.FC<NamedStickerProps>> = {
  "pink-croc": PinkDino,
  "star-croc": PinkCrocGoldStar,
  "sleepy-fox": SleepyFox,
  "cool-cat": BananaCatSunglasses,
  "dumpling-cat": DumplingCat,
  "flame-cat": FlameCat,
  octopus: FlapjackOctopus,
  turtle: SeaTurtle,
  snail: Snail,
  "popcorn-cat": PopcornCat,
  "juice-cat": JuiceBoxCat,
  dolphin: Dolphin,
};

export function PartnerSticker({ id, ...props }: { id: PartnerId } & NamedStickerProps) {
  const S = map[id];
  return <S {...props} />;
}
