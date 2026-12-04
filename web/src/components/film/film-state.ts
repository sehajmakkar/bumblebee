// Shared, mutable state the render loop reads every frame. React writes it;
// nothing here triggers a re-render (the canvas loop owns the frame clock).
export const film = {
  /** 0 = dusk, 0.5 = blue hour, 1 = night. Driven by scroll. */
  phase: 0,
  /** Target loudness of the "voice" wave, 0..1. The loop eases toward it. */
  voice: 0,
  /** Text written into the sky. */
  name: "",
  /** Bumped when `name` changes so the loop redraws the mask. */
  nameVersion: 0,
};

export function setFilmName(name: string) {
  film.name = name;
  film.nameVersion++;
}
