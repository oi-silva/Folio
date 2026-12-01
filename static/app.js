/* AI-Guided Study Tracker — Full state management, Liquid Glass themes, Pomodoro (with free mode), Cluster Explorer, and AI integrations */

(() => {
  "use strict";

  function getLoadedPlanMeta() {
    const planId = loadedPlanId || plansIndex?.active_plan_id || "";
    const matched = plansIndex?.plans?.find((p) => p.id === planId);
    const planName =
      matched?.name || studyData?.meta?.project_name || "Plano Atual";
    return { planId, planName };
  }

  function buildAgentUpdateCommand() {
    const { planId, planName } = getLoadedPlanMeta();
    const planStamp = planId
      ? `- **Plano ativo:** ${planName} (\`${planId}\`)`
      : `- **Plano ativo:** ${planName}`;
    const locationPart = workspacePath ? ` ("${workspacePath}")` : "";
    const folderHint = planId ? ` (\`data/plans/${planId}/\`)` : "";
    return `${planStamp}\n\nLocalize a pasta do meu Folio${locationPart} e leia o arquivo AGENT_RULES.md lá dentro. Seguindo rigorosamente essas orientações (sem alterar código ou design do app), atualize meus relatórios de progresso e referências exclusivamente para este plano ativo${folderHint}.`;
  }

  function buildFirstAgentPrompt() {
    const locationPart = workspacePath ? ` ("${workspacePath}")` : "";
    return `Localize a pasta do meu Folio${locationPart} e leia o arquivo AGENT_RULES.md lá dentro. Seguindo essas orientações (sem alterar código ou design do app), me diga de forma simples o que tenho pendente hoje e pergunte como quero organizar meus estudos.`;
  }

  const SESSION_CONTEXT_FOOTER =
    "Ao final da nossa sessão de estudos, gere um resumo estruturado pronto para eu colar no meu agente de IA (conforme o Guia do Folio) contendo: [Concluído], [Atualizar / Reagendar], [Novas Tarefas], [Arquivar Dias], [Referências, Critérios & Metas], [Dificuldades Identificadas] e [Próximos Passos] para eu atualizar meu plano.";

  const AGENT_PROFILES = {
    antigravity: {
      name: "Google Antigravity",
      cmdLabel: "Comando Antigravity",
      openLabel: "Abrir no Antigravity",
      installUrl: "https://antigravity.google",
    },
    claude: {
      name: "Claude Code",
      cmdLabel: "Comando Claude",
      openLabel: "Abrir no Claude Code",
      installUrl: "https://docs.anthropic.com/en/docs/claude-code",
    },
    cursor: {
      name: "Cursor",
      cmdLabel: "Comando Cursor",
      openLabel: "Abrir no Cursor",
      installUrl: "https://cursor.com",
    },
    codex: {
      name: "Codex (OpenAI)",
      cmdLabel: "Comando Codex",
      openLabel: "Abrir no Codex",
      installUrl: "https://github.com/openai/codex",
    },
  };

  const API_PROVIDER_META = {
    gemini: {
      label: "Google Gemini (Nível Gratuito)",
      linkUrl: "https://aistudio.google.com/api-keys",
      linkText: "Google AI Studio",
      keyPlaceholder: "Cole sua GEMINI_API_KEY (salva apenas no seu computador)",
      models: [
        { value: "gemini-3.5-flash-lite", label: "gemini-3.5-flash-lite (recomendado)" },
        { value: "gemini-4-hydrogen", label: "gemini-4-hydrogen" },
        { value: "gemini-3.1-flash-lite", label: "gemini-3.1-flash-lite" },
      ],
    },
    claude: {
      label: "Anthropic Claude",
      linkUrl: "https://console.anthropic.com/settings/keys",
      linkText: "Console Anthropic",
      keyPlaceholder: "Cole sua ANTHROPIC_API_KEY (salva apenas no seu computador)",
      models: [
        { value: "claude-haiku-4-5", label: "claude-haiku-4-5 (rápido e econômico)" },
        { value: "claude-sonnet-4-6", label: "claude-sonnet-4-6" },
      ],
    },
    openai: {
      label: "OpenAI (ChatGPT)",
      linkUrl: "https://platform.openai.com/api-keys",
      linkText: "OpenAI Platform",
      keyPlaceholder: "Cole sua OPENAI_API_KEY (salva apenas no seu computador)",
      models: [
        { value: "gpt-4.1-mini", label: "gpt-4.1-mini (rápido e econômico)" },
        { value: "gpt-4o-mini", label: "gpt-4o-mini" },
      ],
    },
  };

  const STATUS_CYCLE = {
    pending: "in_progress",
    in_progress: "done",
    done: "pending",
  };

  const STATUS_LABELS = {
    pending: "Pendente",
    in_progress: "Em progresso",
    done: "Concluída",
  };

  const SHORT_BREAK_MINUTES = 5;
  const COMMENT_DEBOUNCE_MS = 700;
  const TEXTAREA_MAX_HEIGHT_PX = 220;
  const RING_CIRCUMFERENCE = 2 * Math.PI * 68;
  const CLUSTER_WINDOW_SIZE = 5;
  const PREFS_STORAGE_KEY = "study-tracker-ui-prefs-v2";
  const TUTORIAL_DISMISSED_KEY = "folio-tutorial-dismissed-v1";
  const EXTERNAL_POLL_MS = 4000;
  const UNDO_MAX_HISTORY = 50;

  const PAPER_STATUS_CYCLE = {
    not_started: "reading",
    reading: "read",
    read: "not_started",
  };

  const PAPER_STATUS_LABELS = {
    not_started: "Não iniciado",
    reading: "Lendo",
    read: "Lido",
  };

  // Application state mirrored with data/plans/<plan_id>/ and data/plans.json
  let studyData = null;
  let referencesData = null;
  let plansIndex = null;
  let loadedPlanId = "";
  let activeTab = "schedule"; // "schedule" | "references"
  let showArchived = false;
  let draggedTask = null;
  let saveQueue = Promise.resolve();
  let clusterWindowStart = 0;
  let clusterInitialized = false;
  let cachedGuideText = "";
  let lastKnownDataVersion = "";
  let workspacePath = "";
  let activeSaveOps = 0;
  let tutorialAutoOpened = false;
  const commentDebounceTimers = new Map();
  let refsNoteDebounceTimer = null;
  let undoStack = [];
  let redoStack = [];
  const activeCommentUndoKeys = new Set();
  let activeRefsNoteUndo = false;

  // Persisted UI appearance preferences (synced to both localStorage and data/ui_prefs.json)
  const prefs = {
    palette: "terracota",
    mode: "light",
    glass: "liquid",
    motion: true,
    tutorialDismissed: false,
    preferredAgent: "antigravity",
  };

  // Pomodoro state tracked via real wall-clock timestamps to prevent background tab drift
  const pomodoro = {
    mode: "focus", // "focus" | "break"
    selectedTaskId: "", // Empty string = free study mode
    isRunning: false,
    overtimeNotified: false,
    durationSeconds: 25 * 60,
    elapsedBeforeRunMs: 0,
    runStartedAtMs: null,
    intervalId: null,
  };

  // Cached DOM references
  const els = {
    root: document.documentElement,
    body: document.body,
    sweepTitle: document.getElementById("sweep-title"),
    projectNameInput: document.getElementById("project-name-input"),
    heroSubtitle: document.getElementById("hero-subtitle"),
    saveStatus: document.getElementById("save-status"),
    headerDateLabel: document.getElementById("header-date-label"),

    planSelect: document.getElementById("plan-select"),
    btnNewPlan: document.getElementById("btn-new-plan"),
    btnManagePlan: document.getElementById("btn-manage-plan"),

    planModal: document.getElementById("plan-modal"),
    planModalTitle: document.getElementById("plan-modal-title"),
    planForm: document.getElementById("plan-form"),
    planEditId: document.getElementById("plan-edit-id"),
    planNameInput: document.getElementById("plan-name-input"),
    planSubtitleInput: document.getElementById("plan-subtitle-input"),
    planStarterWrap: document.getElementById("plan-starter-wrap"),
    planStarterCheckbox: document.getElementById("plan-starter-checkbox"),
    btnDeletePlan: document.getElementById("btn-delete-plan"),
    btnClosePlanModal: document.getElementById("btn-close-plan-modal"),
    btnCancelPlan: document.getElementById("btn-cancel-plan"),

    apiKeyStatusBadge: document.getElementById("api-key-status-badge"),
    apiProviderLink: document.getElementById("api-provider-link"),
    settingsApiProviderSelect: document.getElementById("settings-api-provider-select"),
    settingsApiKeyInput: document.getElementById("settings-api-key-input"),
    settingsApiModelSelect: document.getElementById("settings-api-model-select"),
    btnSaveApiKey: document.getElementById("btn-save-api-key"),
    btnClearApiKey: document.getElementById("btn-clear-api-key"),

    btnCopyContext: document.getElementById("btn-copy-context"),
    btnCopyAntigravity: document.getElementById("btn-copy-antigravity"),
    btnGenerateMd: document.getElementById("btn-generate-md"),
    btnOpenTutorial: document.getElementById("btn-open-tutorial"),
    btnOpenSettings: document.getElementById("btn-open-settings"),

    tutorialModal: document.getElementById("tutorial-modal"),
    btnCloseTutorial: document.getElementById("btn-close-tutorial"),
    btnDoneTutorial: document.getElementById("btn-done-tutorial"),
    btnTutorialOpenGuide: document.getElementById("btn-tutorial-open-guide"),
    btnTutorialOpenAgent: document.getElementById("btn-tutorial-open-agent"),
    tutorialAgentCallout: document.getElementById("tutorial-agent-callout"),
    tutorialAgentCalloutTitle: document.getElementById("tutorial-agent-callout-title"),
    tutorialAgentCalloutBody: document.getElementById("tutorial-agent-callout-body"),
    tutorialAgentInstallLink: document.getElementById("tutorial-agent-install-link"),
    btnTutorialCalloutSettings: document.getElementById("btn-tutorial-callout-settings"),
    btnCopyFirstPrompt: document.getElementById("btn-copy-first-prompt"),
    tutorialDontShowCheckbox: document.getElementById("tutorial-dont-show-checkbox"),

    externalUpdateBanner: document.getElementById("external-update-banner"),
    btnReloadExternal: document.getElementById("btn-reload-external"),
    btnDismissExternal: document.getElementById("btn-dismiss-external"),

    pomoActiveTitle: document.getElementById("pomo-active-title"),
    btnClearFocus: document.getElementById("btn-clear-focus"),
    pomodoroTaskSelect: document.getElementById("pomodoro-task-select"),
    btnModeFocus: document.getElementById("btn-mode-focus"),
    btnModeBreak: document.getElementById("btn-mode-break"),
    pomodoroRingWrap: document.getElementById("pomodoro-ring-wrap"),
    pomodoroRingFill: document.getElementById("pomodoro-ring-fill"),
    pomodoroDisplay: document.getElementById("pomodoro-display"),
    pomodoroStateCaption: document.getElementById("pomodoro-state-caption"),
    pomodoroMinutesInput: document.getElementById("pomodoro-minutes-input"),
    btnPomoStartPause: document.getElementById("btn-pomo-start-pause"),
    btnPomoFinish: document.getElementById("btn-pomo-finish"),
    btnPomoReset: document.getElementById("btn-pomo-reset"),

    metricCompleted: document.getElementById("metric-completed"),
    metricTime: document.getElementById("metric-time"),
    metricDays: document.getElementById("metric-days"),

    clusterPager: document.getElementById("cluster-pager"),
    btnClusterPrev: document.getElementById("btn-cluster-prev"),
    btnClusterNext: document.getElementById("btn-cluster-next"),
    clusterPageLabel: document.getElementById("cluster-page-label"),
    clusterSvg: document.getElementById("cluster-svg"),
    nodeInspector: document.getElementById("node-inspector"),

    tabBtnSchedule: document.getElementById("tab-btn-schedule"),
    tabBtnReferences: document.getElementById("tab-btn-references"),
    refsTabBadge: document.getElementById("refs-tab-badge"),
    btnUndo: document.getElementById("btn-undo"),
    btnRedo: document.getElementById("btn-redo"),
    scheduleToolbarActions: document.getElementById("schedule-toolbar-actions"),
    scheduleView: document.getElementById("schedule-view"),
    referencesView: document.getElementById("references-view"),

    refsKpiPapers: document.getElementById("refs-kpi-papers"),
    refsKpiReading: document.getElementById("refs-kpi-reading"),
    refsKpiCriteria: document.getElementById("refs-kpi-criteria"),
    refsKpiBook: document.getElementById("refs-kpi-book"),
    refsPapersList: document.getElementById("refs-papers-list"),
    refsCriteriaList: document.getElementById("refs-criteria-list"),
    refsCriteriaPct: document.getElementById("refs-criteria-pct"),
    refsCriteriaBar: document.getElementById("refs-criteria-bar"),
    refsBookHeading: document.getElementById("refs-book-heading"),
    refsBookList: document.getElementById("refs-book-list"),
    refsBookPct: document.getElementById("refs-book-pct"),
    refsBookBar: document.getElementById("refs-book-bar"),
    refsDoubtsInput: document.getElementById("refs-doubts-input"),
    refsQuestionInput: document.getElementById("refs-question-input"),
    refsFamiliesInput: document.getElementById("refs-families-input"),
    formAddPaper: document.getElementById("form-add-paper"),
    inputAddPaper: document.getElementById("input-add-paper"),
    formAddCriteria: document.getElementById("form-add-criteria"),
    inputAddCriteria: document.getElementById("input-add-criteria"),
    formAddChapter: document.getElementById("form-add-chapter"),
    inputAddChapter: document.getElementById("input-add-chapter"),

    btnRollover: document.getElementById("btn-rollover"),
    btnToggleArchived: document.getElementById("btn-toggle-archived"),
    archivedCount: document.getElementById("archived-count"),
    btnAddDay: document.getElementById("btn-add-day"),
    daysContainer: document.getElementById("days-container"),

    settingsModal: document.getElementById("settings-modal"),
    btnCloseSettings: document.getElementById("btn-close-settings"),
    btnSaveSettings: document.getElementById("btn-save-settings"),
    btnSettingsOpenGuide: document.getElementById("btn-settings-open-guide"),
    btnSettingsOpenAgent: document.getElementById("btn-settings-open-agent"),
    settingsAgentCallout: document.getElementById("settings-agent-callout"),
    settingsAgentCalloutTitle: document.getElementById("settings-agent-callout-title"),
    settingsAgentCalloutBody: document.getElementById("settings-agent-callout-body"),
    settingsAgentInstallLink: document.getElementById("settings-agent-install-link"),
    btnSettingsCalloutFolder: document.getElementById("btn-settings-callout-folder"),
    btnOpenProjectFolder: document.getElementById("btn-open-project-folder"),
    btnTutorialOpenFolder: document.getElementById("btn-tutorial-open-folder"),

    taskModal: document.getElementById("task-modal"),
    taskModalTitle: document.getElementById("task-modal-title"),
    taskForm: document.getElementById("task-form"),
    taskEditId: document.getElementById("task-edit-id"),
    taskOriginDate: document.getElementById("task-origin-date"),
    taskTitleInput: document.getElementById("task-title-input"),
    taskDescInput: document.getElementById("task-desc-input"),
    taskCommentsInput: document.getElementById("task-comments-input"),
    taskDateSelect: document.getElementById("task-date-select"),
    taskStatusSelect: document.getElementById("task-status-select"),
    taskMinutesInput: document.getElementById("task-minutes-input"),
    btnDeleteTask: document.getElementById("btn-delete-task"),
    btnCloseTaskModal: document.getElementById("btn-close-task-modal"),
    btnCancelTask: document.getElementById("btn-cancel-task"),

    dayModal: document.getElementById("day-modal"),
    dayForm: document.getElementById("day-form"),
    newDayDateInput: document.getElementById("new-day-date-input"),
    btnCloseDayModal: document.getElementById("btn-close-day-modal"),
    btnCancelDay: document.getElementById("btn-cancel-day"),

    guideModal: document.getElementById("guide-modal"),
    guideContent: document.getElementById("guide-content"),
    btnCloseGuide: document.getElementById("btn-close-guide"),
    btnCopyGuide: document.getElementById("btn-copy-guide"),
    btnDoneGuide: document.getElementById("btn-done-guide"),

    toastContainer: document.getElementById("toast-container"),
  };

  /* -------------------------------------------------------------------------- */
  /* Date, formatting, and escaping utilities                                   */
  /* -------------------------------------------------------------------------- */

  function formatLocalIsoDate(dateObj) {
    const year = dateObj.getFullYear();
    const month = String(dateObj.getMonth() + 1).padStart(2, "0");
    const day = String(dateObj.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
  }

  function getOffsetIsoDate(offsetDays) {
    const now = new Date();
    const target = new Date(now.getFullYear(), now.getMonth(), now.getDate() + offsetDays);
    return formatLocalIsoDate(target);
  }

  function formatDisplayDate(isoDate) {
    const [year, month, day] = isoDate.split("-").map(Number);
    const dateObj = new Date(year, month - 1, day);
    return new Intl.DateTimeFormat("pt-BR", {
      weekday: "long",
      day: "2-digit",
      month: "short",
    }).format(dateObj);
  }

  function formatShortDate(isoDate) {
    const [, month, day] = isoDate.split("-");
    return `${day}/${month}`;
  }

  function formatDuration(totalMinutes) {
    const hours = Math.floor(totalMinutes / 60);
    const minutes = totalMinutes % 60;
    return `${hours}h ${minutes}m`;
  }

  function formatClock(signedSeconds) {
    if (!Number.isFinite(signedSeconds)) return "00:00";
    if (signedSeconds < 0) {
      const extraSeconds = Math.floor(Math.abs(signedSeconds));
      const mins = Math.floor(extraSeconds / 60);
      const secs = extraSeconds % 60;
      return `+${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
    }
    const safeSeconds = Math.max(0, Math.ceil(signedSeconds));
    const mins = Math.floor(safeSeconds / 60);
    const secs = safeSeconds % 60;
    return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  }

  function getRelativeDayLabel(isoDate) {
    const today = getOffsetIsoDate(0);
    const yesterday = getOffsetIsoDate(-1);
    const tomorrow = getOffsetIsoDate(1);
    if (isoDate === today) return "Hoje";
    if (isoDate === yesterday) return "Ontem";
    if (isoDate === tomorrow) return "Amanhã";
    return null;
  }

  function escapeHtml(text) {
    return String(text || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /* -------------------------------------------------------------------------- */
  /* Appearance preferences (palettes, light/dark, glass, pointer motion)       */
  /* -------------------------------------------------------------------------- */

  function getActiveAgentProfile() {
    return AGENT_PROFILES[prefs.preferredAgent] || AGENT_PROFILES.antigravity;
  }

  function applyAgentLabels() {
    const profile = getActiveAgentProfile();
    if (els.btnCopyAntigravity) {
      els.btnCopyAntigravity.textContent = profile.cmdLabel;
      els.btnCopyAntigravity.title = `Copia o comando padrão para o ${profile.name} atualizar seus relatórios no Folio`;
    }
    if (els.btnTutorialOpenAgent) {
      els.btnTutorialOpenAgent.textContent = profile.openLabel;
    }
    if (els.btnSettingsOpenAgent) {
      els.btnSettingsOpenAgent.textContent = profile.openLabel;
    }
    document.querySelectorAll("[data-set-agent]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.setAgent === prefs.preferredAgent);
    });
  }

  function persistUiPreferencesToServer() {
    fetch("/api/settings/ui", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        palette: prefs.palette,
        mode: prefs.mode,
        glass: prefs.glass,
        motion: prefs.motion,
        tutorial_dismissed: Boolean(prefs.tutorialDismissed),
        preferred_agent: prefs.preferredAgent,
      }),
    }).catch(() => {});
  }

  function applyPreferences(syncToServer = false) {
    els.root.setAttribute("data-palette", prefs.palette);
    els.root.setAttribute("data-mode", prefs.mode);
    els.root.setAttribute("data-glass", prefs.glass);
    els.body.classList.toggle("motion-enabled", prefs.motion);

    document.querySelectorAll("[data-set-palette]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.setPalette === prefs.palette);
    });
    document.querySelectorAll("[data-set-mode]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.setMode === prefs.mode);
    });
    document.querySelectorAll("[data-set-glass]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.setGlass === prefs.glass);
    });
    document.querySelectorAll("[data-set-motion]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.setMotion === (prefs.motion ? "on" : "off"));
    });
    applyAgentLabels();

    try {
      localStorage.setItem(PREFS_STORAGE_KEY, JSON.stringify(prefs));
      if (prefs.tutorialDismissed) {
        localStorage.setItem(TUTORIAL_DISMISSED_KEY, "1");
      } else {
        localStorage.removeItem(TUTORIAL_DISMISSED_KEY);
      }
    } catch (_) {
      // Ignore storage quota errors
    }

    if (syncToServer) {
      persistUiPreferencesToServer();
    }

    // Sync the native Windows 11 title bar colors with the active palette & light/dark mode
    window.requestAnimationFrame(() => {
      const styles = window.getComputedStyle(els.root);
      const bg = styles.getPropertyValue("--bg").trim();
      const text = styles.getPropertyValue("--text").trim();
      if (!bg || !text) return;
      fetch("/api/desktop/window-theme", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ bg, text, dark: prefs.mode === "dark" }),
      }).catch(() => {});
    });
  }

  function loadPreferences() {
    const prefersDark =
      window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    prefs.mode = prefersDark ? "dark" : "light";

    try {
      const saved = JSON.parse(localStorage.getItem(PREFS_STORAGE_KEY) || "null");
      if (saved && typeof saved === "object") {
        if (["terracota", "carmin", "botanico", "citrico"].includes(saved.palette)) {
          prefs.palette = saved.palette;
        }
        if (saved.mode === "light" || saved.mode === "dark") {
          prefs.mode = saved.mode;
        }
        if (saved.glass === "liquid" || saved.glass === "subtle") {
          prefs.glass = saved.glass;
        }
        if (typeof saved.motion === "boolean") {
          prefs.motion = saved.motion;
        }
        if (typeof saved.tutorialDismissed === "boolean") {
          prefs.tutorialDismissed = saved.tutorialDismissed;
        }
        if (saved.preferredAgent && AGENT_PROFILES[saved.preferredAgent]) {
          prefs.preferredAgent = saved.preferredAgent;
        }
      }
      if (localStorage.getItem(TUTORIAL_DISMISSED_KEY) === "1") {
        prefs.tutorialDismissed = true;
      }
    } catch (_) {
      // Keep defaults
    }

    applyPreferences(false);
  }

  /* -------------------------------------------------------------------------- */
  /* Pointer-anchored micro-interactions (title sweep + liquid glass spotlight) */
  /* -------------------------------------------------------------------------- */

  function renderSweepTitle(text) {
    els.sweepTitle.innerHTML = "";
    els.sweepTitle.setAttribute("aria-label", text);

    const spans = [...text].map((ch) => {
      const span = document.createElement("span");
      span.className = ch === " " ? "sweep-char is-space" : "sweep-char";
      span.textContent = ch === " " ? "\u00A0" : ch;
      els.sweepTitle.appendChild(span);
      return span;
    });

    els.sweepTitle.onmousemove = (event) => {
      if (!prefs.motion) return;
      const rect = els.sweepTitle.getBoundingClientRect();
      if (rect.width <= 0) return;
      const ratio = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
      const focusIdx = Math.round(ratio * (spans.length - 1));
      spans.forEach((span, idx) => {
        span.classList.toggle("is-lit", Math.abs(idx - focusIdx) <= 1);
      });
    };

    els.sweepTitle.onmouseleave = () => {
      spans.forEach((span) => span.classList.remove("is-lit"));
    };
  }

  function bindGlassSpotlights() {
    document.querySelectorAll(".reactive-surface").forEach((el) => {
      if (el.dataset.spotlightBound === "1") return;
      el.dataset.spotlightBound = "1";
      el.addEventListener("mousemove", (event) => {
        if (!prefs.motion) return;
        const rect = el.getBoundingClientRect();
        el.style.setProperty("--mx", `${event.clientX - rect.left}px`);
        el.style.setProperty("--my", `${event.clientY - rect.top}px`);
      });
    });
  }

  /* -------------------------------------------------------------------------- */
  /* Toasts, save badge, and clipboard                                          */
  /* -------------------------------------------------------------------------- */

  function showToast(message, variant = "info", durationMs = 3600, action = null) {
    const toast = document.createElement("div");
    toast.className = `toast toast--${variant}`;

    const textSpan = document.createElement("span");
    textSpan.className = "toast__text";
    textSpan.textContent = message;
    toast.appendChild(textSpan);

    if (action && typeof action.onClick === "function") {
      const actionBtn = document.createElement("button");
      actionBtn.type = "button";
      actionBtn.className = "toast-action-btn";
      actionBtn.textContent = action.label || "Desfazer";
      actionBtn.addEventListener("click", () => {
        toast.remove();
        action.onClick();
      });
      toast.appendChild(actionBtn);
    }

    els.toastContainer.appendChild(toast);
    window.setTimeout(() => toast.remove(), durationMs);
  }

  /* -------------------------------------------------------------------------- */
  /* Unified per-plan Undo / Redo history (up to 50 immutable snapshots)        */
  /* -------------------------------------------------------------------------- */

  function updateUndoButtonsUI() {
    if (els.btnUndo) {
      const topUndo = undoStack[undoStack.length - 1];
      els.btnUndo.disabled = !topUndo;
      els.btnUndo.title = topUndo
        ? `Desfazer: ${topUndo.label} (Ctrl+Z)`
        : "Nada para desfazer (Ctrl+Z)";
    }
    if (els.btnRedo) {
      const topRedo = redoStack[redoStack.length - 1];
      els.btnRedo.disabled = !topRedo;
      els.btnRedo.title = topRedo
        ? `Refazer: ${topRedo.label} (Ctrl+Y)`
        : "Nada para refazer (Ctrl+Y)";
    }
  }

  function clearUndoHistory() {
    undoStack = [];
    redoStack = [];
    activeCommentUndoKeys.clear();
    activeRefsNoteUndo = false;
    updateUndoButtonsUI();
  }

  function captureCurrentSnapshot(label) {
    return {
      label,
      planId: loadedPlanId || plansIndex?.active_plan_id || "",
      studyJson: JSON.stringify(studyData),
      refsJson: JSON.stringify(referencesData),
    };
  }

  function pushUndoSnapshot(label) {
    if (!studyData) return;
    const entry = captureCurrentSnapshot(label);
    const prev = undoStack[undoStack.length - 1];
    if (
      prev &&
      prev.planId === entry.planId &&
      prev.studyJson === entry.studyJson &&
      prev.refsJson === entry.refsJson
    ) {
      return;
    }
    undoStack.push(entry);
    if (undoStack.length > UNDO_MAX_HISTORY) {
      undoStack.shift();
    }
    redoStack = [];
    updateUndoButtonsUI();
  }

  function applyHistoryEntry(direction) {
    const sourceStack = direction === "undo" ? undoStack : redoStack;
    const targetStack = direction === "undo" ? redoStack : undoStack;
    if (!studyData || sourceStack.length === 0) return;

    const currentPlanId = loadedPlanId || plansIndex?.active_plan_id || "";
    const entry = sourceStack.pop();
    if (!entry || entry.planId !== currentPlanId) {
      clearUndoHistory();
      return;
    }

    const nextStudy = normalizeStudyData(JSON.parse(entry.studyJson));
    const nextRefs = entry.refsJson ? JSON.parse(entry.refsJson) : referencesData;

    // Guard active Pomodoro session if restoring would remove the currently running task
    if (pomodoro.selectedTaskId) {
      const taskStillExists = (nextStudy.days || []).some((d) =>
        (d.tasks || []).some((t) => t.id === pomodoro.selectedTaskId)
      );
      if (!taskStillExists) {
        if (pomodoro.isRunning) {
          sourceStack.push(entry);
          updateUndoButtonsUI();
          showToast(
            "Pause o Pomodoro atual antes de desfazer a tarefa em foco.",
            "warning",
            4200
          );
          return;
        }
        pomodoro.selectedTaskId = "";
      }
    }

    cancelPendingDebounceTimers();
    activeCommentUndoKeys.clear();
    activeRefsNoteUndo = false;

    const currentSnapshot = captureCurrentSnapshot(entry.label);
    const studyChanged = currentSnapshot.studyJson !== entry.studyJson;
    const refsChanged = currentSnapshot.refsJson !== entry.refsJson;

    targetStack.push(currentSnapshot);
    if (targetStack.length > UNDO_MAX_HISTORY) {
      targetStack.shift();
    }

    studyData = nextStudy;
    if (nextRefs) {
      referencesData = nextRefs;
    }

    // Keep header title, plan switcher, and Pomodoro duration aligned with restored state
    els.projectNameInput.value = studyData.meta.project_name;
    els.pomodoroMinutesInput.value = studyData.meta.pomodoro_minutes;
    if (pomodoro.mode === "focus" && !pomodoro.isRunning && pomodoro.elapsedBeforeRunMs === 0) {
      pomodoro.durationSeconds = studyData.meta.pomodoro_minutes * 60;
    }
    if (plansIndex) {
      const activePlan = plansIndex.plans.find((p) => p.id === currentPlanId);
      if (activePlan && activePlan.name !== studyData.meta.project_name) {
        activePlan.name = studyData.meta.project_name;
        renderPlansSwitcher();
      }
    }
    renderSweepTitle(studyData.meta.project_name);

    if (studyChanged) persistStudyData();
    if (refsChanged) persistReferencesData();

    renderAll();
    renderReferences();
    updateUndoButtonsUI();

    const verb = direction === "undo" ? "Desfeito" : "Refeito";
    showToast(`${verb}: ${entry.label}`, "info", 2800);
  }

  function undoLastChange() {
    applyHistoryEntry("undo");
  }

  function redoLastChange() {
    applyHistoryEntry("redo");
  }

  function setSaveBadge(status, label) {
    els.saveStatus.className = `save-badge save-badge--${status}`;
    els.saveStatus.textContent = label;
  }

  async function copyTextToClipboard(text) {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const tempArea = document.createElement("textarea");
    tempArea.value = text;
    tempArea.style.position = "fixed";
    tempArea.style.opacity = "0";
    document.body.appendChild(tempArea);
    tempArea.select();
    document.execCommand("copy");
    tempArea.remove();
  }

  /* -------------------------------------------------------------------------- */
  /* Data helpers & backend persistence                                         */
  /* -------------------------------------------------------------------------- */

  function sortDaysInPlace() {
    studyData.days.sort((a, b) => a.date.localeCompare(b.date));
  }

  function findDayByDate(isoDate) {
    return studyData.days.find((day) => day.date === isoDate) || null;
  }

  function findTaskLocation(taskId) {
    if (!taskId) return null;
    for (const day of studyData.days) {
      const index = day.tasks.findIndex((task) => task.id === taskId);
      if (index !== -1) {
        return { day, task: day.tasks[index], index };
      }
    }
    return null;
  }

  function generateNextTaskId() {
    // Scan every day (including archived ones) so task IDs are never reused
    let maxNum = 0;
    for (const day of studyData.days) {
      for (const task of day.tasks) {
        const match = /^t-(\d+)$/.exec(task.id);
        if (match) {
          const parsed = Number.parseInt(match[1], 10);
          if (parsed > maxNum) maxNum = parsed;
        }
      }
    }
    return `t-${String(maxNum + 1).padStart(3, "0")}`;
  }

  function normalizeStudyData(raw) {
    // Ensure optional task.comments exists on every task in memory
    for (const day of raw.days || []) {
      for (const task of day.tasks || []) {
        if (typeof task.comments !== "string") {
          task.comments = "";
        }
      }
    }
    return raw;
  }

  async function fetchDataVersion() {
    try {
      const res = await fetch("/api/data-version", { cache: "no-store" });
      if (!res.ok) return "";
      const payload = await res.json();
      if (payload.workspace_path) {
        workspacePath = payload.workspace_path;
      }
      return payload.version || "";
    } catch (_) {
      return "";
    }
  }

  async function checkExternalDataChanges() {
    if (!studyData || !lastKnownDataVersion || activeSaveOps > 0) return;
    if (document.visibilityState === "hidden") return;

    const latest = await fetchDataVersion();
    if (latest && latest !== lastKnownDataVersion) {
      els.externalUpdateBanner.classList.remove("hidden");
    }
  }

  function cancelPendingDebounceTimers() {
    for (const timerId of commentDebounceTimers.values()) {
      window.clearTimeout(timerId);
    }
    commentDebounceTimers.clear();
    if (refsNoteDebounceTimer !== null) {
      window.clearTimeout(refsNoteDebounceTimer);
      refsNoteDebounceTimer = null;
    }
  }

  async function flushPendingSaves() {
    const hasPendingComments = commentDebounceTimers.size > 0;
    const hasPendingRefs = refsNoteDebounceTimer !== null;
    cancelPendingDebounceTimers();

    if (hasPendingComments && studyData) {
      persistStudyData();
    }
    if (hasPendingRefs && referencesData) {
      persistReferencesData();
    }

    await saveQueue;
  }

  function persistStudyData() {
    if (!studyData) return Promise.resolve();
    sortDaysInPlace();
    setSaveBadge("saving", "Salvando...");
    activeSaveOps += 1;

    const targetPlanId = loadedPlanId;
    const snapshot = JSON.stringify(studyData);
    const query = targetPlanId ? `?plan_id=${encodeURIComponent(targetPlanId)}` : "";

    saveQueue = saveQueue
      .then(async () => {
        const response = await fetch(`/api/data${query}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: snapshot,
        });

        if (!response.ok) {
          let detail = `HTTP ${response.status}`;
          try {
            const errJson = await response.json();
            if (errJson.detail) {
              detail =
                typeof errJson.detail === "string"
                  ? errJson.detail
                  : JSON.stringify(errJson.detail);
            }
          } catch (_) {
            // Keep HTTP status fallback
          }
          const err = new Error(detail);
          err.status = response.status;
          throw err;
        }

        const saved = await response.json();
        if (studyData && (!targetPlanId || targetPlanId === loadedPlanId)) {
          studyData.meta.last_updated = saved.meta.last_updated;
        }
        lastKnownDataVersion = (await fetchDataVersion()) || lastKnownDataVersion;
        setSaveBadge("saved", "Salvo");
      })
      .catch((error) => {
        console.error("Failed to save study data:", error);
        if (error.status === 404) {
          setSaveBadge("error", "Plano não encontrado");
          showToast(
            "O plano ativo não foi encontrado no disco (pode ter sido excluído externamente). Recarregando planos...",
            "warning",
            6000
          );
          if (!targetPlanId || targetPlanId === loadedPlanId) {
            cancelPendingDebounceTimers();
            window.setTimeout(() => {
              loadInitialData();
            }, 0);
          }
          return;
        }
        setSaveBadge("error", "Erro ao salvar");
        showToast(`Erro ao salvar alterações: ${error.message}`, "error", 5000);
      })
      .finally(() => {
        activeSaveOps = Math.max(0, activeSaveOps - 1);
      });

    return saveQueue;
  }

  function persistReferencesData() {
    if (!referencesData) return Promise.resolve();
    setSaveBadge("saving", "Salvando...");
    activeSaveOps += 1;

    const targetPlanId = loadedPlanId;
    const snapshot = JSON.stringify(referencesData);
    const query = targetPlanId ? `?plan_id=${encodeURIComponent(targetPlanId)}` : "";

    saveQueue = saveQueue
      .then(async () => {
        const response = await fetch(`/api/references${query}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: snapshot,
        });
        if (!response.ok) {
          let detail = `HTTP ${response.status}`;
          try {
            const errJson = await response.json();
            if (errJson.detail) {
              detail =
                typeof errJson.detail === "string"
                  ? errJson.detail
                  : JSON.stringify(errJson.detail);
            }
          } catch (_) {
            // Keep HTTP status fallback
          }
          const err = new Error(detail);
          err.status = response.status;
          throw err;
        }
        lastKnownDataVersion = (await fetchDataVersion()) || lastKnownDataVersion;
        setSaveBadge("saved", "Salvo");
      })
      .catch((error) => {
        console.error("Failed to save references data:", error);
        if (error.status === 404) {
          setSaveBadge("error", "Plano não encontrado");
          showToast(
            "O plano ativo não foi encontrado no disco (pode ter sido excluído externamente). Recarregando planos...",
            "warning",
            6000
          );
          if (!targetPlanId || targetPlanId === loadedPlanId) {
            cancelPendingDebounceTimers();
            window.setTimeout(() => {
              loadInitialData();
            }, 0);
          }
          return;
        }
        setSaveBadge("error", "Erro ao salvar");
        showToast(`Erro ao salvar referências: ${error.message}`, "error", 5000);
      })
      .finally(() => {
        activeSaveOps = Math.max(0, activeSaveOps - 1);
      });

    return saveQueue;
  }

  function autoResizeTextarea(textarea, maxHeight = TEXTAREA_MAX_HEIGHT_PX) {
    if (!textarea) return;
    textarea.style.height = "auto";
    const needed = textarea.scrollHeight;
    const clamped = Math.min(Math.max(54, needed), maxHeight);
    textarea.style.height = `${clamped}px`;
    textarea.style.overflowY = needed > maxHeight ? "auto" : "hidden";
  }

  function resizeAllVisibleTextareas() {
    document.querySelectorAll(".day-comments-textarea, .autogrow-textarea").forEach((ta) => {
      autoResizeTextarea(ta);
    });
  }

  function renderPlansSwitcher() {
    if (!plansIndex || !els.planSelect) return;
    const currentPlanId = loadedPlanId || plansIndex.active_plan_id;
    els.planSelect.innerHTML = "";
    for (const plan of plansIndex.plans) {
      const opt = document.createElement("option");
      opt.value = plan.id;
      opt.textContent = plan.name;
      if (plan.id === currentPlanId) opt.selected = true;
      els.planSelect.appendChild(opt);
    }

    const activePlan = plansIndex.plans.find((p) => p.id === currentPlanId);
    if (activePlan && els.heroSubtitle) {
      els.heroSubtitle.textContent =
        activePlan.subtitle || "Plano de Estudos integrado ao NotebookLM";
    }
  }

  function populateApiProviderFields(provider, selectedModel, configuredMap = {}) {
    const key = API_PROVIDER_META[provider] ? provider : "gemini";
    const meta = API_PROVIDER_META[key];

    if (els.settingsApiProviderSelect) {
      for (const opt of els.settingsApiProviderSelect.options) {
        const baseMeta = API_PROVIDER_META[opt.value];
        if (!baseMeta) continue;
        opt.textContent = configuredMap[opt.value] ? `${baseMeta.label} ✓` : baseMeta.label;
      }
      els.settingsApiProviderSelect.value = key;
    }

    if (els.apiProviderLink) {
      els.apiProviderLink.href = meta.linkUrl;
      els.apiProviderLink.textContent = meta.linkText;
    }
    if (els.settingsApiKeyInput) {
      els.settingsApiKeyInput.placeholder = meta.keyPlaceholder;
    }

    if (els.settingsApiModelSelect) {
      els.settingsApiModelSelect.innerHTML = "";
      for (const modelItem of meta.models) {
        const opt = document.createElement("option");
        opt.value = modelItem.value;
        opt.textContent = modelItem.label;
        els.settingsApiModelSelect.appendChild(opt);
      }
      if (selectedModel) {
        const hasOption = [...els.settingsApiModelSelect.options].some(
          (o) => o.value === selectedModel
        );
        if (!hasOption) {
          const customOpt = document.createElement("option");
          customOpt.value = selectedModel;
          customOpt.textContent = selectedModel;
          els.settingsApiModelSelect.appendChild(customOpt);
        }
        els.settingsApiModelSelect.value = selectedModel;
      }
    }
  }

  async function refreshApiKeyStatus(providerOverride = null) {
    try {
      const query = providerOverride ? `?provider=${encodeURIComponent(providerOverride)}` : "";
      const res = await fetch(`/api/settings/api-key${query}`, { cache: "no-store" });
      if (!res.ok) return;
      const status = await res.json();
      const provider = status.provider || "gemini";

      populateApiProviderFields(provider, status.model, status.providers_configured || {});

      if (status.configured) {
        els.apiKeyStatusBadge.className = "save-badge save-badge--saved";
        els.apiKeyStatusBadge.textContent = `Configurada (${status.masked})`;
        els.btnClearApiKey.classList.remove("hidden");
      } else {
        els.apiKeyStatusBadge.className = "save-badge save-badge--saving";
        els.apiKeyStatusBadge.textContent = "Não configurada";
        els.btnClearApiKey.classList.add("hidden");
      }

      // Only show the header shortcut button when the active summary provider has a saved key
      if (!providerOverride && els.btnGenerateMd) {
        els.btnGenerateMd.classList.toggle("hidden", !status.configured);
      }
    } catch (_) {
      // Ignore transient status fetch errors
    }
  }

  async function saveApiKeyFromSettings(clearKey = false) {
    const provider = els.settingsApiProviderSelect ? els.settingsApiProviderSelect.value : "gemini";
    const rawKey = els.settingsApiKeyInput.value.trim();
    const model = els.settingsApiModelSelect.value;

    const payload = clearKey
      ? { provider, clear_key: true, model }
      : rawKey
        ? { provider, api_key: rawKey, model, clear_key: false }
        : { provider, model };

    const res = await fetch("/api/settings/api-key", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      showToast("Erro ao atualizar configuração da API de resumo.", "error");
      return;
    }

    els.settingsApiKeyInput.value = "";
    await refreshApiKeyStatus();
    if (clearKey) {
      showToast("Chave removida com segurança.", "info");
    } else if (rawKey) {
      showToast("API de resumo configurada! Botão ativado no cabeçalho.", "success");
    } else {
      showToast(`Provedor/modelo atualizado (${model}).`, "success");
    }
  }

  async function switchActivePlan(planId) {
    if (!plansIndex || planId === (loadedPlanId || plansIndex.active_plan_id)) return;
    if (pomodoro.isRunning) {
      showToast("Pause ou finalize o Pomodoro antes de trocar de plano.", "warning");
      els.planSelect.value = loadedPlanId || plansIndex.active_plan_id;
      return;
    }

    els.planSelect.disabled = true;
    setSaveBadge("saving", "Trocando plano...");
    try {
      await flushPendingSaves();
      const res = await fetch("/api/plans/activate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ plan_id: planId }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      await res.json();
      await loadInitialData({ throwOnError: true });
      const currentPlanId = loadedPlanId || plansIndex.active_plan_id;
      const activePlan = plansIndex.plans.find((p) => p.id === currentPlanId);
      showToast(`Plano ativo: ${activePlan?.name || planId}`, "success");
    } catch (error) {
      showToast(`Erro ao trocar de plano: ${error.message}`, "error");
      renderPlansSwitcher();
      if (els.planSelect && (loadedPlanId || plansIndex?.active_plan_id)) {
        els.planSelect.value = loadedPlanId || plansIndex.active_plan_id;
      }
      setSaveBadge("error", "Erro");
    } finally {
      els.planSelect.disabled = false;
    }
  }

  function openPlanModal(mode) {
    if (mode !== "edit" && pomodoro.isRunning) {
      showToast("Pause ou finalize o Pomodoro antes de criar um novo plano.", "warning");
      return;
    }
    if (mode === "edit" && plansIndex) {
      const targetPlanId = loadedPlanId || plansIndex.active_plan_id;
      const activePlan = plansIndex.plans.find((p) => p.id === targetPlanId);
      if (!activePlan) return;
      els.planModalTitle.textContent = "Gerenciar Plano Atual";
      els.planEditId.value = activePlan.id;
      els.planNameInput.value = activePlan.name;
      els.planSubtitleInput.value = activePlan.subtitle || "";
      els.planStarterWrap.classList.add("hidden");
      els.btnDeletePlan.classList.toggle("hidden", plansIndex.plans.length <= 1);
    } else {
      els.planModalTitle.textContent = "Novo Plano de Estudos";
      els.planEditId.value = "";
      els.planNameInput.value = "";
      els.planSubtitleInput.value = "Plano de Estudos integrado ao NotebookLM";
      els.planStarterCheckbox.checked = false;
      els.planStarterWrap.classList.remove("hidden");
      els.btnDeletePlan.classList.add("hidden");
    }
    els.planModal.showModal();
    els.planNameInput.focus();
  }

  async function handlePlanFormSubmit(event) {
    event.preventDefault();
    const name = els.planNameInput.value.trim();
    if (!name) return;
    const subtitle = els.planSubtitleInput.value.trim() || "Plano de Estudos integrado ao NotebookLM";
    const editId = els.planEditId.value;

    if (!editId && pomodoro.isRunning) {
      showToast("Pause ou finalize o Pomodoro antes de criar um novo plano.", "warning");
      return;
    }

    const submitBtn = els.planForm?.querySelector('button[type="submit"]');
    if (submitBtn) submitBtn.disabled = true;

    try {
      await flushPendingSaves();
      if (editId) {
        const res = await fetch(`/api/plans/${encodeURIComponent(editId)}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name, subtitle }),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        plansIndex = await res.json();
        renderPlansSwitcher();
        if (studyData && (loadedPlanId || plansIndex.active_plan_id) === editId) {
          studyData.meta.project_name = name;
          els.projectNameInput.value = name;
          renderSweepTitle(name);
          updatePomodoroUI();
        }
        lastKnownDataVersion = (await fetchDataVersion()) || lastKnownDataVersion;
        els.planModal.close();
        showToast("Plano atualizado.", "success");
      } else {
        const res = await fetch("/api/plans", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name,
            subtitle,
            starter_template: els.planStarterCheckbox.checked,
          }),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        await res.json();
        els.planModal.close();
        await loadInitialData({ throwOnError: true });
        showToast(`Novo plano "${name}" criado e ativado!`, "success");
      }
    } catch (error) {
      showToast(`Erro ao salvar plano: ${error.message}`, "error");
    } finally {
      if (submitBtn) submitBtn.disabled = false;
    }
  }

  async function handleDeleteCurrentPlan() {
    if (pomodoro.isRunning) {
      showToast("Pause ou finalize o Pomodoro antes de excluir o plano atual.", "warning");
      return;
    }
    const editId = els.planEditId.value;
    if (!editId || !plansIndex || plansIndex.plans.length <= 1) return;
    const target = plansIndex.plans.find((p) => p.id === editId);
    const confirmed = window.confirm(
      `Excluir permanentemente o plano "${target?.name || editId}" e suas tarefas/papers?`
    );
    if (!confirmed) return;

    els.btnDeletePlan.disabled = true;
    try {
      await flushPendingSaves();
      const res = await fetch(`/api/plans/${encodeURIComponent(editId)}`, {
        method: "DELETE",
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      await res.json();
      els.planModal.close();
      await loadInitialData({ throwOnError: true });
      showToast("Plano excluído.", "info");
    } catch (error) {
      showToast(`Erro ao excluir plano: ${error.message}`, "error");
    } finally {
      els.btnDeletePlan.disabled = false;
    }
  }

  async function loadInitialData({ throwOnError = false } = {}) {
    setSaveBadge("saving", "Carregando...");
    els.headerDateLabel.textContent = `${getOffsetIsoDate(0)} · SESSÃO DE ESTUDOS`;

    try {
      const prevLoadedPlanId = loadedPlanId;
      const [plansRes, uiPrefsRes] = await Promise.all([
        fetch("/api/plans", { cache: "no-store" }),
        fetch("/api/settings/ui", { cache: "no-store" }),
      ]);
      if (uiPrefsRes.ok) {
        const serverPrefs = await uiPrefsRes.json();
        if (["terracota", "carmin", "botanico", "citrico"].includes(serverPrefs.palette)) {
          prefs.palette = serverPrefs.palette;
        }
        if (serverPrefs.mode === "light" || serverPrefs.mode === "dark") {
          prefs.mode = serverPrefs.mode;
        }
        if (serverPrefs.glass === "liquid" || serverPrefs.glass === "subtle") {
          prefs.glass = serverPrefs.glass;
        }
        if (typeof serverPrefs.motion === "boolean") {
          prefs.motion = serverPrefs.motion;
        }
        if (typeof serverPrefs.tutorial_dismissed === "boolean") {
          prefs.tutorialDismissed = serverPrefs.tutorial_dismissed || prefs.tutorialDismissed;
        }
        if (serverPrefs.preferred_agent && AGENT_PROFILES[serverPrefs.preferred_agent]) {
          prefs.preferredAgent = serverPrefs.preferred_agent;
        }
        applyPreferences(false);
      }
      if (!plansRes.ok) {
        throw new Error(`HTTP ${plansRes.status}`);
      }
      const nextPlansIndex = await plansRes.json();
      const nextPlanId = nextPlansIndex.active_plan_id || "";

      const planQuery = nextPlanId ? `?plan_id=${encodeURIComponent(nextPlanId)}` : "";
      const [dataRes, refsRes] = await Promise.all([
        fetch(`/api/data${planQuery}`, { cache: "no-store" }),
        fetch(`/api/references${planQuery}`, { cache: "no-store" }),
      ]);
      if (!dataRes.ok) {
        throw new Error(`HTTP ${dataRes.status}`);
      }
      if (!refsRes.ok) {
        throw new Error(`HTTP ${refsRes.status}`);
      }
      const nextStudyData = normalizeStudyData(await dataRes.json());
      const nextRefsData = await refsRes.json();

      plansIndex = nextPlansIndex;
      loadedPlanId = nextPlanId;
      studyData = nextStudyData;
      referencesData = nextRefsData;
      clearUndoHistory();

      if (prevLoadedPlanId && prevLoadedPlanId !== nextPlanId) {
        pomodoro.selectedTaskId = "";
        clusterInitialized = false;
      }
      renderPlansSwitcher();

      els.projectNameInput.value = studyData.meta.project_name;
      els.pomodoroMinutesInput.value = studyData.meta.pomodoro_minutes;
      if (pomodoro.mode === "focus" && !pomodoro.isRunning && pomodoro.elapsedBeforeRunMs === 0) {
        pomodoro.durationSeconds = studyData.meta.pomodoro_minutes * 60;
      }
      renderSweepTitle(studyData.meta.project_name);
      setSaveBadge("saved", "Salvo");
      els.externalUpdateBanner.classList.add("hidden");
      lastKnownDataVersion = await fetchDataVersion();
      refreshApiKeyStatus();
      renderAll();
      renderReferences();
      maybeOpenFirstLaunchTutorial();
    } catch (error) {
      console.error("Failed to load study data:", error);
      setSaveBadge("error", "Falha ao carregar");
      showToast("Não foi possível carregar os dados do plano ativo.", "error", 6000);
      if (throwOnError) {
        throw error;
      }
    }
  }

  /* -------------------------------------------------------------------------- */
  /* Pomodoro timer (supports focused task OR free study mode)                  */
  /* -------------------------------------------------------------------------- */

  function playCompletionChime() {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const notes = [523.25, 659.25, 783.99];
      const now = ctx.currentTime;

      notes.forEach((freq, idx) => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = "sine";
        osc.frequency.setValueAtTime(freq, now + idx * 0.16);

        gain.gain.setValueAtTime(0.0001, now + idx * 0.16);
        gain.gain.exponentialRampToValueAtTime(0.12, now + idx * 0.16 + 0.03);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.16 + 0.35);

        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(now + idx * 0.16);
        osc.stop(now + idx * 0.16 + 0.38);
      });

      window.setTimeout(() => ctx.close().catch(() => {}), 1500);
    } catch (_) {
      // Ignore Web Audio failures
    }
  }

  function getPomodoroElapsedMs() {
    if (!pomodoro.isRunning || pomodoro.runStartedAtMs === null) {
      return pomodoro.elapsedBeforeRunMs;
    }
    return pomodoro.elapsedBeforeRunMs + (Date.now() - pomodoro.runStartedAtMs);
  }

  function getPomodoroSignedRemainingSeconds() {
    return pomodoro.durationSeconds - getPomodoroElapsedMs() / 1000;
  }

  function updatePomodoroUI() {
    const elapsedSec = getPomodoroElapsedMs() / 1000;
    const signedRemaining = getPomodoroSignedRemainingSeconds();
    const isOvertime = pomodoro.mode === "focus" && signedRemaining < 0;
    const formatted = formatClock(signedRemaining);
    els.pomodoroDisplay.textContent = formatted;

    const elapsedRatio =
      pomodoro.durationSeconds > 0 ? Math.min(1, elapsedSec / pomodoro.durationSeconds) : 0;
    const offset = RING_CIRCUMFERENCE * (1 - elapsedRatio);
    els.pomodoroRingFill.style.strokeDasharray = `${RING_CIRCUMFERENCE}`;
    els.pomodoroRingFill.style.strokeDashoffset = `${offset}`;
    els.pomodoroRingFill.style.stroke =
      pomodoro.mode === "focus" && !isOvertime ? "var(--primary)" : "var(--accent)";
    if (els.pomodoroRingWrap) {
      els.pomodoroRingWrap.classList.toggle("is-overtime", isOvertime);
    }

    const focusedLoc = findTaskLocation(pomodoro.selectedTaskId);
    if (focusedLoc) {
      els.pomoActiveTitle.textContent = focusedLoc.task.title;
      els.btnClearFocus.classList.remove("hidden");
    } else {
      els.pomoActiveTitle.textContent = "Modo livre (sem tarefa)";
      els.btnClearFocus.classList.add("hidden");
    }

    const totalMinutesNow = Math.round(elapsedSec / 60);
    els.btnModeFocus.classList.toggle("is-active", pomodoro.mode === "focus");
    els.btnModeBreak.classList.toggle("is-active", pomodoro.mode === "break");
    els.btnPomoStartPause.textContent = pomodoro.isRunning ? "Pausar" : "Iniciar";
    if (isOvertime) {
      els.btnPomoFinish.textContent = focusedLoc
        ? `Salvar (+${totalMinutesNow}m)`
        : `Finalizar (${totalMinutesNow}m)`;
    } else {
      els.btnPomoFinish.textContent = focusedLoc ? "Finalizar / Salvar" : "Finalizar";
    }
    els.btnPomoFinish.disabled = pomodoro.mode !== "focus" || getPomodoroElapsedMs() < 1000;

    const projectLabel = studyData?.meta?.project_name || "Folio";
    if (pomodoro.isRunning) {
      els.pomodoroStateCaption.textContent =
        pomodoro.mode === "break"
          ? "PAUSA"
          : isOvertime
            ? "TEMPO EXTRA"
            : focusedLoc
              ? "EM FOCO"
              : "ESTUDO LIVRE";
      const modeTag =
        pomodoro.mode === "break" ? "Pausa" : isOvertime ? "Extra" : "Foco";
      document.title = `${formatted} (${modeTag}) — ${projectLabel}`;
    } else {
      els.pomodoroStateCaption.textContent =
        pomodoro.mode === "break"
          ? "PAUSA 5M"
          : isOvertime
            ? "TEMPO EXTRA"
            : focusedLoc
              ? "PRONTO"
              : "MODO LIVRE";
      document.title = studyData?.meta?.project_name
        ? `${studyData.meta.project_name} — Folio`
        : "Folio — Plano de Estudos";
    }
  }

  function stopPomodoroInterval() {
    if (pomodoro.intervalId !== null) {
      window.clearInterval(pomodoro.intervalId);
      pomodoro.intervalId = null;
    }
  }

  function resetPomodoroState(mode = pomodoro.mode) {
    stopPomodoroInterval();
    pomodoro.mode = mode;
    pomodoro.isRunning = false;
    pomodoro.overtimeNotified = false;
    pomodoro.elapsedBeforeRunMs = 0;
    pomodoro.runStartedAtMs = null;
    pomodoro.durationSeconds =
      mode === "focus"
        ? (studyData?.meta?.pomodoro_minutes || 25) * 60
        : SHORT_BREAK_MINUTES * 60;
    updatePomodoroUI();
  }

  function completeBreakCycle() {
    stopPomodoroInterval();
    pomodoro.isRunning = false;
    pomodoro.runStartedAtMs = null;
    playCompletionChime();
    showToast("Pausa de 5 min concluída! Pronto para o próximo bloco de foco.", "success", 4500);
    resetPomodoroState("focus");
  }

  function startOrPausePomodoro() {
    if (!studyData) return;

    if (pomodoro.isRunning) {
      pomodoro.elapsedBeforeRunMs = getPomodoroElapsedMs();
      pomodoro.runStartedAtMs = null;
      pomodoro.isRunning = false;
      stopPomodoroInterval();
      updatePomodoroUI();
      return;
    }

    // If a pending task is focused, automatically transition it to in_progress
    if (pomodoro.mode === "focus" && pomodoro.selectedTaskId) {
      const loc = findTaskLocation(pomodoro.selectedTaskId);
      if (loc && loc.task.status === "pending") {
        loc.task.status = "in_progress";
        persistStudyData();
        renderMetrics();
        renderClusterMap();
        renderDays();
      }
    }

    pomodoro.isRunning = true;
    pomodoro.runStartedAtMs = Date.now();
    stopPomodoroInterval();
    pomodoro.intervalId = window.setInterval(() => {
      const signedRemaining = getPomodoroSignedRemainingSeconds();
      if (pomodoro.mode === "break" && signedRemaining <= 0) {
        completeBreakCycle();
        return;
      }
      // In focus mode, allow positive overtime (+MM:SS) so deep-flow sessions are never interrupted
      if (pomodoro.mode === "focus" && signedRemaining <= 0 && !pomodoro.overtimeNotified) {
        pomodoro.overtimeNotified = true;
        playCompletionChime();
        showToast(
          "Meta concluída! Se estiver no ritmo, continue — o tempo extra (+MM:SS) está sendo somado.",
          "success",
          5500
        );
      }
      updatePomodoroUI();
    }, 250);
    updatePomodoroUI();
  }

  function finishAndSavePomodoro() {
    if (pomodoro.mode !== "focus") return;

    const elapsedSeconds = getPomodoroElapsedMs() / 1000;
    const hitGoal = elapsedSeconds >= pomodoro.durationSeconds;
    const minutesToAdd = Math.round(elapsedSeconds / 60);
    const loc = findTaskLocation(pomodoro.selectedTaskId);
    resetPomodoroState(hitGoal ? "break" : "focus");

    if (!loc) {
      showToast(
        minutesToAdd > 0
          ? hitGoal
            ? `Sessão livre concluída (${minutesToAdd} min no total)! Pausa de 5 min pronta.`
            : `Sessão de estudo livre finalizada (${minutesToAdd} min).`
          : "Sessão de estudo livre encerrada.",
        hitGoal ? "success" : "info"
      );
      return;
    }

    if (minutesToAdd <= 0) {
      showToast("Menos de 30 segundos decorridos — nenhum minuto foi somado.", "info");
      return;
    }

    pushUndoSnapshot(`Salvar Pomodoro (+${minutesToAdd}m)`);
    loc.task.time_spent_minutes += minutesToAdd;
    persistStudyData();
    renderAll();
    showToast(
      hitGoal
        ? `+${minutesToAdd} min salvos em "${loc.task.title}"! Hora de uma pausa de 5 min.`
        : `+${minutesToAdd} min salvos em "${loc.task.title}".`,
      "success",
      4800
    );
  }

  function switchPomodoroMode(newMode) {
    if (pomodoro.mode === newMode) return;
    if (pomodoro.isRunning || pomodoro.elapsedBeforeRunMs > 0) {
      const confirmed = window.confirm(
        "Trocar de modo reiniciará o cronômetro atual sem salvar o tempo parcial. Deseja continuar?"
      );
      if (!confirmed) return;
    }
    resetPomodoroState(newMode);
  }

  function toggleTaskFocus(taskId, scrollToTop = false) {
    // Clicking the currently focused task again returns cleanly to Free Mode
    const nextTaskId = pomodoro.selectedTaskId === taskId ? "" : taskId;

    if (pomodoro.isRunning && pomodoro.selectedTaskId !== nextTaskId) {
      showToast("Pause ou finalize o Pomodoro atual antes de trocar o foco.", "warning");
      return;
    }

    pomodoro.selectedTaskId = nextTaskId;
    if (nextTaskId && pomodoro.mode !== "focus") {
      resetPomodoroState("focus");
    }

    renderPomodoroTaskOptions();
    renderClusterMap();
    renderDays();
    updatePomodoroUI();

    if (!nextTaskId) {
      showToast("Pomodoro voltou para o modo livre (sem tarefa).", "info", 2600);
    } else if (scrollToTop) {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  /* -------------------------------------------------------------------------- */
  /* Schedule mutations (tasks, days, rollover, comments)                       */
  /* -------------------------------------------------------------------------- */

  function cycleTaskStatus(taskId) {
    const loc = findTaskLocation(taskId);
    if (!loc) return;
    pushUndoSnapshot("Alterar status da tarefa");
    loc.task.status = STATUS_CYCLE[loc.task.status] || "pending";
    persistStudyData();
    renderAll();
  }

  function moveTaskToDate(taskId, targetDate) {
    const loc = findTaskLocation(taskId);
    if (!loc || loc.day.date === targetDate) return;

    const targetDay = findDayByDate(targetDate);
    if (!targetDay) return;

    pushUndoSnapshot("Mover tarefa de dia");
    loc.day.tasks.splice(loc.index, 1);
    targetDay.tasks.push(loc.task);
    persistStudyData();
    renderAll();
    showToast(`Tarefa "${loc.task.title}" movida para ${formatShortDate(targetDate)}.`, "success");
  }

  function moveTaskWithinDay(isoDate, taskId, delta) {
    const day = findDayByDate(isoDate);
    if (!day || !Array.isArray(day.tasks)) return;

    const currentIndex = day.tasks.findIndex((t) => t.id === taskId);
    if (currentIndex === -1) return;

    const targetIndex = currentIndex + delta;
    if (targetIndex < 0 || targetIndex >= day.tasks.length || targetIndex === currentIndex) {
      return;
    }

    pushUndoSnapshot("Reordenar tarefa");
    const [moved] = day.tasks.splice(currentIndex, 1);
    day.tasks.splice(targetIndex, 0, moved);
    persistStudyData();
    renderAll();
  }

  function clearTaskDragIndicators() {
    document
      .querySelectorAll(".task-item.is-drop-before, .task-item.is-drop-after")
      .forEach((el) => el.classList.remove("is-drop-before", "is-drop-after"));
    document
      .querySelectorAll(".day-card.is-drop-target")
      .forEach((el) => el.classList.remove("is-drop-target"));
  }

  function moveTaskToPosition(taskId, targetDate, targetTaskId = null, insertAfter = false) {
    const loc = findTaskLocation(taskId);
    if (!loc) return;
    const targetDay = findDayByDate(targetDate);
    if (!targetDay) return;
    if (targetTaskId && targetTaskId === taskId) return;

    const sameDay = loc.day.date === targetDate;
    const originalIndex = loc.index;

    let insertIndex;
    if (targetTaskId) {
      const targetIdxBefore = targetDay.tasks.findIndex((t) => t.id === targetTaskId);
      if (targetIdxBefore === -1) {
        insertIndex = targetDay.tasks.length;
      } else if (sameDay) {
        const adjustedTargetIdx =
          originalIndex < targetIdxBefore ? targetIdxBefore - 1 : targetIdxBefore;
        insertIndex = adjustedTargetIdx + (insertAfter ? 1 : 0);
      } else {
        insertIndex = targetIdxBefore + (insertAfter ? 1 : 0);
      }
    } else {
      insertIndex = sameDay ? loc.day.tasks.length - 1 : targetDay.tasks.length;
    }

    if (sameDay && insertIndex === originalIndex) {
      return;
    }

    pushUndoSnapshot(sameDay ? "Reordenar tarefa" : "Mover tarefa de dia");
    loc.day.tasks.splice(originalIndex, 1);
    const clampedIndex = Math.max(0, Math.min(targetDay.tasks.length, insertIndex));
    targetDay.tasks.splice(clampedIndex, 0, loc.task);

    persistStudyData();
    renderAll();
    if (!sameDay) {
      showToast(`Tarefa "${loc.task.title}" movida para ${formatShortDate(targetDate)}.`, "success");
    }
  }

  function toggleDayHidden(isoDate) {
    const day = findDayByDate(isoDate);
    if (!day) return;
    pushUndoSnapshot(day.hidden ? "Reexibir dia" : "Arquivar dia");
    day.hidden = !day.hidden;
    persistStudyData();
    renderAll();
    showToast(
      day.hidden
        ? `Dia ${formatShortDate(isoDate)} arquivado.`
        : `Dia ${formatShortDate(isoDate)} reexibido.`,
      "info",
      4500,
      { label: "Desfazer", onClick: undoLastChange }
    );
  }

  function rolloverPendingTasks() {
    if (!studyData) return;
    const todayIso = getOffsetIsoDate(0);
    const hasPendingToMove = studyData.days.some(
      (day) => day.date < todayIso && !day.hidden && day.tasks.some((t) => t.status !== "done")
    );
    if (!hasPendingToMove) {
      showToast("Nenhuma pendência em dias anteriores ativos para empurrar.", "info");
      return;
    }

    pushUndoSnapshot("Empurrar pendências");
    const toMove = [];

    for (const day of studyData.days) {
      if (day.date < todayIso && !day.hidden) {
        const remaining = [];
        for (const task of day.tasks) {
          if (task.status !== "done") {
            toMove.push(task);
          } else {
            remaining.push(task);
          }
        }
        day.tasks = remaining;
      }
    }

    let todayDay = findDayByDate(todayIso);
    if (!todayDay) {
      todayDay = {
        date: todayIso,
        hidden: false,
        comments: "",
        tasks: [],
      };
      studyData.days.push(todayDay);
    } else if (todayDay.hidden) {
      todayDay.hidden = false;
    }

    todayDay.tasks.push(...toMove);
    persistStudyData();
    renderAll();
    showToast(
      `${toMove.length} tarefa(s) pendente(s) movida(s) para hoje (${formatShortDate(todayIso)}).`,
      "success",
      5000,
      { label: "Desfazer", onClick: undoLastChange }
    );
  }

  function scheduleCommentSave(isoDate, newText, immediate = false) {
    const day = findDayByDate(isoDate);
    if (!day) return;

    const changed = day.comments !== newText;
    if (changed && !activeCommentUndoKeys.has(isoDate)) {
      pushUndoSnapshot("Comentário do dia");
      activeCommentUndoKeys.add(isoDate);
    }
    day.comments = newText;

    const existingTimer = commentDebounceTimers.get(isoDate);
    if (existingTimer) {
      window.clearTimeout(existingTimer);
      commentDebounceTimers.delete(isoDate);
    }

    if (immediate) {
      activeCommentUndoKeys.delete(isoDate);
      if (changed || existingTimer) persistStudyData();
      return;
    }

    if (!changed) return;

    setSaveBadge("saving", "Editando...");
    const timerId = window.setTimeout(() => {
      commentDebounceTimers.delete(isoDate);
      persistStudyData();
    }, COMMENT_DEBOUNCE_MS);
    commentDebounceTimers.set(isoDate, timerId);
  }

  /* -------------------------------------------------------------------------- */
  /* Modals: task CRUD (with per-task comments), day creation, settings, guide  */
  /* -------------------------------------------------------------------------- */

  function populateTaskModalDayOptions(selectedDate) {
    els.taskDateSelect.innerHTML = "";
    for (const day of studyData.days) {
      const opt = document.createElement("option");
      opt.value = day.date;
      const rel = getRelativeDayLabel(day.date);
      opt.textContent = `${day.date}${rel ? ` (${rel})` : ""}${day.hidden ? " [Arquivado]" : ""}`;
      if (day.date === selectedDate) opt.selected = true;
      els.taskDateSelect.appendChild(opt);
    }
  }

  function openTaskModal({ mode, date, taskId = null, focusField = "title" }) {
    if (!studyData || studyData.days.length === 0) return;

    populateTaskModalDayOptions(date);

    if (mode === "edit" && taskId) {
      const loc = findTaskLocation(taskId);
      if (!loc) return;
      els.taskModalTitle.textContent = `Editar Tarefa (${loc.task.id})`;
      els.taskEditId.value = loc.task.id;
      els.taskOriginDate.value = loc.day.date;
      els.taskTitleInput.value = loc.task.title;
      els.taskDescInput.value = loc.task.description || "";
      els.taskCommentsInput.value = loc.task.comments || "";
      els.taskDateSelect.value = loc.day.date;
      els.taskStatusSelect.value = loc.task.status;
      els.taskMinutesInput.value = String(loc.task.time_spent_minutes);
      els.btnDeleteTask.classList.remove("hidden");
    } else {
      els.taskModalTitle.textContent = "Nova Tarefa";
      els.taskEditId.value = "";
      els.taskOriginDate.value = date;
      els.taskTitleInput.value = "";
      els.taskDescInput.value = "";
      els.taskCommentsInput.value = "";
      els.taskDateSelect.value = date;
      els.taskStatusSelect.value = "pending";
      els.taskMinutesInput.value = "0";
      els.btnDeleteTask.classList.add("hidden");
    }

    els.taskModal.showModal();
    if (focusField === "comments") {
      els.taskCommentsInput.focus();
    } else {
      els.taskTitleInput.focus();
    }
  }

  function handleTaskFormSubmit(event) {
    event.preventDefault();
    const title = els.taskTitleInput.value.trim();
    if (!title) {
      showToast("Informe um título para a tarefa.", "warning");
      return;
    }

    const targetDate = els.taskDateSelect.value;
    const targetDay = findDayByDate(targetDate);
    if (!targetDay) return;

    const description = els.taskDescInput.value.trim();
    const comments = els.taskCommentsInput.value.trim();
    const status = els.taskStatusSelect.value;
    const minutes = Math.max(0, Number.parseInt(els.taskMinutesInput.value, 10) || 0);
    const editId = els.taskEditId.value;

    if (editId) {
      const loc = findTaskLocation(editId);
      if (!loc) return;
      pushUndoSnapshot("Editar tarefa");
      loc.task.title = title;
      loc.task.description = description;
      loc.task.comments = comments;
      loc.task.status = status;
      loc.task.time_spent_minutes = minutes;

      if (loc.day.date !== targetDate) {
        loc.day.tasks.splice(loc.index, 1);
        targetDay.tasks.push(loc.task);
      }
      showToast("Tarefa atualizada.", "success");
    } else {
      pushUndoSnapshot("Criar tarefa");
      const newTask = {
        id: generateNextTaskId(),
        title,
        description,
        comments,
        status,
        time_spent_minutes: minutes,
      };
      targetDay.tasks.push(newTask);
      showToast(`Tarefa ${newTask.id} adicionada em ${formatShortDate(targetDate)}.`, "success");
    }

    els.taskModal.close();
    persistStudyData();
    renderAll();
  }

  function handleDeleteTask() {
    const editId = els.taskEditId.value;
    if (!editId) return;
    const loc = findTaskLocation(editId);
    if (!loc) return;

    const confirmed = window.confirm(`Excluir permanentemente a tarefa "${loc.task.title}"?`);
    if (!confirmed) return;

    pushUndoSnapshot("Excluir tarefa");
    loc.day.tasks.splice(loc.index, 1);
    if (pomodoro.selectedTaskId === editId) {
      pomodoro.selectedTaskId = "";
      if (pomodoro.isRunning) resetPomodoroState("focus");
    }

    els.taskModal.close();
    persistStudyData();
    renderAll();
    showToast("Tarefa excluída.", "info", 5500, { label: "Desfazer", onClick: undoLastChange });
  }

  function openDayModal() {
    let defaultDate = getOffsetIsoDate(0);
    if (studyData && studyData.days.length > 0 && findDayByDate(defaultDate)) {
      const lastIso = studyData.days[studyData.days.length - 1].date;
      const [y, m, d] = lastIso.split("-").map(Number);
      defaultDate = formatLocalIsoDate(new Date(y, m - 1, d + 1));
    }
    els.newDayDateInput.value = defaultDate;
    els.dayModal.showModal();
    els.newDayDateInput.focus();
  }

  function handleDayFormSubmit(event) {
    event.preventDefault();
    const selectedDate = els.newDayDateInput.value;
    if (!selectedDate) return;

    const existing = findDayByDate(selectedDate);
    if (existing) {
      if (existing.hidden) {
        pushUndoSnapshot("Reexibir dia");
        existing.hidden = false;
        persistStudyData();
        renderAll();
        showToast(
          `Dia ${formatShortDate(selectedDate)} já existia arquivado e foi reexibido.`,
          "info"
        );
      } else {
        showToast(`O dia ${formatShortDate(selectedDate)} já está no cronograma.`, "warning");
      }
      els.dayModal.close();
      return;
    }

    pushUndoSnapshot("Criar dia");
    studyData.days.push({
      date: selectedDate,
      hidden: false,
      comments: "",
      tasks: [],
    });
    els.dayModal.close();
    persistStudyData();
    renderAll();
    showToast(`Dia ${formatShortDate(selectedDate)} criado.`, "success");
  }

  function commitProjectName(newName) {
    if (!studyData) return;
    const trimmed = newName.trim();
    if (!trimmed) return;
    if (trimmed !== studyData.meta.project_name) {
      pushUndoSnapshot("Renomear plano");
      studyData.meta.project_name = trimmed;
      els.projectNameInput.value = trimmed;
      if (plansIndex) {
        const targetPlanId = loadedPlanId || plansIndex.active_plan_id;
        const activePlan = plansIndex.plans.find((p) => p.id === targetPlanId);
        if (activePlan) {
          activePlan.name = trimmed;
          renderPlansSwitcher();
        }
      }
      renderSweepTitle(trimmed);
      persistStudyData();
      updatePomodoroUI();
    }
  }

  function saveTutorialDismissedFlag(dismissed) {
    prefs.tutorialDismissed = Boolean(dismissed);
    applyPreferences(true);
  }

  function openTutorialModal() {
    els.tutorialDontShowCheckbox.checked = Boolean(prefs.tutorialDismissed);
    if (!els.tutorialModal.open) {
      els.tutorialModal.showModal();
    }
  }

  function closeTutorialModal() {
    saveTutorialDismissedFlag(els.tutorialDontShowCheckbox.checked);
    els.tutorialModal.close();
  }

  function maybeOpenFirstLaunchTutorial() {
    if (tutorialAutoOpened) return;
    tutorialAutoOpened = true;
    if (prefs.tutorialDismissed) return;
    window.setTimeout(openTutorialModal, 320);
  }

  function setTutorialTab(tabKey) {
    document.querySelectorAll("[data-tutorial-tab]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.tutorialTab === tabKey);
    });
    document.querySelectorAll("[data-tutorial-pane]").forEach((pane) => {
      pane.classList.toggle("is-active", pane.dataset.tutorialPane === tabKey);
    });
  }

  async function openProjectFolderInOS() {
    try {
      const res = await fetch("/api/open-project-folder", { method: "POST" });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      showToast(`Pasta aberta: ${data.path || "Folio"}`, "success", 3800);
    } catch (error) {
      showToast(`Não foi possível abrir a pasta: ${error.message}`, "error", 5000);
    }
  }

  function showAgentInstallCallout(context, data) {
    const label = data.label || getActiveAgentProfile().name;
    const installUrl = data.install_url || getActiveAgentProfile().installUrl;
    const title = `${label} não foi encontrado neste computador`;
    const body =
      `Instale ${label} (ou escolha outro agente em ⚙) e clique novamente — ` +
      "ou abra a pasta do Folio manualmente.";

    if (context === "settings" && els.settingsAgentCallout) {
      els.settingsAgentCalloutTitle.textContent = title;
      els.settingsAgentCalloutBody.textContent = body;
      els.settingsAgentInstallLink.href = installUrl;
      els.settingsAgentInstallLink.textContent = `Instalar ${label} ↗`;
      els.settingsAgentCallout.classList.remove("hidden");
    } else if (els.tutorialAgentCallout) {
      els.tutorialAgentCalloutTitle.textContent = title;
      els.tutorialAgentCalloutBody.textContent = body;
      els.tutorialAgentInstallLink.href = installUrl;
      els.tutorialAgentInstallLink.textContent = `Instalar ${label} ↗`;
      els.tutorialAgentCallout.classList.remove("hidden");
    }
  }

  async function openPreferredAgent(context = "tutorial") {
    if (els.tutorialAgentCallout) els.tutorialAgentCallout.classList.add("hidden");
    if (els.settingsAgentCallout) els.settingsAgentCallout.classList.add("hidden");

    try {
      const res = await fetch("/api/open-agent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ agent: prefs.preferredAgent }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);

      if (data.status === "not_found") {
        showAgentInstallCallout(context, data);
        showToast(
          `${data.label || "Agente"} não encontrado — veja o link de instalação ou abra a pasta.`,
          "warning",
          4600
        );
        return;
      }

      showToast(
        `${data.tool || data.label} aberto na pasta do Folio! Regras de segurança carregadas automaticamente.`,
        "success",
        4600
      );
    } catch (error) {
      showToast(`Não foi possível abrir o agente: ${error.message}`, "error", 5000);
    }
  }

  async function openGuideModal() {
    els.guideModal.showModal();
    if (cachedGuideText) {
      els.guideContent.textContent = cachedGuideText;
      return;
    }
    els.guideContent.textContent = "Carregando Guia para IA...";
    try {
      const response = await fetch("/api/notebooklm-guide", { cache: "no-store" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      cachedGuideText = await response.text();
      els.guideContent.textContent = cachedGuideText;
    } catch (error) {
      els.guideContent.textContent = `Não foi possível carregar o guia: ${error.message}`;
    }
  }

  /* -------------------------------------------------------------------------- */
  /* AI integration actions                                                     */
  /* -------------------------------------------------------------------------- */

  async function copySessionContext() {
    if (!studyData) return;
    els.btnCopyContext.disabled = true;

    try {
      const { planId: targetPlanId, planName } = getLoadedPlanMeta();
      const planQuery = targetPlanId ? `?plan_id=${encodeURIComponent(targetPlanId)}` : "";
      const response = await fetch(`/api/progress-md${planQuery}`, { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const progressMd = (await response.text()).trim();

      const activeWindowDates = new Set([
        getOffsetIsoDate(-1),
        getOffsetIsoDate(0),
        getOffsetIsoDate(1),
      ]);

      // Strictly exclude days with hidden === true
      const windowDays = studyData.days.filter(
        (day) => activeWindowDates.has(day.date) && !day.hidden
      );

      const planStamp = targetPlanId
        ? `- **Plano ativo:** ${planName} (\`${targetPlanId}\`)`
        : `- **Plano ativo:** ${planName}`;

      const lines = [
        "# Contexto da Sessão de Estudos",
        planStamp,
        "",
        "## Resumo Macro (PROGRESSO_ESTUDOS.md)",
        "",
        progressMd,
        "",
        "---",
        "",
        "## Janela Ativa (Ontem, Hoje e Amanhã)",
        "",
      ];

      if (windowDays.length === 0) {
        lines.push("_Nenhum dia ativo encontrado na janela de ontem, hoje e amanhã._", "");
      } else {
        for (const day of windowDays) {
          const rel = getRelativeDayLabel(day.date);
          lines.push(`### ${day.date}${rel ? ` (${rel})` : ""}`);
          if (day.tasks.length === 0) {
            lines.push("- _(Sem tarefas cadastradas)_");
          } else {
            for (const task of day.tasks) {
              const marker =
                task.status === "done" ? "[x]" : task.status === "in_progress" ? "[~]" : "[ ]";
              const descPart = task.description ? ` — ${task.description}` : "";
              lines.push(
                `- ${marker} **${task.title}** (\`${task.id}\`, \`${task.status}\`, \`${task.time_spent_minutes}m\`)${descPart}`
              );
              if (task.comments && task.comments.trim()) {
                lines.push(`  - *Nota da tarefa:* ${task.comments.trim()}`);
              }
            }
          }
          if (day.comments && day.comments.trim()) {
            lines.push(`- **Comentários/Dúvidas do dia:** ${day.comments.trim()}`);
          }
          lines.push("");
        }
      }

      if (referencesData) {
        const readingPapers = (referencesData.papers || []).filter((p) => p.status === "reading");
        const openDoubts = (referencesData.doubts || "").trim();
        if (readingPapers.length > 0 || openDoubts) {
          lines.push("---", "", "## Referências em Leitura & Dúvidas Abertas", "");
          if (readingPapers.length > 0) {
            lines.push(
              `- **Papers em leitura:** ${readingPapers.map((p) => p.title).join("; ")}`
            );
          }
          if (openDoubts) {
            lines.push(`- **Diário de dúvidas:** ${openDoubts}`);
          }
          lines.push("");
        }
      }

      lines.push("---", "", SESSION_CONTEXT_FOOTER);
      await copyTextToClipboard(lines.join("\n"));
      showToast("Contexto da sessão copiado para a área de transferência!", "success");
    } catch (error) {
      console.error("Failed to copy session context:", error);
      showToast(`Erro ao copiar contexto: ${error.message}`, "error");
    } finally {
      els.btnCopyContext.disabled = false;
    }
  }

  async function copyAntigravityCommand() {
    try {
      await copyTextToClipboard(buildAgentUpdateCommand());
      showToast(`${getActiveAgentProfile().cmdLabel} copiado!`, "success");
    } catch (error) {
      showToast(`Erro ao copiar comando: ${error.message}`, "error");
    }
  }

  async function triggerGenerateMdApi() {
    els.btnGenerateMd.disabled = true;
    const originalText = els.btnGenerateMd.textContent;
    els.btnGenerateMd.textContent = "Atualizando...";

    const targetPlanId = loadedPlanId;
    const planQuery = targetPlanId ? `?plan_id=${encodeURIComponent(targetPlanId)}` : "";

    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), 35000);

    try {
      const response = await fetch(`/api/generate-md${planQuery}`, {
        method: "POST",
        signal: controller.signal,
      });
      const data = await response.json().catch(() => ({}));

      if (response.status === 400) {
        const cmdLabel = getActiveAgentProfile().cmdLabel;
        showToast(
          data.detail ||
            `Chave da API de resumo não configurada em ⚙. Configure uma chave ou use o botão '${cmdLabel}'.`,
          "warning",
          6000
        );
        return;
      }

      if (response.status === 404) {
        showToast(
          data.detail || "O plano ativo não foi encontrado no disco. Recarregando planos...",
          "warning",
          6000
        );
        await loadInitialData();
        return;
      }

      if (!response.ok) {
        throw new Error(data.detail || `HTTP ${response.status}`);
      }

      lastKnownDataVersion = (await fetchDataVersion()) || lastKnownDataVersion;
      showToast("Relatório de progresso atualizado com sucesso via API!", "success", 4500);
    } catch (error) {
      console.error("Failed to generate markdown:", error);
      const message =
        error.name === "AbortError"
          ? "Tempo limite excedido (35s). Verifique o terminal do uvicorn para detalhes do erro."
          : `Falha ao atualizar MD: ${error.message}`;
      showToast(message, "error", 6000);
    } finally {
      window.clearTimeout(timeoutId);
      els.btnGenerateMd.textContent = originalText;
      els.btnGenerateMd.disabled = false;
    }
  }

  /* -------------------------------------------------------------------------- */
  /* Cluster Explorer (5-day paginated window centered around Today)            */
  /* -------------------------------------------------------------------------- */

  function updateNodeInspector(task, day) {
    if (!task) {
      els.nodeInspector.innerHTML = `
        <span class="inspector-id mono-meta">PASSE O MOUSE EM UM NÓ</span>
        <strong class="inspector-title">Inspecione tarefas, minutos, notas e status</strong>
        <span class="inspector-meta">Clique no nó para alternar o foco no Pomodoro e destacar a tarefa abaixo.</span>
      `;
      return;
    }

    const noteLine =
      task.comments && task.comments.trim()
        ? ` · 💬 ${escapeHtml(task.comments.trim().slice(0, 72))}`
        : "";

    els.nodeInspector.innerHTML = `
      <span class="inspector-id mono-meta">${escapeHtml(task.id.toUpperCase())} · ${escapeHtml(day.date)} · ${escapeHtml(STATUS_LABELS[task.status])}</span>
      <strong class="inspector-title">${escapeHtml(task.title)}</strong>
      <span class="inspector-meta">${task.time_spent_minutes} min registrados${day.hidden ? " · Dia arquivado" : ""}${noteLine}</span>
    `;
  }

  function computeClusterSlice() {
    const allDays = studyData.days;
    const total = allDays.length;
    if (total <= CLUSTER_WINDOW_SIZE) {
      clusterWindowStart = 0;
      return { slice: allDays, start: 0, end: total, total };
    }

    if (!clusterInitialized) {
      clusterInitialized = true;
      const todayIso = getOffsetIsoDate(0);
      let anchorIdx = allDays.findIndex((d) => d.date >= todayIso);
      if (anchorIdx === -1) anchorIdx = total - 1;
      clusterWindowStart = Math.max(
        0,
        Math.min(total - CLUSTER_WINDOW_SIZE, anchorIdx - Math.floor(CLUSTER_WINDOW_SIZE / 2))
      );
    }

    clusterWindowStart = Math.max(0, Math.min(total - CLUSTER_WINDOW_SIZE, clusterWindowStart));
    const end = Math.min(total, clusterWindowStart + CLUSTER_WINDOW_SIZE);
    return {
      slice: allDays.slice(clusterWindowStart, end),
      start: clusterWindowStart,
      end,
      total,
    };
  }

  function renderClusterMap() {
    const svg = els.clusterSvg;
    svg.innerHTML = "";
    const ns = "http://www.w3.org/2000/svg";

    const { slice, start, end, total } = computeClusterSlice();
    if (total > CLUSTER_WINDOW_SIZE) {
      els.clusterPager.classList.remove("hidden");
      els.clusterPageLabel.textContent = `${start + 1}–${end} / ${total}`;
      els.btnClusterPrev.disabled = start <= 0;
      els.btnClusterNext.disabled = end >= total;
    } else {
      els.clusterPager.classList.add("hidden");
    }

    if (slice.length === 0) return;

    const width = 480;
    const spacing = width / (slice.length + 1);
    const todayIso = getOffsetIsoDate(0);

    slice.forEach((day, dayIdx) => {
      const cx = spacing * (dayIdx + 1);
      const cy = 92;

      const outer = document.createElementNS(ns, "circle");
      outer.setAttribute("cx", cx);
      outer.setAttribute("cy", cy);
      outer.setAttribute("r", 48);
      outer.setAttribute("class", "contour-ring");
      if (day.date === todayIso) outer.classList.add("is-active");
      svg.appendChild(outer);

      const inner = document.createElementNS(ns, "circle");
      inner.setAttribute("cx", cx);
      inner.setAttribute("cy", cy);
      inner.setAttribute("r", 27);
      inner.setAttribute("class", "contour-ring");
      svg.appendChild(inner);

      const label = document.createElementNS(ns, "text");
      label.setAttribute("x", cx);
      label.setAttribute("y", 164);
      label.setAttribute("class", "cluster-label");
      const rel = day.date === todayIso ? "HOJE" : formatShortDate(day.date);
      label.textContent = `${rel}${day.hidden ? "·arq" : ""}`;
      svg.appendChild(label);

      const taskCount = day.tasks.length;
      day.tasks.forEach((task, taskIdx) => {
        const angle =
          taskCount === 1 ? -Math.PI / 2 : (taskIdx / taskCount) * Math.PI * 2 - Math.PI / 3;
        const orbit = taskCount === 1 ? 0 : 24;
        const nx = cx + Math.cos(angle) * orbit;
        const ny = cy + Math.sin(angle) * orbit;
        const radius = Math.min(16, Math.max(8, 7 + Math.sqrt(task.time_spent_minutes) * 1.3));

        const node = document.createElementNS(ns, "circle");
        node.setAttribute("cx", nx);
        node.setAttribute("cy", ny);
        node.setAttribute("r", radius);
        node.setAttribute(
          "class",
          pomodoro.selectedTaskId === task.id ? "task-node is-focused" : "task-node"
        );
        node.setAttribute(
          "fill",
          task.status === "done"
            ? "var(--accent)"
            : task.status === "in_progress"
              ? "var(--primary)"
              : "var(--secondary)"
        );
        node.setAttribute("stroke", "var(--bg)");
        node.setAttribute("stroke-width", "2.2");

        node.addEventListener("mouseenter", () => {
          outer.classList.add("is-active");
          inner.classList.add("is-active");
          updateNodeInspector(task, day);
        });

        node.addEventListener("mouseleave", () => {
          if (day.date !== todayIso) outer.classList.remove("is-active");
          inner.classList.remove("is-active");
        });

        node.addEventListener("click", () => {
          if (activeTab !== "schedule") {
            setActiveTab("schedule");
          }
          if (day.hidden && !showArchived) {
            showArchived = true;
          }
          toggleTaskFocus(task.id, false);
          const taskEl = document.querySelector(`[data-task-id="${task.id}"]`);
          if (taskEl) {
            document
              .querySelectorAll(".task-item.is-highlighted")
              .forEach((el) => el.classList.remove("is-highlighted"));
            taskEl.classList.add("is-highlighted");
            taskEl.scrollIntoView({ behavior: "smooth", block: "center" });
          }
        });

        svg.appendChild(node);
      });
    });
  }

  /* -------------------------------------------------------------------------- */
  /* Rendering metrics, Pomodoro options, and day cards                         */
  /* -------------------------------------------------------------------------- */

  function renderMetrics() {
    let totalTasks = 0;
    let completedTasks = 0;
    let totalMinutes = 0;
    let activeDays = 0;
    let archivedDays = 0;

    for (const day of studyData.days) {
      if (day.hidden) archivedDays += 1;
      else activeDays += 1;

      for (const task of day.tasks) {
        totalTasks += 1;
        totalMinutes += task.time_spent_minutes;
        if (task.status === "done") completedTasks += 1;
      }
    }

    const pct = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0;
    els.metricCompleted.textContent = `${completedTasks}/${totalTasks} (${pct}%)`;
    els.metricTime.textContent = formatDuration(totalMinutes);
    els.metricDays.textContent = String(activeDays);

    els.btnToggleArchived.setAttribute("aria-pressed", String(showArchived));
    els.btnToggleArchived.innerHTML = showArchived
      ? `Ocultar arquivados (<span id="archived-count">${archivedDays}</span>)`
      : `Mostrar arquivados (<span id="archived-count">${archivedDays}</span>)`;
    els.archivedCount = document.getElementById("archived-count");
  }

  function renderPomodoroTaskOptions() {
    const select = els.pomodoroTaskSelect;
    const prevSelected = pomodoro.selectedTaskId;
    select.innerHTML = "";

    const freeOpt = document.createElement("option");
    freeOpt.value = "";
    freeOpt.textContent = "Modo livre (sem tarefa)";
    select.appendChild(freeOpt);

    const openTasks = [];
    const doneTasks = [];

    for (const day of studyData.days) {
      if (day.hidden) continue;
      const rel = getRelativeDayLabel(day.date) || formatShortDate(day.date);
      for (const task of day.tasks) {
        const entry = { task, label: `[${rel}] ${task.title} (${task.time_spent_minutes}m)` };
        if (task.status === "done") doneTasks.push(entry);
        else openTasks.push(entry);
      }
    }

    if (openTasks.length > 0) {
      const group = document.createElement("optgroup");
      group.label = "Em aberto";
      for (const item of openTasks) {
        const opt = document.createElement("option");
        opt.value = item.task.id;
        opt.textContent = item.label;
        group.appendChild(opt);
      }
      select.appendChild(group);
    }

    if (doneTasks.length > 0) {
      const group = document.createElement("optgroup");
      group.label = "Concluídas";
      for (const item of doneTasks) {
        const opt = document.createElement("option");
        opt.value = item.task.id;
        opt.textContent = item.label;
        group.appendChild(opt);
      }
      select.appendChild(group);
    }

    const stillValid = [...select.options].some((o) => o.value === prevSelected && prevSelected !== "");
    if (stillValid) {
      select.value = prevSelected;
    } else if (!pomodoro.isRunning) {
      pomodoro.selectedTaskId = "";
      select.value = "";
    }
  }

  function createTaskElement(day, task, taskIndex = 0, taskCount = 1) {
    const li = document.createElement("li");
    li.className = `task-item task-item--${task.status}`;
    if (pomodoro.selectedTaskId === task.id) {
      li.classList.add("is-focused");
    }
    li.draggable = true;
    li.dataset.taskId = task.id;
    li.dataset.date = day.date;

    li.addEventListener("dragstart", (event) => {
      if (event.target.closest("button, select, input, textarea, a")) {
        event.preventDefault();
        return;
      }
      draggedTask = { taskId: task.id, sourceDate: day.date };
      li.classList.add("is-dragging");
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", task.id);
    });

    li.addEventListener("dragend", () => {
      draggedTask = null;
      li.classList.remove("is-dragging");
      clearTaskDragIndicators();
    });

    li.addEventListener("dragover", (event) => {
      if (!draggedTask) return;
      event.preventDefault();
      event.stopPropagation();
      event.dataTransfer.dropEffect = "move";

      clearTaskDragIndicators();
      if (draggedTask.taskId === task.id) return;

      const rect = li.getBoundingClientRect();
      const insertAfter = event.clientY >= rect.top + rect.height / 2;
      li.classList.toggle("is-drop-before", !insertAfter);
      li.classList.toggle("is-drop-after", insertAfter);
    });

    li.addEventListener("dragleave", (event) => {
      if (!li.contains(event.relatedTarget)) {
        li.classList.remove("is-drop-before", "is-drop-after");
      }
    });

    li.addEventListener("drop", (event) => {
      if (!draggedTask) return;
      event.preventDefault();
      event.stopPropagation();

      const dropped = draggedTask;
      draggedTask = null;
      const rect = li.getBoundingClientRect();
      const insertAfter = event.clientY >= rect.top + rect.height / 2;
      clearTaskDragIndicators();

      if (dropped.taskId !== task.id) {
        moveTaskToPosition(dropped.taskId, day.date, task.id, insertAfter);
      }
    });

    // Top line: handle + title + optional comment symbol + minutes chip
    const top = document.createElement("div");
    top.className = "task-top";

    const topLeft = document.createElement("div");
    topLeft.className = "task-top-left";

    const handle = document.createElement("span");
    handle.className = "drag-handle";
    handle.textContent = "⋮⋮";
    handle.title = "Arraste para reordenar no dia ou mover para outro dia";
    topLeft.appendChild(handle);

    const titleSpan = document.createElement("span");
    titleSpan.className = "task-title";
    titleSpan.textContent = task.title;
    topLeft.appendChild(titleSpan);

    const topRight = document.createElement("div");
    topRight.className = "task-top-right";

    const hasComment = Boolean(task.comments && task.comments.trim());
    if (hasComment) {
      const commentBadge = document.createElement("button");
      commentBadge.type = "button";
      commentBadge.className = "comment-indicator";
      commentBadge.textContent = "💬";
      commentBadge.title = `Nota da tarefa: ${task.comments.trim()} (clique para editar)`;
      commentBadge.setAttribute("aria-label", "Ver ou editar comentário desta tarefa");
      commentBadge.addEventListener("click", () =>
        openTaskModal({ mode: "edit", date: day.date, taskId: task.id, focusField: "comments" })
      );
      topRight.appendChild(commentBadge);
    }

    const timeBtn = document.createElement("button");
    timeBtn.type = "button";
    timeBtn.className = "time-chip";
    timeBtn.textContent = `${task.time_spent_minutes}m`;
    timeBtn.title = "Clique para ajustar manualmente os minutos ou editar tarefa";
    timeBtn.addEventListener("click", () =>
      openTaskModal({ mode: "edit", date: day.date, taskId: task.id })
    );
    topRight.appendChild(timeBtn);

    top.appendChild(topLeft);
    top.appendChild(topRight);
    li.appendChild(top);

    if (task.description) {
      const desc = document.createElement("p");
      desc.className = "task-desc";
      desc.textContent = task.description;
      li.appendChild(desc);
    }

    // Footer row: status pill + task ID on left; move select, focus toggle, note/edit on right
    const foot = document.createElement("div");
    foot.className = "task-foot";

    const footLeft = document.createElement("div");
    footLeft.className = "task-foot-left";

    const statusBtn = document.createElement("button");
    statusBtn.type = "button";
    statusBtn.className = `status-btn status-btn--${task.status}`;
    statusBtn.textContent = STATUS_LABELS[task.status] || task.status;
    statusBtn.title = "Clique para alternar status (Pendente → Em progresso → Concluída)";
    statusBtn.addEventListener("click", () => cycleTaskStatus(task.id));
    footLeft.appendChild(statusBtn);

    const idSpan = document.createElement("span");
    idSpan.className = "mono-meta";
    idSpan.textContent = task.id;
    footLeft.appendChild(idSpan);

    const footRight = document.createElement("div");
    footRight.className = "task-foot-right";

    const orderControls = document.createElement("div");
    orderControls.className = "task-order-controls";
    orderControls.setAttribute("role", "group");
    orderControls.setAttribute("aria-label", `Ordenar tarefa ${task.title}`);

    const upBtn = document.createElement("button");
    upBtn.type = "button";
    upBtn.className = "task-order-btn";
    upBtn.textContent = "↑";
    upBtn.disabled = taskIndex === 0;
    upBtn.title = "Subir tarefa na lista do dia";
    upBtn.setAttribute("aria-label", `Mover tarefa "${task.title}" para cima`);
    upBtn.addEventListener("click", (event) => {
      event.stopPropagation();
      moveTaskWithinDay(day.date, task.id, -1);
    });

    const downBtn = document.createElement("button");
    downBtn.type = "button";
    downBtn.className = "task-order-btn";
    downBtn.textContent = "↓";
    downBtn.disabled = taskIndex >= taskCount - 1;
    downBtn.title = "Descer tarefa na lista do dia";
    downBtn.setAttribute("aria-label", `Mover tarefa "${task.title}" para baixo`);
    downBtn.addEventListener("click", (event) => {
      event.stopPropagation();
      moveTaskWithinDay(day.date, task.id, 1);
    });

    orderControls.appendChild(upBtn);
    orderControls.appendChild(downBtn);
    footRight.appendChild(orderControls);

    const moveSelect = document.createElement("select");
    moveSelect.className = "move-select";
    moveSelect.setAttribute("aria-label", `Mover tarefa ${task.title} para outro dia`);
    moveSelect.title = "Mover tarefa para outro dia";
    for (const candidateDay of studyData.days) {
      const opt = document.createElement("option");
      opt.value = candidateDay.date;
      const rel = getRelativeDayLabel(candidateDay.date);
      opt.textContent = rel
        ? `${formatShortDate(candidateDay.date)} (${rel})`
        : formatShortDate(candidateDay.date);
      if (candidateDay.date === day.date) opt.selected = true;
      moveSelect.appendChild(opt);
    }
    moveSelect.addEventListener("change", () => {
      if (moveSelect.value !== day.date) {
        moveTaskToDate(task.id, moveSelect.value);
      }
    });
    footRight.appendChild(moveSelect);

    const isFocused = pomodoro.selectedTaskId === task.id;
    const focusBtn = document.createElement("button");
    focusBtn.type = "button";
    focusBtn.className = isFocused ? "task-action-btn is-active-focus" : "task-action-btn";
    focusBtn.textContent = isFocused ? "Em foco" : "Focar";
    focusBtn.title = isFocused
      ? "Clique novamente para sair do foco (modo livre)"
      : "Focar esta tarefa no Pomodoro";
    focusBtn.addEventListener("click", () => toggleTaskFocus(task.id, !isFocused));
    footRight.appendChild(focusBtn);

    const noteBtn = document.createElement("button");
    noteBtn.type = "button";
    noteBtn.className = "task-action-btn";
    noteBtn.textContent = hasComment ? "Nota" : "+ Nota";
    noteBtn.title = "Adicionar ou editar comentário específico desta tarefa";
    noteBtn.addEventListener("click", () =>
      openTaskModal({ mode: "edit", date: day.date, taskId: task.id, focusField: "comments" })
    );
    footRight.appendChild(noteBtn);

    const editBtn = document.createElement("button");
    editBtn.type = "button";
    editBtn.className = "task-action-btn";
    editBtn.textContent = "Editar";
    editBtn.addEventListener("click", () =>
      openTaskModal({ mode: "edit", date: day.date, taskId: task.id })
    );
    footRight.appendChild(editBtn);

    foot.appendChild(footLeft);
    foot.appendChild(footRight);
    li.appendChild(foot);
    return li;
  }

  function createDayCardElement(day) {
    const todayIso = getOffsetIsoDate(0);
    const relLabel = getRelativeDayLabel(day.date);

    const card = document.createElement("article");
    card.className = "day-card glass-panel reactive-surface";
    card.dataset.date = day.date;
    if (day.date === todayIso) card.classList.add("day-card--today");
    if (day.hidden) card.classList.add("day-card--archived");

    // Drag-and-drop drop zone
    card.addEventListener("dragover", (event) => {
      if (!draggedTask || draggedTask.sourceDate === day.date) return;
      event.preventDefault();
      event.dataTransfer.dropEffect = "move";
      card.classList.add("is-drop-target");
    });

    card.addEventListener("dragleave", (event) => {
      if (!card.contains(event.relatedTarget)) {
        card.classList.remove("is-drop-target");
      }
    });

    card.addEventListener("drop", (event) => {
      event.preventDefault();
      const dropped = draggedTask;
      draggedTask = null;
      clearTaskDragIndicators();
      if (dropped && dropped.sourceDate !== day.date) {
        moveTaskToDate(dropped.taskId, day.date);
      }
    });

    // Header
    const top = document.createElement("div");
    top.className = "day-card-top";

    const titleStack = document.createElement("div");
    titleStack.className = "day-title-stack";

    const heading = document.createElement("h3");
    heading.className = "day-name";
    heading.textContent = formatDisplayDate(day.date);
    titleStack.appendChild(heading);

    const metaLine = document.createElement("div");
    metaLine.className = "day-meta-line";

    const isoSpan = document.createElement("span");
    isoSpan.className = "mono-meta";
    isoSpan.textContent = day.date;
    metaLine.appendChild(isoSpan);

    if (relLabel) {
      const badge = document.createElement("span");
      badge.className = relLabel === "Hoje" ? "day-badge day-badge--today" : "day-badge";
      badge.textContent = relLabel.toUpperCase();
      metaLine.appendChild(badge);
    }

    if (day.hidden) {
      const archBadge = document.createElement("span");
      archBadge.className = "day-badge day-badge--archived";
      archBadge.textContent = "ARQUIVADO";
      metaLine.appendChild(archBadge);
    }

    const dayMinutes = day.tasks.reduce((sum, t) => sum + t.time_spent_minutes, 0);
    const minsMeta = document.createElement("span");
    minsMeta.className = "mono-meta";
    minsMeta.textContent = `· ${dayMinutes}m`;
    metaLine.appendChild(minsMeta);

    titleStack.appendChild(metaLine);

    const actions = document.createElement("div");
    actions.className = "day-actions";

    const addTaskBtn = document.createElement("button");
    addTaskBtn.type = "button";
    addTaskBtn.className = "glass-btn glass-btn--xs";
    addTaskBtn.textContent = "+ Tarefa";
    addTaskBtn.addEventListener("click", () => openTaskModal({ mode: "create", date: day.date }));
    actions.appendChild(addTaskBtn);

    const archiveBtn = document.createElement("button");
    archiveBtn.type = "button";
    archiveBtn.className = "glass-btn glass-btn--xs";
    archiveBtn.textContent = day.hidden ? "Reexibir" : "Arquivar";
    archiveBtn.addEventListener("click", () => toggleDayHidden(day.date));
    actions.appendChild(archiveBtn);

    top.appendChild(titleStack);
    top.appendChild(actions);
    card.appendChild(top);

    // Tasks
    if (day.tasks.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-tasks";
      empty.textContent = "Nenhuma tarefa neste dia. Clique em '+ Tarefa' ou arraste uma para cá.";
      card.appendChild(empty);
    } else {
      const ul = document.createElement("ul");
      ul.className = "task-list";

      const resolveGapDropTarget = (clientY) => {
        const items = [...ul.querySelectorAll(":scope > .task-item")];
        if (items.length === 0) return null;
        for (const itemEl of items) {
          const rect = itemEl.getBoundingClientRect();
          const midY = rect.top + rect.height / 2;
          if (clientY < midY) {
            return { el: itemEl, taskId: itemEl.dataset.taskId, insertAfter: false };
          }
        }
        const lastEl = items[items.length - 1];
        return { el: lastEl, taskId: lastEl.dataset.taskId, insertAfter: true };
      };

      ul.addEventListener("dragover", (event) => {
        if (!draggedTask || event.target !== ul) return;
        event.preventDefault();
        event.stopPropagation();
        event.dataTransfer.dropEffect = "move";
        clearTaskDragIndicators();
        const target = resolveGapDropTarget(event.clientY);
        if (target && target.taskId !== draggedTask.taskId) {
          target.el.classList.toggle("is-drop-before", !target.insertAfter);
          target.el.classList.toggle("is-drop-after", target.insertAfter);
        }
      });

      ul.addEventListener("drop", (event) => {
        if (!draggedTask || event.target !== ul) return;
        event.preventDefault();
        event.stopPropagation();
        const dropped = draggedTask;
        draggedTask = null;
        const target = resolveGapDropTarget(event.clientY);
        clearTaskDragIndicators();
        if (target && target.taskId && target.taskId !== dropped.taskId) {
          moveTaskToPosition(dropped.taskId, day.date, target.taskId, target.insertAfter);
        }
      });

      ul.addEventListener("dragleave", (event) => {
        if (!ul.contains(event.relatedTarget)) {
          clearTaskDragIndicators();
        }
      });

      day.tasks.forEach((task, taskIdx) => {
        ul.appendChild(createTaskElement(day, task, taskIdx, day.tasks.length));
      });
      card.appendChild(ul);
    }

    // Day comments
    const commentsWrap = document.createElement("div");
    commentsWrap.className = "day-comments";

    const label = document.createElement("label");
    const textareaId = `comments-${day.date}`;
    label.className = "day-comments-label";
    label.htmlFor = textareaId;
    label.textContent = "Comentários do dia";

    const textarea = document.createElement("textarea");
    textarea.id = textareaId;
    textarea.className = "day-comments-textarea";
    textarea.value = day.comments || "";
    textarea.placeholder = "Dúvidas gerais, travas ou observações do dia...";
    textarea.addEventListener("input", () => {
      autoResizeTextarea(textarea);
      scheduleCommentSave(day.date, textarea.value, false);
    });
    textarea.addEventListener("blur", () => scheduleCommentSave(day.date, textarea.value, true));

    commentsWrap.appendChild(label);
    commentsWrap.appendChild(textarea);
    card.appendChild(commentsWrap);

    return card;
  }

  function renderDays() {
    els.daysContainer.innerHTML = "";
    const visibleDays = studyData.days.filter((day) => showArchived || !day.hidden);

    if (visibleDays.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-state glass-panel";
      empty.innerHTML =
        "<p>Nenhum dia visível no momento. Clique em <strong>+ Novo Dia</strong> ou exiba os dias arquivados.</p>";
      els.daysContainer.appendChild(empty);
      return;
    }

    for (const day of visibleDays) {
      els.daysContainer.appendChild(createDayCardElement(day));
    }

    bindGlassSpotlights();
    window.requestAnimationFrame(resizeAllVisibleTextareas);
  }

  /* -------------------------------------------------------------------------- */
  /* References tab: Papers, Success Criteria, Parallel Book, Doubts & Decision */
  /* -------------------------------------------------------------------------- */

  function generateNextPrefixedId(items, prefix) {
    let maxNum = 0;
    const pattern = new RegExp(`^${prefix}-(\\d+)$`);
    for (const item of items) {
      const match = pattern.exec(item.id);
      if (match) {
        const num = Number.parseInt(match[1], 10);
        if (num > maxNum) maxNum = num;
      }
    }
    return `${prefix}-${String(maxNum + 1).padStart(3, "0")}`;
  }

  function setActiveTab(tabName) {
    activeTab = tabName;
    const isSchedule = tabName === "schedule";

    els.tabBtnSchedule.classList.toggle("is-active", isSchedule);
    els.tabBtnSchedule.setAttribute("aria-selected", String(isSchedule));
    els.tabBtnReferences.classList.toggle("is-active", !isSchedule);
    els.tabBtnReferences.setAttribute("aria-selected", String(!isSchedule));

    els.scheduleView.classList.toggle("hidden", !isSchedule);
    els.scheduleToolbarActions.classList.toggle("hidden", !isSchedule);
    els.referencesView.classList.toggle("hidden", isSchedule);

    window.requestAnimationFrame(resizeAllVisibleTextareas);
  }

  function scheduleRefsNotesSave(immediate = false) {
    if (!referencesData) return;
    const nextDoubts = els.refsDoubtsInput.value;
    const nextQuestion = els.refsQuestionInput.value;
    const nextFamilies = els.refsFamiliesInput.value;
    const changed =
      referencesData.doubts !== nextDoubts ||
      referencesData.decision_question !== nextQuestion ||
      referencesData.decision_families !== nextFamilies;

    if (changed && !activeRefsNoteUndo) {
      pushUndoSnapshot("Anotações de referências");
      activeRefsNoteUndo = true;
    }

    referencesData.doubts = nextDoubts;
    referencesData.decision_question = nextQuestion;
    referencesData.decision_families = nextFamilies;

    const hadPendingTimer = Boolean(refsNoteDebounceTimer);
    if (refsNoteDebounceTimer) {
      window.clearTimeout(refsNoteDebounceTimer);
      refsNoteDebounceTimer = null;
    }

    if (immediate) {
      activeRefsNoteUndo = false;
      if (changed || hadPendingTimer) persistReferencesData();
      return;
    }

    if (!changed) return;

    setSaveBadge("saving", "Editando...");
    refsNoteDebounceTimer = window.setTimeout(() => {
      refsNoteDebounceTimer = null;
      persistReferencesData();
    }, COMMENT_DEBOUNCE_MS);
  }

  function renderChecklistSection({ items, listEl, pctEl, barEl, undoPrefix = "item" }) {
    listEl.innerHTML = "";
    let doneCount = 0;

    for (const item of items) {
      if (item.done) doneCount += 1;

      const li = document.createElement("li");
      li.className = item.done ? "ref-row is-done" : "ref-row";

      const label = document.createElement("label");
      label.className = "ref-check-label";

      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.checked = Boolean(item.done);
      cb.addEventListener("change", () => {
        pushUndoSnapshot(`Marcar ${undoPrefix}`);
        item.done = cb.checked;
        persistReferencesData();
        renderReferences();
      });

      const span = document.createElement("span");
      span.className = "ref-item-text";
      span.textContent = item.title;

      label.appendChild(cb);
      label.appendChild(span);

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "ref-delete-btn";
      delBtn.textContent = "✕";
      delBtn.title = "Remover item";
      delBtn.setAttribute("aria-label", `Remover ${item.title}`);
      delBtn.addEventListener("click", () => {
        const idx = items.indexOf(item);
        if (idx !== -1) {
          pushUndoSnapshot(`Remover ${undoPrefix}`);
          items.splice(idx, 1);
          persistReferencesData();
          renderReferences();
          showToast("Item removido.", "info", 4500, { label: "Desfazer", onClick: undoLastChange });
        }
      });

      li.appendChild(label);
      li.appendChild(delBtn);
      listEl.appendChild(li);
    }

    const total = items.length;
    const pct = total > 0 ? Math.round((doneCount / total) * 100) : 0;
    pctEl.textContent = `${doneCount}/${total} (${pct}%)`;
    barEl.style.width = `${pct}%`;
    return { doneCount, total };
  }

  function renderReferences() {
    if (!referencesData) return;

    // Render papers
    els.refsPapersList.innerHTML = "";
    const requiredPapers = referencesData.papers.filter((p) => !p.optional);
    const readRequired = requiredPapers.filter((p) => p.status === "read").length;
    const readingCount = referencesData.papers.filter((p) => p.status === "reading").length;

    for (const paper of referencesData.papers) {
      const li = document.createElement("li");
      li.className = paper.status === "read" ? "ref-row is-done" : "ref-row";

      const text = document.createElement("span");
      text.className = "ref-item-text";
      text.style.fontSize = "0.86rem";
      text.textContent = paper.title;

      const right = document.createElement("div");
      right.className = "ref-row-right";

      if (paper.optional) {
        const optTag = document.createElement("span");
        optTag.className = "paper-opt-tag";
        optTag.textContent = "opcional";
        right.appendChild(optTag);
      }

      const statusBtn = document.createElement("button");
      statusBtn.type = "button";
      statusBtn.className = `paper-status-btn paper-status-btn--${paper.status}`;
      statusBtn.textContent = PAPER_STATUS_LABELS[paper.status] || paper.status;
      statusBtn.title = "Clique para alternar: Não iniciado → Lendo → Lido";
      statusBtn.addEventListener("click", () => {
        pushUndoSnapshot("Alterar status do paper");
        paper.status = PAPER_STATUS_CYCLE[paper.status] || "not_started";
        persistReferencesData();
        renderReferences();
      });
      right.appendChild(statusBtn);

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "ref-delete-btn";
      delBtn.textContent = "✕";
      delBtn.title = "Remover paper";
      delBtn.addEventListener("click", () => {
        const idx = referencesData.papers.indexOf(paper);
        if (idx !== -1) {
          pushUndoSnapshot("Remover paper");
          referencesData.papers.splice(idx, 1);
          persistReferencesData();
          renderReferences();
          showToast("Paper removido.", "info", 4500, {
            label: "Desfazer",
            onClick: undoLastChange,
          });
        }
      });
      right.appendChild(delBtn);

      li.appendChild(text);
      li.appendChild(right);
      els.refsPapersList.appendChild(li);
    }

    const critStats = renderChecklistSection({
      items: referencesData.criteria,
      listEl: els.refsCriteriaList,
      pctEl: els.refsCriteriaPct,
      barEl: els.refsCriteriaBar,
      undoPrefix: "critério",
    });

    els.refsBookHeading.textContent = referencesData.book_title || "Livro ou Curso Paralelo";
    const bookStats = renderChecklistSection({
      items: referencesData.book_chapters,
      listEl: els.refsBookList,
      pctEl: els.refsBookPct,
      barEl: els.refsBookBar,
      undoPrefix: "capítulo",
    });

    // Update KPI cards & tab pill
    els.refsKpiPapers.textContent = `${readRequired} / ${requiredPapers.length}`;
    els.refsKpiReading.textContent = String(readingCount);
    els.refsKpiCriteria.textContent = `${critStats.doneCount} / ${critStats.total}`;
    els.refsKpiBook.textContent = `${bookStats.doneCount} / ${bookStats.total}`;
    els.refsTabBadge.textContent = `${readRequired}/${requiredPapers.length} · ${critStats.doneCount}/${critStats.total} · ${bookStats.doneCount}/${bookStats.total}`;

    // Sync textareas only if user is not actively typing inside them
    if (document.activeElement !== els.refsDoubtsInput) {
      els.refsDoubtsInput.value = referencesData.doubts || "";
    }
    if (document.activeElement !== els.refsQuestionInput) {
      els.refsQuestionInput.value = referencesData.decision_question || "";
    }
    if (document.activeElement !== els.refsFamiliesInput) {
      els.refsFamiliesInput.value = referencesData.decision_families || "";
    }

    bindGlassSpotlights();
    window.requestAnimationFrame(resizeAllVisibleTextareas);
  }

  function renderAll() {
    if (!studyData) return;
    sortDaysInPlace();
    renderMetrics();
    renderPomodoroTaskOptions();
    renderClusterMap();
    renderDays();
    updatePomodoroUI();
    bindGlassSpotlights();
  }

  /* -------------------------------------------------------------------------- */
  /* Event wiring                                                               */
  /* -------------------------------------------------------------------------- */

  function bindEvents() {
    // Inline title click-to-edit preserving pointer sweep display
    const openInlineTitleEdit = () => {
      if (!studyData) return;
      els.projectNameInput.value = studyData.meta.project_name;
      els.sweepTitle.classList.add("hidden");
      els.projectNameInput.classList.remove("hidden");
      els.projectNameInput.focus();
      els.projectNameInput.select();
    };

    const closeInlineTitleEdit = () => {
      commitProjectName(els.projectNameInput.value);
      els.projectNameInput.classList.add("hidden");
      els.sweepTitle.classList.remove("hidden");
    };

    els.sweepTitle.addEventListener("click", openInlineTitleEdit);
    els.sweepTitle.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openInlineTitleEdit();
      }
    });
    els.projectNameInput.addEventListener("blur", closeInlineTitleEdit);
    els.projectNameInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter") els.projectNameInput.blur();
      if (event.key === "Escape") {
        els.projectNameInput.value = studyData.meta.project_name;
        els.projectNameInput.blur();
      }
    });

    // Plan switcher & modal bindings
    els.planSelect.addEventListener("change", () => switchActivePlan(els.planSelect.value));
    els.btnNewPlan.addEventListener("click", () => openPlanModal("create"));
    els.btnManagePlan.addEventListener("click", () => openPlanModal("edit"));
    els.planForm.addEventListener("submit", handlePlanFormSubmit);
    els.btnDeletePlan.addEventListener("click", handleDeleteCurrentPlan);
    els.btnClosePlanModal.addEventListener("click", () => els.planModal.close());
    els.btnCancelPlan.addEventListener("click", () => els.planModal.close());

    // Header AI, tutorial & settings buttons
    els.btnCopyContext.addEventListener("click", copySessionContext);
    els.btnCopyAntigravity.addEventListener("click", copyAntigravityCommand);
    els.btnGenerateMd.addEventListener("click", triggerGenerateMdApi);
    els.btnOpenTutorial.addEventListener("click", openTutorialModal);

    // Tutorial modal bindings (persist checkbox immediately on toggle and on close/Esc)
    els.tutorialDontShowCheckbox.addEventListener("change", () => {
      saveTutorialDismissedFlag(els.tutorialDontShowCheckbox.checked);
    });
    els.tutorialModal.addEventListener("close", () => {
      saveTutorialDismissedFlag(els.tutorialDontShowCheckbox.checked);
    });
    els.btnCloseTutorial.addEventListener("click", closeTutorialModal);
    els.btnDoneTutorial.addEventListener("click", closeTutorialModal);
    els.btnTutorialOpenGuide.addEventListener("click", () => {
      closeTutorialModal();
      openGuideModal();
    });
    if (els.btnTutorialOpenAgent) {
      els.btnTutorialOpenAgent.addEventListener("click", () => openPreferredAgent("tutorial"));
    }
    if (els.btnTutorialCalloutSettings) {
      els.btnTutorialCalloutSettings.addEventListener("click", () => {
        closeTutorialModal();
        els.btnOpenSettings.click();
      });
    }
    if (els.btnCopyFirstPrompt) {
      els.btnCopyFirstPrompt.addEventListener("click", async () => {
        try {
          await copyTextToClipboard(buildFirstAgentPrompt());
          showToast("1º comando de apresentação copiado!", "success");
        } catch (error) {
          showToast(`Erro ao copiar comando: ${error.message}`, "error");
        }
      });
    }
    document.querySelectorAll("[data-tutorial-tab]").forEach((btn) => {
      btn.addEventListener("click", () => setTutorialTab(btn.dataset.tutorialTab));
    });

    // External file change banner bindings
    els.btnReloadExternal.addEventListener("click", async () => {
      cancelPendingDebounceTimers();
      await saveQueue;
      try {
        await loadInitialData({ throwOnError: true });
        showToast("Plano recarregado com as alterações mais recentes!", "success");
      } catch (_) {
        // Error badge and toast already surfaced by loadInitialData()
      }
    });
    els.btnDismissExternal.addEventListener("click", async () => {
      lastKnownDataVersion = (await fetchDataVersion()) || lastKnownDataVersion;
      els.externalUpdateBanner.classList.add("hidden");
    });

    els.btnOpenSettings.addEventListener("click", () => {
      els.settingsApiKeyInput.value = "";
      if (els.settingsAgentCallout) els.settingsAgentCallout.classList.add("hidden");
      refreshApiKeyStatus();
      els.settingsModal.showModal();
    });
    if (els.settingsApiProviderSelect) {
      els.settingsApiProviderSelect.addEventListener("change", () => {
        els.settingsApiKeyInput.value = "";
        refreshApiKeyStatus(els.settingsApiProviderSelect.value);
      });
    }
    els.btnSaveApiKey.addEventListener("click", () => saveApiKeyFromSettings(false));
    els.btnClearApiKey.addEventListener("click", () => saveApiKeyFromSettings(true));
    els.btnCloseSettings.addEventListener("click", () => els.settingsModal.close());
    els.btnSaveSettings.addEventListener("click", () => els.settingsModal.close());
    els.btnSettingsOpenGuide.addEventListener("click", () => {
      els.settingsModal.close();
      openGuideModal();
    });
    if (els.btnSettingsOpenAgent) {
      els.btnSettingsOpenAgent.addEventListener("click", () => openPreferredAgent("settings"));
    }
    if (els.btnSettingsCalloutFolder) {
      els.btnSettingsCalloutFolder.addEventListener("click", openProjectFolderInOS);
    }
    els.btnOpenProjectFolder.addEventListener("click", openProjectFolderInOS);
    if (els.btnTutorialOpenFolder) {
      els.btnTutorialOpenFolder.addEventListener("click", openProjectFolderInOS);
    }

    // Appearance & AI agent controls inside Settings modal
    document.querySelectorAll("[data-set-agent]").forEach((btn) => {
      btn.addEventListener("click", () => {
        prefs.preferredAgent = btn.dataset.setAgent;
        if (els.settingsAgentCallout) els.settingsAgentCallout.classList.add("hidden");
        if (els.tutorialAgentCallout) els.tutorialAgentCallout.classList.add("hidden");
        applyPreferences(true);
        showToast(`Agente preferido: ${getActiveAgentProfile().name}`, "info", 2400);
      });
    });
    document.querySelectorAll("[data-set-palette]").forEach((btn) => {
      btn.addEventListener("click", () => {
        prefs.palette = btn.dataset.setPalette;
        applyPreferences(true);
      });
    });

    document.querySelectorAll("[data-set-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        prefs.mode = btn.dataset.setMode;
        applyPreferences(true);
      });
    });

    document.querySelectorAll("[data-set-glass]").forEach((btn) => {
      btn.addEventListener("click", () => {
        prefs.glass = btn.dataset.setGlass;
        applyPreferences(true);
      });
    });

    document.querySelectorAll("[data-set-motion]").forEach((btn) => {
      btn.addEventListener("click", () => {
        prefs.motion = btn.dataset.setMotion === "on";
        applyPreferences(true);
      });
    });

    // Pomodoro bindings
    els.pomodoroTaskSelect.addEventListener("change", () => {
      if (pomodoro.isRunning) {
        showToast("Pause ou finalize o Pomodoro atual antes de trocar o foco.", "warning");
        els.pomodoroTaskSelect.value = pomodoro.selectedTaskId;
        return;
      }
      pomodoro.selectedTaskId = els.pomodoroTaskSelect.value;
      renderClusterMap();
      renderDays();
      updatePomodoroUI();
    });

    els.btnClearFocus.addEventListener("click", () => {
      if (pomodoro.selectedTaskId) {
        toggleTaskFocus(pomodoro.selectedTaskId, false);
      }
    });

    els.btnModeFocus.addEventListener("click", () => switchPomodoroMode("focus"));
    els.btnModeBreak.addEventListener("click", () => switchPomodoroMode("break"));
    els.btnPomoStartPause.addEventListener("click", startOrPausePomodoro);
    els.btnPomoFinish.addEventListener("click", finishAndSavePomodoro);
    els.btnPomoReset.addEventListener("click", () => resetPomodoroState(pomodoro.mode));

    els.pomodoroMinutesInput.addEventListener("change", () => {
      if (!studyData) return;
      const parsed = Number.parseInt(els.pomodoroMinutesInput.value, 10);
      const clamped = Number.isNaN(parsed) ? 25 : Math.min(180, Math.max(1, parsed));
      els.pomodoroMinutesInput.value = String(clamped);

      if (clamped !== studyData.meta.pomodoro_minutes) {
        pushUndoSnapshot("Alterar duração do Pomodoro");
        studyData.meta.pomodoro_minutes = clamped;
        persistStudyData();
      }

      if (pomodoro.mode === "focus" && !pomodoro.isRunning && pomodoro.elapsedBeforeRunMs === 0) {
        pomodoro.durationSeconds = clamped * 60;
        updatePomodoroUI();
      }
    });

    // Cluster pager bindings
    els.btnClusterPrev.addEventListener("click", () => {
      clusterWindowStart = Math.max(0, clusterWindowStart - 1);
      renderClusterMap();
    });
    els.btnClusterNext.addEventListener("click", () => {
      clusterWindowStart += 1;
      renderClusterMap();
    });

    // Workspace tab & Undo/Redo bindings
    els.tabBtnSchedule.addEventListener("click", () => setActiveTab("schedule"));
    els.tabBtnReferences.addEventListener("click", () => setActiveTab("references"));
    if (els.btnUndo) els.btnUndo.addEventListener("click", undoLastChange);
    if (els.btnRedo) els.btnRedo.addEventListener("click", redoLastChange);

    // Global Ctrl+Z / Ctrl+Y shortcuts (ignored inside editable text inputs or open modals)
    window.addEventListener("keydown", (event) => {
      if (!(event.ctrlKey || event.metaKey) || event.altKey) return;
      if (document.querySelector("dialog[open]")) return;
      const activeEl = document.activeElement;
      if (
        activeEl &&
        (activeEl.tagName === "INPUT" ||
          activeEl.tagName === "TEXTAREA" ||
          activeEl.tagName === "SELECT" ||
          activeEl.isContentEditable)
      ) {
        return;
      }

      const key = event.key.toLowerCase();
      if (key === "z" && !event.shiftKey) {
        if (undoStack.length > 0) {
          event.preventDefault();
          undoLastChange();
        }
      } else if (key === "y" || (key === "z" && event.shiftKey)) {
        if (redoStack.length > 0) {
          event.preventDefault();
          redoLastChange();
        }
      }
    });

    // References quick-add & auto-grow notes bindings
    els.formAddPaper.addEventListener("submit", (event) => {
      event.preventDefault();
      if (!referencesData) return;
      const title = els.inputAddPaper.value.trim();
      if (!title) return;
      pushUndoSnapshot("Adicionar paper");
      referencesData.papers.push({
        id: generateNextPrefixedId(referencesData.papers, "p"),
        title,
        status: "not_started",
        optional: false,
      });
      els.inputAddPaper.value = "";
      persistReferencesData();
      renderReferences();
    });

    els.formAddCriteria.addEventListener("submit", (event) => {
      event.preventDefault();
      if (!referencesData) return;
      const title = els.inputAddCriteria.value.trim();
      if (!title) return;
      pushUndoSnapshot("Adicionar critério");
      referencesData.criteria.push({
        id: generateNextPrefixedId(referencesData.criteria, "c"),
        title,
        done: false,
      });
      els.inputAddCriteria.value = "";
      persistReferencesData();
      renderReferences();
    });

    els.formAddChapter.addEventListener("submit", (event) => {
      event.preventDefault();
      if (!referencesData) return;
      const title = els.inputAddChapter.value.trim();
      if (!title) return;
      pushUndoSnapshot("Adicionar capítulo");
      referencesData.book_chapters.push({
        id: generateNextPrefixedId(referencesData.book_chapters, "b"),
        title,
        done: false,
      });
      els.inputAddChapter.value = "";
      persistReferencesData();
      renderReferences();
    });

    [els.refsDoubtsInput, els.refsQuestionInput, els.refsFamiliesInput].forEach((ta) => {
      ta.addEventListener("input", () => {
        autoResizeTextarea(ta);
        scheduleRefsNotesSave(false);
      });
      ta.addEventListener("blur", () => scheduleRefsNotesSave(true));
    });

    // Schedule toolbar bindings
    els.btnRollover.addEventListener("click", rolloverPendingTasks);
    els.btnToggleArchived.addEventListener("click", () => {
      showArchived = !showArchived;
      renderMetrics();
      renderDays();
    });
    els.btnAddDay.addEventListener("click", openDayModal);

    // Task modal bindings
    els.taskForm.addEventListener("submit", handleTaskFormSubmit);
    els.btnDeleteTask.addEventListener("click", handleDeleteTask);
    els.btnCloseTaskModal.addEventListener("click", () => els.taskModal.close());
    els.btnCancelTask.addEventListener("click", () => els.taskModal.close());

    // Day modal bindings
    els.dayForm.addEventListener("submit", handleDayFormSubmit);
    els.btnCloseDayModal.addEventListener("click", () => els.dayModal.close());
    els.btnCancelDay.addEventListener("click", () => els.dayModal.close());

    // Guide modal bindings
    els.btnCloseGuide.addEventListener("click", () => els.guideModal.close());
    els.btnDoneGuide.addEventListener("click", () => els.guideModal.close());
    els.btnCopyGuide.addEventListener("click", async () => {
      if (!cachedGuideText) return;
      try {
        await copyTextToClipboard(cachedGuideText);
        showToast("Guia para NotebookLM / IA copiado!", "success");
      } catch (error) {
        showToast(`Erro ao copiar guia: ${error.message}`, "error");
      }
    });
  }

  loadPreferences();
  bindEvents();
  loadInitialData();
  window.addEventListener("resize", resizeAllVisibleTextareas);
  window.addEventListener("focus", checkExternalDataChanges);
  window.setInterval(checkExternalDataChanges, EXTERNAL_POLL_MS);

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {
      // Ignore service worker registration failures in restricted environments
    });
  }
})();
