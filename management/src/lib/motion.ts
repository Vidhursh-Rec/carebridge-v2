// Motion presets (apple-design + emil-design-eng): critically-damped springs by default,
// full transform strings (GPU, not main-thread x/y shorthands), bounce only after a user action,
// hover only on real pointers, cross-fades when the user prefers reduced motion.
import type { Transition, Variants } from "motion/react";

/** Default UI spring: damping 1.0 (no overshoot), response ~0.35 s. */
export const SPRING: Transition = { type: "spring", bounce: 0, duration: 0.35 };
/** Only after a user action that carries intent (e.g. clicking the fox). */
export const SPRING_BOUNCY: Transition = { type: "spring", bounce: 0.35, duration: 0.45 };

/** True on devices with a real hover pointer (mouse/trackpad). Taps on touch screens are not hovers. */
export const CAN_HOVER =
  typeof window !== "undefined" && window.matchMedia?.("(hover: hover) and (pointer: fine)").matches;

/** Page content appears at once: no staggered fade-in on data screens (staff open these all day).
 *  Kept as no-op variants so existing callers stay valid. */
export function stagger(_count: number, _reduced: boolean | null): Variants {
  return { hidden: {}, show: {} };
}

export function rise(_reduced: boolean | null): Variants {
  return { hidden: {}, show: {} };
}

const PRESS: Transition = { type: "spring", bounce: 0, duration: 0.2 };

/** Press feedback on pointer-down (everywhere); lift on hover only with a real pointer. */
export const PRESSABLE = {
  ...(CAN_HOVER ? { whileHover: { transform: "translateY(-2px)" } } : {}),
  whileTap: { transform: "scale(0.98)" },
  transition: PRESS,
};

/** Hover lift only (cards that aren't pressable). */
export const LIFT = CAN_HOVER ? { whileHover: { transform: "translateY(-2px)" }, transition: PRESS } : {};
