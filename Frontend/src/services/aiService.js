/**
 * Frontend-only service layer structured for future backend / AI / RL API integration.
 * All responses here are deterministic or simulated demo outputs.
 */

import { DETECTED_STRUCTURES, OVERLAY_MARKERS } from "../data/mockBaseAnalysis";
import { STRATEGIES } from "../data/mockStrategies";

export async function analyzeEnemyBaseDemo(imageMeta) {
  await new Promise((r) => setTimeout(r, 900));
  return {
    status: "completed",
    isDemoOutput: true,
    scannedAt: new Date().toLocaleTimeString(),
    imageName: imageMeta?.name || "crimson-citadel-th15.svg",
    structures: DETECTED_STRUCTURES,
    overlays: OVERLAY_MARKERS,
  };
}

export function generatePersonalizedStrategyDemo({ preferredStyle, troopLevels, heroLevels, selectedId }) {
  const base = STRATEGIES.find((s) => s.id === selectedId) || STRATEGIES[0];
  return {
    ...base,
    isDemoOutput: true,
    tunedForStyle: preferredStyle,
    queenLevel: heroLevels?.aq ?? 89,
    dragonLevel: troopLevels?.dragon ?? 10,
  };
}
