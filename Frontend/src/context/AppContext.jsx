import React, { createContext, useContext, useState, useEffect, useCallback } from "react";
import { PLAYER_PROFILE, INITIAL_NOTIFICATIONS } from "../data/mockVillage";
import { TROOPS, SPELLS, HEROES } from "../data/mockTroops";
import { STRATEGIES, ATTACK_STEPS } from "../data/mockStrategies";
import { INITIAL_LIVE_EVENTS } from "../data/mockAgents";
import { UPGRADE_PRIORITIES, INITIAL_SCHEDULE_TASKS } from "../data/mockUpgrades";

const STORAGE_KEY = "warroom_ai_state_v1";

const defaultTroopMap = Object.fromEntries(TROOPS.map((t) => [t.id, t.level]));
const defaultSpellMap = Object.fromEntries(SPELLS.map((s) => [s.id, s.level]));
const defaultHeroMap = Object.fromEntries(HEROES.map((h) => [h.id, h.level]));

const AppContext = createContext(null);

function loadPersisted() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

export function AppProvider({ children }) {
  const saved = loadPersisted();

  const [player, setPlayer] = useState(saved.player || PLAYER_PROFILE);
  const [notifications, setNotifications] = useState(INITIAL_NOTIFICATIONS);
  const [toasts, setToasts] = useState([]);

  // Enemy Base state (supports uploaded screenshot data URL or built-in interactive SVG war base)
  const [uploadedBaseImage, setUploadedBaseImage] = useState(saved.uploadedBaseImage || null);
  const [uploadedBaseName, setUploadedBaseName] = useState(saved.uploadedBaseName || "Crimson Citadel (Demo TH15 Base)");
  const [baseAnalysisDone, setBaseAnalysisDone] = useState(saved.baseAnalysisDone ?? true);

  // Strategy & Personalization state
  const [selectedStrategyId, setSelectedStrategyId] = useState(saved.selectedStrategyId || "hydra-clone");
  const [preferredStyle, setPreferredStyle] = useState(saved.preferredStyle || PLAYER_PROFILE.preferredStyle);
  const [troopLevels, setTroopLevels] = useState(saved.troopLevels || defaultTroopMap);
  const [spellLevels, setSpellLevels] = useState(saved.spellLevels || defaultSpellMap);
  const [heroLevels, setHeroLevels] = useState(saved.heroLevels || defaultHeroMap);
  const [customArmy, setCustomArmy] = useState(saved.customArmy || STRATEGIES[0].army);
  const [strategyApproved, setStrategyApproved] = useState(saved.strategyApproved ?? false);

  // Battle Companion Popup state
  const [companionOpen, setCompanionOpen] = useState(saved.companionOpen ?? false);
  const [companionMinimized, setCompanionMinimized] = useState(false);
  const [companionPaused, setCompanionPaused] = useState(false);
  const [currentAttackStep, setCurrentAttackStep] = useState(saved.currentAttackStep ?? 0);
  const [completedAttackSteps, setCompletedAttackSteps] = useState(saved.completedAttackSteps || []);

  // Live War Room state
  const [warRoomStatus, setWarRoomStatus] = useState("Running"); // Idle | Running | Paused | Stopped
  const [liveEvents, setLiveEvents] = useState(INITIAL_LIVE_EVENTS);

  // Upgrades state
  const [upgradePriorities, setUpgradePriorities] = useState(saved.upgradePriorities || UPGRADE_PRIORITIES);
  const [scheduleTasks, setScheduleTasks] = useState(saved.scheduleTasks || INITIAL_SCHEDULE_TASKS);

  // Settings state
  const [settings, setSettings] = useState(
    saved.settings || {
      animations: true,
      autoOpenCompanion: true,
      soundBadges: true,
      demoWatermarks: true,
    }
  );

  // Persist key state cleanly
  useEffect(() => {
    try {
      const payload = {
        player,
        uploadedBaseImage,
        uploadedBaseName,
        baseAnalysisDone,
        selectedStrategyId,
        preferredStyle,
        troopLevels,
        spellLevels,
        heroLevels,
        customArmy,
        strategyApproved,
        companionOpen,
        currentAttackStep,
        completedAttackSteps,
        upgradePriorities,
        scheduleTasks,
        settings,
      };
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    } catch {
      // Ignore quota errors on large base64 uploads
    }
  }, [
    player,
    uploadedBaseImage,
    uploadedBaseName,
    baseAnalysisDone,
    selectedStrategyId,
    preferredStyle,
    troopLevels,
    spellLevels,
    heroLevels,
    customArmy,
    strategyApproved,
    companionOpen,
    currentAttackStep,
    completedAttackSteps,
    upgradePriorities,
    scheduleTasks,
    settings,
  ]);

  const addToast = useCallback((title, message, tone = "gold") => {
    const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    setToasts((prev) => [...prev.slice(-3), { id, title, message, tone }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3800);
  }, []);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const addLiveEvent = useCallback((source, level, message) => {
    const now = new Date();
    const time = now.toTimeString().slice(0, 8);
    setLiveEvents((prev) => [
      { id: `ev-${Date.now()}`, time, source, level, message },
      ...prev.slice(0, 24),
    ]);
  }, []);

  const selectStrategy = useCallback(
    (id) => {
      const found = STRATEGIES.find((s) => s.id === id);
      if (!found) return;
      setSelectedStrategyId(id);
      setCustomArmy(found.army);
      addToast("Strategy Selected", `${found.name} loaded into Blueprint & Companion.`, "green");
      addLiveEvent("Chief Aryan", "info", `Switched active strategy to ${found.name}.`);
    },
    [addToast, addLiveEvent]
  );

  const toggleAttackStepComplete = useCallback(
    (stepNum) => {
      setCompletedAttackSteps((prev) => {
        const exists = prev.includes(stepNum);
        const next = exists ? prev.filter((s) => s !== stepNum) : [...prev, stepNum];
        if (!exists && stepNum - 1 === currentAttackStep && currentAttackStep < ATTACK_STEPS.length - 1) {
          setCurrentAttackStep(currentAttackStep + 1);
        }
        return next;
      });
    },
    [currentAttackStep]
  );

  const resetAttackProgress = useCallback(() => {
    setCompletedAttackSteps([]);
    setCurrentAttackStep(0);
    addToast("Attack Simulation Reset", "All 7 attack phases cleared for a fresh run.", "sky");
  }, [addToast]);

  const resetDemoStorage = useCallback(() => {
    localStorage.removeItem(STORAGE_KEY);
    window.location.reload();
  }, []);

  const unreadCount = notifications.filter((n) => !n.read).length;

  const markAllNotificationsRead = useCallback(() => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  }, []);

  const activeStrategy = STRATEGIES.find((s) => s.id === selectedStrategyId) || STRATEGIES[0];

  return (
    <AppContext.Provider
      value={{
        player,
        setPlayer,
        notifications,
        unreadCount,
        markAllNotificationsRead,
        toasts,
        addToast,
        dismissToast,
        uploadedBaseImage,
        setUploadedBaseImage,
        uploadedBaseName,
        setUploadedBaseName,
        baseAnalysisDone,
        setBaseAnalysisDone,
        selectedStrategyId,
        activeStrategy,
        selectStrategy,
        preferredStyle,
        setPreferredStyle,
        troopLevels,
        setTroopLevels,
        spellLevels,
        setSpellLevels,
        heroLevels,
        setHeroLevels,
        customArmy,
        setCustomArmy,
        strategyApproved,
        setStrategyApproved,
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
        warRoomStatus,
        setWarRoomStatus,
        liveEvents,
        addLiveEvent,
        upgradePriorities,
        setUpgradePriorities,
        scheduleTasks,
        setScheduleTasks,
        settings,
        setSettings,
        resetDemoStorage,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
