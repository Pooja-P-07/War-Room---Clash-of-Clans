import React from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useNavigate } from "react-router-dom";
import {
  Bot,
  ChevronLeft,
  ChevronRight,
  CheckCircle2,
  Pause,
  Play,
  Minimize2,
  Maximize2,
  X,
  AlertTriangle,
  Map,
  Swords,
  GripHorizontal,
} from "lucide-react";
import { useApp } from "../../context/AppContext";
import { ATTACK_STEPS } from "../../data/mockStrategies";
import { GameBadge, GameButton, ProgressBar } from "../game-ui/GameUI";

export function BattleCompanionPopup() {
  const navigate = useNavigate();
  const {
    companionOpen,
    setCompanionOpen,
    companionMinimized,
    setCompanionMinimized,
    companionPaused,
    setCompanionPaused,
    currentAttackStep,
    setCurrentAttackStep,
    completedAttackSteps,
    toggleAttackStepComplete,
    resetAttackProgress,
    addToast,
  } = useApp();

  const stepData = ATTACK_STEPS[currentAttackStep] || ATTACK_STEPS[0];
  const isCompleted = completedAttackSteps.includes(stepData.step);
  const allCompleted = completedAttackSteps.length >= ATTACK_STEPS.length;
  const isLastStep = currentAttackStep === ATTACK_STEPS.length - 1;

  const handleNext = () => {
    if (currentAttackStep < ATTACK_STEPS.length - 1) {
      setCurrentAttackStep(currentAttackStep + 1);
    }
  };

  const handlePrev = () => {
    if (currentAttackStep > 0) {
      setCurrentAttackStep(currentAttackStep - 1);
    }
  };

  const handleCompleteStep = () => {
    toggleAttackStepComplete(stepData.step);
    addToast(
      isCompleted ? "Step Unmarked" : `Step ${stepData.step} Completed`,
      isCompleted ? stepData.title : "Companion advanced to next tactical cue.",
      isCompleted ? "sky" : "green"
    );
  };

  return (
    <AnimatePresence>
      {companionOpen && (
        <motion.div
          drag
          dragMomentum={false}
          initial={{ opacity: 0, y: 24, scale: 0.94 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 20, scale: 0.94 }}
          className="fixed bottom-4 right-4 z-50 w-[calc(100vw-2rem)] sm:w-[370px] coc-wood-panel p-0 overflow-hidden shadow-2xl"
        >
          {/* Draggable Companion Title Bar */}
          <div className="cursor-grab active:cursor-grabbing bg-gradient-to-r from-[#4B2B17] via-[#5E371F] to-[#4B2B17] px-3.5 py-2.5 border-b-2 border-[#A66B3D] flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 min-w-0">
              <div className="w-7 h-7 rounded-lg bg-[#F5BD45] text-[#3B2007] flex items-center justify-center shrink-0 shadow">
                <Bot className="w-4 h-4" />
              </div>
              <div className="min-w-0">
                <div className="flex items-center gap-1.5">
                  <span className="font-display text-sm text-[#FFD97D] tracking-wide truncate">
                    BATTLE COMPANION
                  </span>
                  <GripHorizontal className="w-3.5 h-3.5 text-[#D8B48A] shrink-0" />
                </div>
                <p className="text-[10px] font-extrabold uppercase tracking-wider text-[#BFE898]">
                  Step {stepData.step} of {ATTACK_STEPS.length} • Demo Guidance
                </p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                onClick={() => setCompanionPaused((p) => !p)}
                title={companionPaused ? "Resume guidance" : "Pause guidance"}
                className="p-1.5 rounded-lg bg-[#2E1A0E] hover:bg-[#75A947] text-[#FFF9E8] transition-colors"
              >
                {companionPaused ? <Play className="w-3.5 h-3.5" /> : <Pause className="w-3.5 h-3.5" />}
              </button>
              <button
                onClick={() => setCompanionMinimized((m) => !m)}
                title={companionMinimized ? "Expand" : "Minimize"}
                className="p-1.5 rounded-lg bg-[#2E1A0E] hover:bg-[#A66B3D] text-[#FFF9E8] transition-colors"
              >
                {companionMinimized ? <Maximize2 className="w-3.5 h-3.5" /> : <Minimize2 className="w-3.5 h-3.5" />}
              </button>
              <button
                onClick={() => setCompanionOpen(false)}
                title="Close Companion"
                className="p-1.5 rounded-lg bg-[#2E1A0E] hover:bg-[#D84B42] text-[#FFF9E8] transition-colors"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          {!companionMinimized && (
            <div className="p-3.5 space-y-3 bg-[#243E2C]/95">
              {/* Progress */}
              <div className="flex items-center justify-between gap-2 text-xs font-bold">
                <GameBadge tone={companionPaused ? "stone" : "green"}>
                  {companionPaused ? "Guidance Paused" : stepData.phase}
                </GameBadge>
                <span className="text-[#FFD97D]">
                  {completedAttackSteps.length}/{ATTACK_STEPS.length} Done
                </span>
              </div>
              <ProgressBar
                value={completedAttackSteps.length}
                max={ATTACK_STEPS.length}
                tone="gold"
                height="h-2.5"
              />

              {/* Primary Cue */}
              <div className="coc-parchment p-3 space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-black uppercase tracking-wider text-[#8C4D14]">
                    STEP {stepData.step} — {stepData.title.toUpperCase()}
                  </span>
                  {isCompleted && (
                    <span className="inline-flex items-center gap-1 text-[11px] font-extrabold text-[#315B35]">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Done
                    </span>
                  )}
                </div>
                <p className="text-sm font-extrabold text-[#352012] leading-snug">
                  {stepData.description}
                </p>
                <div className="pt-1 flex flex-wrap gap-1.5 text-[11px] font-bold">
                  <span className="px-2 py-0.5 rounded bg-[#70452B]/15 text-[#5D3319]">
                    Troops: {stepData.troops}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-[#B65BDF]/15 text-[#57234F]">
                    Spells: {stepData.spells}
                  </span>
                </div>
              </div>

              {/* Warning Banner */}
              <div className="rounded-xl bg-[#D84B42]/20 border border-[#D84B42]/70 px-3 py-2 flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 text-[#FF9D96] shrink-0 mt-0.5" />
                <p className="text-xs font-bold text-[#FFE3E1] leading-snug">
                  {stepData.warning}
                </p>
              </div>

              {/* Controls */}
              <div className="flex items-center justify-between gap-2">
                <GameButton
                  variant="stone"
                  size="sm"
                  onClick={handlePrev}
                  disabled={currentAttackStep === 0}
                >
                  <ChevronLeft className="w-3.5 h-3.5" /> Prev
                </GameButton>

                {allCompleted && isLastStep ? (
                  <div className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#315B35]/90 border border-[#9FE062]/60 text-xs font-extrabold text-[#FFF9E8] select-none">
                    <CheckCircle2 className="w-3.5 h-3.5 text-[#9FE062]" />
                    Completed
                  </div>
                ) : (
                  <GameButton
                    variant={isCompleted ? "wood" : "green"}
                    size="sm"
                    onClick={handleCompleteStep}
                    className="flex-1"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    {isCompleted ? "Completed" : "Mark Complete"}
                  </GameButton>
                )}

                {allCompleted && isLastStep ? (
                  <GameButton
                    variant="red"
                    size="sm"
                    onClick={() => {
                      resetAttackProgress();
                      setCompanionOpen(false);
                    }}
                  >
                    End <X className="w-3.5 h-3.5" />
                  </GameButton>
                ) : (
                  <GameButton
                    variant="stone"
                    size="sm"
                    onClick={handleNext}
                    disabled={isLastStep}
                  >
                    Next <ChevronRight className="w-3.5 h-3.5" />
                  </GameButton>
                )}
              </div>

              {/* Quick Navigation */}
              <div className="pt-1 border-t border-[#497A4A]/50 flex items-center justify-between gap-2">
                <button
                  onClick={() => navigate("/battle/blueprint")}
                  className="inline-flex items-center gap-1.5 text-xs font-extrabold text-[#9BE2FF] hover:text-[#F5BD45] transition-colors"
                >
                  <Map className="w-3.5 h-3.5" /> Full Blueprint
                </button>
                <button
                  onClick={() => navigate("/battle/progress")}
                  className="inline-flex items-center gap-1.5 text-xs font-extrabold text-[#FFD97D] hover:text-white transition-colors"
                >
                  <Swords className="w-3.5 h-3.5" /> Attack Progress
                </button>
              </div>
            </div>
          )}
        </motion.div>
      )}
    </AnimatePresence>
  );
}
