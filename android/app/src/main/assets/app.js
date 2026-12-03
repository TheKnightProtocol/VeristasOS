/* VeristasOS — Your AI Saathi Complete Application Logic */

let isSeniorMode = false;
let currentLanguage = "English";
let currentInboxData = [];
let activeInboxFilter = "ALL";
let userName = "User";
let lastBriefData = null;

function getCurrentDict() {
    const code = (typeof getLanguageCode === "function") ? getLanguageCode(currentLanguage) : "en";
    return (typeof TRANSLATIONS !== "undefined" && TRANSLATIONS[code]) ? TRANSLATIONS[code] : ((typeof TRANSLATIONS !== "undefined" && TRANSLATIONS["en"]) || {});
}

function formatLocalizedDate(dateStr, dict) {
    if (!dateStr) return "";
    let localized = String(dateStr);
    if (dict.date_today) {
        localized = localized.replace(/\bToday\b/gi, dict.date_today);
    }
    if (dict.date_yesterday) {
        localized = localized.replace(/\bYesterday\b/gi, dict.date_yesterday);
    }
    if (dict.date_days_ago) {
        localized = localized.replace(/\bDays Ago\b/gi, dict.date_days_ago);
        localized = localized.replace(/\bDay Ago\b/gi, dict.date_days_ago);
    }
    if (typeof localizeDigits === "function") {
        const code = (typeof getLanguageCode === "function") ? getLanguageCode(currentLanguage) : "en";
        localized = localizeDigits(localized, code);
    }
    return localized;
}

function getLocalizedBadge(decision, dict) {
    if (!decision) return "";
    const decUpper = String(decision).toUpperCase();
    if (decUpper.includes("BLOCK")) return dict.badge_block || "BLOCK";
    if (decUpper.includes("ASK")) return dict.badge_ask_user || "ASK USER";
    if (decUpper.includes("ALLOW")) return dict.badge_allow || "ALLOW";
    return decision;
}

function renderSeniorBanner() {
    const banner = document.getElementById("senior-banner-container");
    if (!banner) return;
    if (!isSeniorMode) {
        banner.style.display = "none";
        return;
    }
    const dict = getCurrentDict();
    banner.style.display = "block";
    banner.innerHTML = `
        <div class="senior-alert-banner">
            ${dict.senior_banner_title || "🔴 SENIOR CITIZEN SAFETY MODE ACTIVE"}<br>
            <span style="font-size: 13px; font-weight: normal; color: var(--text-primary);">
                ${dict.senior_banner_desc || "All financial requests, OTPs, and unknown links are automatically BLOCKED. Show any suspicious message to a family member."}
            </span>
        </div>
    `;
}

document.addEventListener("DOMContentLoaded", () => {
    initUserProfile();
    initNavigation();
    initThemeAndSidebar();
    initSignatureFluidBorder();
    loadDailyBrief();
    loadDashboardSummary();
    loadInboxData();
    checkGmailStatus();
    loadLinkHistory();
    loadDownloadHistory();
    loadDeviceMessages();
    checkMobileOnboarding();

    const savedLang = localStorage.getItem("veristasos_language") || "English";
    changeLanguage(savedLang, false);
    updateGeminiStatusBadge();

    // Initialize custom cyber select controls
    if (typeof syncDownloadSourceUI === "function") syncDownloadSourceUI("OUTER_SOURCE");
    if (typeof syncMsgAppUI === "function") syncMsgAppUI("SMS");
    if (typeof syncLinkAppUI === "function") syncLinkAppUI("WhatsApp");

    window.addEventListener("click", (e) => {
        const emailModal = document.getElementById("email-modal");
        const onboardingModal = document.getElementById("onboarding-modal");
        const historyModal = document.getElementById("chat-history-modal");
        const gmailModal = document.getElementById("modal-gmail-connect");
        const mobileSetupModal = document.getElementById("modal-mobile-setup");
        const langPickerModal = document.getElementById("modal-language-picker");
        const dlSourceModal = document.getElementById("modal-download-source-picker");
        const msgAppModal = document.getElementById("modal-msg-app-picker");
        const linkAppModal = document.getElementById("modal-link-app-picker");

        if (e.target === emailModal) closeEmailModal();
        if (e.target === onboardingModal) closeOnboardingModal();
        if (e.target === historyModal) closeChatHistoryModal();
        if (e.target === gmailModal) closeGmailModal();
        if (e.target === mobileSetupModal) closeMobileSetupModal();
        if (e.target === langPickerModal) closeLanguagePickerModal();
        if (e.target === dlSourceModal) closeDownloadSourceModal();
        if (e.target === msgAppModal) closeMsgAppModal();
        if (e.target === linkAppModal) closeLinkAppModal();
    });

    window.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            closeChatHistoryModal();
            closeEmailModal();
            closeGmailModal();
            closeMobileSetupModal();
            closeLanguagePickerModal();
            closeDownloadSourceModal();
            closeMsgAppModal();
            closeLinkAppModal();
        }
    });
});

// SYSTEM 1 + SYSTEM 2 HYBRID STATUS BADGE UPDATER
let cachedGeminiStatusData = {
    gemini_ai: { configured: true, model: "gemini-2.5-flash" },
    system1_laya: { available: true, device: "mps" }
};

function renderGeminiStatusBadge() {
    const badge = document.getElementById("gemini-status-badge");
    const text = document.getElementById("gemini-badge-text");
    if (!badge || !text) return;

    const data = cachedGeminiStatusData || {};
    const g = data.gemini_ai || {};
    const l = data.system1_laya || {};

    const layaReady = l && l.available;
    const geminiReady = g && g.configured;

    const dict = getCurrentDict();
    const code = (typeof getLanguageCode === "function") ? getLanguageCode(currentLanguage) : "en";

    let statusText = "";
    let tooltip = "";

    if (layaReady && geminiReady) {
        badge.style.borderColor = "var(--accent-cyan)";
        badge.style.color = "var(--accent-cyan)";
        badge.style.background = "rgba(0, 240, 255, 0.12)";
        const dev = (l.device || "mps").toUpperCase();
        const tmpl = dict.gemini_badge_active || "⚡ Laya ({dev}) + 🧠 Gemini 3-Flash";
        statusText = tmpl.replace("{dev}", dev);
        tooltip = "System 1 (Laya 30ms Reflex Gate) + System 2 (Gemini Dual-Key Reasoning) ACTIVE. Click to refresh.";
    } else if (geminiReady) {
        badge.style.borderColor = "var(--accent-cyan)";
        badge.style.color = "var(--accent-cyan)";
        badge.style.background = "rgba(0, 240, 255, 0.08)";
        statusText = dict.gemini_badge_gate || "⚡ Laya Gate + 🧠 Gemini";
        tooltip = "System 1 heuristic reflex gate + System 2 Gemini dual-key reasoning active. Click to refresh.";
    } else {
        badge.style.borderColor = "rgba(255, 255, 255, 0.15)";
        badge.style.color = "var(--text-muted)";
        badge.style.background = "transparent";
        statusText = dict.gemini_badge_unconfigured || "⚡ Laya Gate + Gemini: Set Keys";
        tooltip = "Add GEMINI_API_KEY_PRIMARY & SECONDARY in .env. Click to refresh.";
    }

    if (typeof localizeAcronyms === "function") {
        statusText = localizeAcronyms(statusText, code);
    }
    if (typeof localizeDigits === "function") {
        statusText = localizeDigits(statusText, code);
    }

    if (text) text.innerText = statusText;
    if (badge) badge.title = tooltip;
    const settingsText = document.getElementById("settings-gemini-badge-text");
    const settingsBadge = document.getElementById("settings-gemini-status-badge");
    if (settingsText) settingsText.innerText = statusText;
    if (settingsBadge) settingsBadge.title = tooltip;
}

async function updateGeminiStatusBadge() {
    try {
        const res = await fetch("/api/status");
        if (res.ok) {
            cachedGeminiStatusData = await res.json();
        }
    } catch (err) {
        console.warn("Hybrid status check failed:", err);
    }
    renderGeminiStatusBadge();
}

// ONBOARDING & USER PROFILE MANAGEMENT
function initUserProfile() {
    const savedName = localStorage.getItem("veristasos_user_name");
    if (!savedName || !savedName.trim()) {
        const modal = document.getElementById("onboarding-modal");
        if (modal) modal.style.display = "flex";
    } else {
        userName = savedName.trim();
        updateUserNameUI(userName);
    }
}

function submitOnboardingName() {
    const input = document.getElementById("onboarding-name-input");
    if (!input || !input.value.trim()) {
        showToast("Please enter your name to continue");
        return;
    }

    userName = input.value.trim();
    localStorage.setItem("veristasos_user_name", userName);

    closeOnboardingModal();
    showToast(`Welcome, ${userName}! Your AI Saathi is ready.`);
}

function closeOnboardingModal() {
    const modal = document.getElementById("onboarding-modal");
    if (modal) modal.style.display = "none";
    if (!userName || !userName.trim()) {
        userName = "User";
        localStorage.setItem("veristasos_user_name", "User");
        updateUserNameUI("User");
    } else {
        updateUserNameUI(userName);
    }
}

function saveProfileNameChanges() {
    const input = document.getElementById("profile-name-input");
    if (!input || !input.value.trim()) {
        showToast("Please enter a valid name");
        return;
    }

    userName = input.value.trim();
    localStorage.setItem("veristasos_user_name", userName);
    updateUserNameUI(userName);
    showToast(`✓ Display name updated to "${userName}"`);
}

function updateUserNameUI(name) {
    const code = (typeof getLanguageCode === "function") ? getLanguageCode(currentLanguage) : "en";
    const locName = (typeof getLocalizedUserName === "function") ? getLocalizedUserName(name, code) : name;
    const displayNameEl = document.getElementById("user-display-name");
    const profileInputEl = document.getElementById("profile-name-input");
    const drawerNameEl = document.getElementById("drawer-user-display-name");
    const drawerAvatarEl = document.getElementById("drawer-avatar-initial");

    if (displayNameEl) displayNameEl.innerText = locName;
    if (profileInputEl) profileInputEl.value = locName;
    if (drawerNameEl) drawerNameEl.innerText = locName;
    if (drawerAvatarEl) drawerAvatarEl.innerText = (locName && locName.trim().charAt(0).toUpperCase()) || "U";

    if (typeof applyI18n === "function") {
        applyI18n(currentLanguage);
    }
}

// NAVIGATION TAB SWITCHING
function initNavigation() {
    const navItems = document.querySelectorAll(".nav-item");
    navItems.forEach(item => {
        item.addEventListener("click", () => {
            const targetId = item.getAttribute("data-target");
            switchView(targetId);
        });
    });

    // Senior Mode Toggle
    const toggleSeniorBtn = document.getElementById("toggle-senior-mode");
    if (toggleSeniorBtn) {
        toggleSeniorBtn.addEventListener("click", toggleSeniorMode);
    }
}

function toggleSeniorMode() {
    isSeniorMode = !isSeniorMode;
    const dict = getCurrentDict();

    // Topbar Senior Mode Button
    const toggleSeniorBtn = document.getElementById("toggle-senior-mode");
    const textEl = document.getElementById("senior-mode-text");
    if (toggleSeniorBtn) {
        if (isSeniorMode) toggleSeniorBtn.classList.add("active");
        else toggleSeniorBtn.classList.remove("active");
    }
    if (textEl) {
        textEl.innerText = isSeniorMode ? (dict.senior_mode_on || "Senior Mode: ON 👴") : (dict.senior_mode_off || "Senior Mode: OFF");
    }

    // Settings Card Senior Mode Button
    const settingsSeniorBtn = document.getElementById("settings-senior-btn");
    const settingsSeniorText = document.getElementById("settings-senior-text");
    if (settingsSeniorBtn) {
        if (isSeniorMode) settingsSeniorBtn.classList.add("active");
        else settingsSeniorBtn.classList.remove("active");
    }
    if (settingsSeniorText) {
        settingsSeniorText.innerText = isSeniorMode ? (dict.senior_mode_on || "Senior Mode: ON 👴") : (dict.senior_mode_off || "Senior Mode: OFF");
    }

    // Drawer Senior Mode Button
    const drawerSeniorText = document.getElementById("drawer-senior-text");
    if (drawerSeniorText) {
        drawerSeniorText.innerText = isSeniorMode ? "Senior: ON 👴" : "Senior Mode";
    }

    // Family Dashboard Senior Button Sync
    const familySeniorBtn = document.getElementById("btn-family-senior-state");
    if (familySeniorBtn) {
        familySeniorBtn.innerText = isSeniorMode ? "👴 Senior Guard: Active (Tap to toggle)" : "👴 Senior Guard: Inactive (Tap to enable)";
    }

    renderSeniorBanner();
    if (isSeniorMode) {
        showToast(dict.senior_mode_enabled_toast || "👴 Senior Citizen Mode Enabled");
    } else {
        showToast(dict.senior_mode_disabled_toast || "Senior Mode Disabled");
    }
    loadDailyBrief();
}

function switchView(targetId) {
    if (targetId === "view-permissions") targetId = "view-settings";

    const navItems = document.querySelectorAll(".nav-item");
    navItems.forEach(n => {
        if (n.getAttribute("data-target") === targetId) {
            n.classList.add("active");
        } else {
            n.classList.remove("active");
        }
    });

    // Synchronize mobile bottom navigation dock items
    const bottomNavItems = document.querySelectorAll(".mobile-bottom-item");
    bottomNavItems.forEach(b => {
        if (b.getAttribute("data-target") === targetId) {
            b.classList.add("active");
        } else {
            b.classList.remove("active");
        }
    });

    // Auto-close mobile drawer upon selecting a tab
    if (typeof closeMobileSidebar === "function") {
        closeMobileSidebar();
    }

    document.querySelectorAll(".workspace-view").forEach(v => v.classList.remove("active"));
    const targetView = document.getElementById(targetId);
    if (targetView) {
        targetView.classList.add("active");
        targetView.scrollTop = 0;
    }
    window.scrollTo({ top: 0, behavior: "instant" });

    if (targetId === "view-device-messages") {
        if (typeof loadDeviceMessages === "function") {
            loadDeviceMessages();
        }
    } else if (targetId === "view-link-shield") {
        if (typeof loadLinkHistory === "function") {
            loadLinkHistory();
        }
    } else if (targetId === "view-downloads") {
        if (typeof loadDownloadHistory === "function") {
            loadDownloadHistory();
        }
    } else if (targetId === "view-home") {
        if (typeof loadDashboardSummary === "function") {
            loadDashboardSummary();
        }
    } else if (targetId === "view-deepfake") {
        if (typeof refreshDeepfakeStatus === "function") {
            refreshDeepfakeStatus();
        }
    }

    if (targetId === "view-saathi") {
        if (typeof prefetchChatHistory === "function") {
            prefetchChatHistory();
        }
        setTimeout(() => {
            const log = document.getElementById("chat-log");
            if (log) log.scrollTop = log.scrollHeight;
        }, 60);
    }

    const activeNav = document.querySelector(`.nav-item[data-target="${targetId}"]`);
    const titleEl = document.getElementById("current-view-title");
    const mobileViewEl = document.getElementById("mobile-view-name");
    if (titleEl) {
        if (targetId === "view-home") {
            const dict = (typeof TRANSLATIONS !== "undefined" && typeof getLanguageCode === "function" && TRANSLATIONS[getLanguageCode(currentLanguage)]) || {};
            titleEl.innerText = dict.good_afternoon || "Good afternoon 👋";
            if (mobileViewEl) mobileViewEl.innerText = "Dashboard";
        } else if (targetId === "view-settings") {
            titleEl.innerText = "Settings & Controls ⚙️";
            if (mobileViewEl) mobileViewEl.innerText = "Settings";
        } else if (activeNav) {
            const textSpan = activeNav.querySelector(".nav-text") || activeNav.querySelector("span:last-child");
            if (textSpan) {
                titleEl.innerText = textSpan.innerText;
                if (mobileViewEl) mobileViewEl.innerText = textSpan.innerText;
            }
        }
    }

    // Sync mobile bottom nav active state
    document.querySelectorAll(".mobile-nav-btn[data-target]").forEach(b => {
        if (b.getAttribute("data-target") === targetId) {
            b.classList.add("active");
        } else {
            b.classList.remove("active");
        }
    });

    // Close mobile sidebar if open
    closeMobileMenu();
}

// ========================================
// MOBILE NAVIGATION FUNCTIONS
// ========================================

/** Toggle the mobile sidebar drawer open/closed. */
function toggleMobileMenu() {
    const sidebar = document.getElementById("sidebar-container");
    const backdrop = document.getElementById("sidebar-backdrop");
    if (!sidebar) return;
    const isOpen = sidebar.classList.contains("mobile-open");
    if (isOpen) {
        closeMobileMenu();
    } else {
        sidebar.classList.add("mobile-open");
        if (backdrop) backdrop.classList.add("active");
        document.body.style.overflow = "hidden";
    }
}

/** Close the mobile sidebar drawer. */
function closeMobileMenu() {
    const sidebar = document.getElementById("sidebar-container");
    const backdrop = document.getElementById("sidebar-backdrop");
    if (sidebar) sidebar.classList.remove("mobile-open");
    if (backdrop) backdrop.classList.remove("active");
    document.body.style.overflow = "";
}

/**
 * Switch view from mobile bottom navigation bar button.
 * @param {HTMLElement} btnEl - The button element that was clicked
 * @param {string} targetId - The view ID to navigate to
 */
function switchViewMobile(btnEl, targetId) {
    // Switch main view
    switchView(targetId);

    // Update mobile bottom nav active state
    document.querySelectorAll(".mobile-nav-btn").forEach(b => b.classList.remove("active"));
    if (btnEl) btnEl.classList.add("active");

    // Close sidebar if open
    closeMobileMenu();

    // Scroll content area to top
    const view = document.getElementById(targetId);
    if (view) view.scrollTop = 0;
}

function toggleSeniorModeFromDrawer() {
    toggleSeniorMode();
}

// THEME & CURSOR-SENSITIVE SIDEBAR
function initThemeAndSidebar() {
    const savedTheme = localStorage.getItem("veristasos_theme") || "dark";
    document.documentElement.setAttribute("data-theme", savedTheme);
    updateThemeUI(savedTheme);

    const sidebar = document.getElementById("sidebar-container");
    if (sidebar) {
        let collapseTimer = null;

        // Cursor-sensitive left-corner auto-opener (desktop only):
        // Automatically smoothly expands when cursor touches the left edge/corner of viewport
        document.addEventListener("mousemove", (e) => {
            if (window.innerWidth <= 768) return;
            if (e.clientX <= 25) {
                if (collapseTimer) clearTimeout(collapseTimer);
                sidebar.classList.add("hover-expanded");
            } else if (e.clientX > 270) {
                if (!sidebar.matches(":hover")) {
                    if (collapseTimer) clearTimeout(collapseTimer);
                    collapseTimer = setTimeout(() => {
                        sidebar.classList.remove("hover-expanded");
                    }, 140);
                }
            }
        });

        sidebar.addEventListener("mouseenter", () => {
            if (window.innerWidth <= 768) return;
            if (collapseTimer) clearTimeout(collapseTimer);
            sidebar.classList.add("hover-expanded");
        });

        sidebar.addEventListener("mouseleave", () => {
            if (window.innerWidth <= 768) return;
            if (collapseTimer) clearTimeout(collapseTimer);
            collapseTimer = setTimeout(() => {
                sidebar.classList.remove("hover-expanded");
            }, 180);
        });
    }
}

// SIGNATURE FLUID BORDER ENGINE (Connects Topbar -> Sidebar -> Sweeps to Bottom-Left Corner)
function initSignatureFluidBorder() {
    const sidebar = document.getElementById("sidebar-container");
    const svg = document.getElementById("signature-fluid-border");
    const path = document.getElementById("fluid-border-path");
    const glow = document.getElementById("fluid-border-glow");
    if (!sidebar || !svg || !path || !glow) return;

    let currentY = null;
    let targetY = null;
    let currentBulge = 0;
    let targetBulge = 0;

    function getActiveOrHoveredTarget() {
        const hovered = sidebar.querySelector(".nav-item:hover");
        if (hovered) return hovered;
        if (sidebar.matches(":hover") || sidebar.classList.contains("hover-expanded")) {
            return sidebar.querySelector(".nav-item.active");
        }
        return null;
    }

    function renderLine() {
        const h = window.innerHeight;
        const w = window.innerWidth;
        svg.setAttribute("width", w);
        svg.setAttribute("height", h);

        const sRect = sidebar.getBoundingClientRect();
        const sidebarRight = sRect.right;
        const topbarH = 60;
        const r_corner = 28;

        const targetEl = getActiveOrHoveredTarget();
        if (targetEl) {
            const rect = targetEl.getBoundingClientRect();
            targetY = rect.top + rect.height / 2;
            targetBulge = 22; // Organic bulge around hovered button
            if (currentY === null) currentY = targetY;
        } else {
            targetBulge = 0;
        }

        if (currentY !== null && targetY !== null) {
            currentY += (targetY - currentY) * 0.16;
        }
        currentBulge += (targetBulge - currentBulge) * 0.16;

        // Measure where the nav items end
        const navItems = sidebar.querySelectorAll(".nav-item");
        let lastItemBottom = 520;
        if (navItems.length > 0) {
            const lastRect = navItems[navItems.length - 1].getBoundingClientRect();
            lastItemBottom = lastRect.bottom + 12;
        }

        const y_start = topbarH + r_corner;
        const y_end = Math.max(y_start + 40, Math.min(lastItemBottom, h - 130));
        const swoop_end_y = h - 35; // Lands right above the evaluation demo footer
        const swoop_end_x = 0;      // Reaches bottom-left corner (x=0)

        let d = "";

        // 1. Top horizontal segment along topbar boundary
        d += `M ${sidebarRight + 140},${topbarH} `;
        d += `L ${sidebarRight + r_corner},${topbarH} `;

        // 2. Rounded corner transitioning from topbar into vertical sidebar edge
        d += `A ${r_corner} ${r_corner} 0 0 1 ${sidebarRight},${y_start} `;

        // 3. Vertical spine with dynamic circular bulge when hovered
        if (currentBulge > 0.3 && currentY !== null && currentY >= y_start && currentY <= y_end) {
            const safeBulge = Math.max(currentBulge, 0.5);
            const apexX = sidebarRight + currentBulge;
            const y1 = Math.max(10, currentY - y_start);
            const y2 = Math.max(10, y_end - currentY);
            const R1 = (y1 * y1 + safeBulge * safeBulge) / (2 * safeBulge);
            const R2 = (y2 * y2 + safeBulge * safeBulge) / (2 * safeBulge);

            d += `A ${R1.toFixed(1)} ${R1.toFixed(1)} 0 0 1 ${apexX.toFixed(1)},${currentY.toFixed(1)} `;
            d += `A ${R2.toFixed(1)} ${R2.toFixed(1)} 0 0 1 ${sidebarRight},${y_end} `;
        } else {
            d += `L ${sidebarRight},${y_end} `;
        }

        // 4. Smooth sweeping S-curve down to bottom-left corner
        const deltaY = swoop_end_y - y_end;
        const cp1Y = y_end + deltaY * 0.45;
        const cp2Y = swoop_end_y - deltaY * 0.20;
        const cp2X = sidebarRight * 0.15;
        d += `C ${sidebarRight},${cp1Y.toFixed(1)} ${cp2X.toFixed(1)},${cp2Y.toFixed(1)} ${swoop_end_x},${swoop_end_y} `;

        path.setAttribute("d", d);
        glow.setAttribute("d", d);

        if (targetBulge > 0) {
            path.style.stroke = "rgba(0, 240, 255, 0.75)";
            glow.style.opacity = Math.min(1, 0.65 + (currentBulge / 22) * 0.35).toFixed(2);
        } else {
            path.style.stroke = "rgba(0, 240, 255, 0.45)";
            glow.style.opacity = "0.55";
            if (targetBulge === 0 && Math.abs(currentBulge) < 0.1) {
                currentY = null;
            }
        }

        requestAnimationFrame(renderLine);
    }

    renderLine();
    window.addEventListener("resize", () => {
        const h = window.innerHeight;
        const w = window.innerWidth;
        svg.setAttribute("width", w);
        svg.setAttribute("height", h);
    });
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute("data-theme") || "dark";
    const newTheme = currentTheme === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", newTheme);
    localStorage.setItem("veristasos_theme", newTheme);
    updateThemeUI(newTheme);
    showToast(`Switched to ${newTheme.toUpperCase()} Mode`);
}

function updateThemeUI(theme) {
    const iconEl = document.getElementById("theme-icon");
    const textEl = document.getElementById("theme-text");
    const settingsIconEl = document.getElementById("settings-theme-icon");
    const settingsTextEl = document.getElementById("settings-theme-text");
    const dict = getCurrentDict();
    const isDark = theme === "dark";
    if (iconEl) iconEl.innerText = isDark ? "🌙" : "☀️";
    if (textEl) textEl.innerText = isDark ? (dict.theme_dark || "Dark") : (dict.theme_light || "Light");
    if (settingsIconEl) settingsIconEl.innerText = isDark ? "🌙" : "☀️";
    if (settingsTextEl) settingsTextEl.innerText = isDark ? (dict.theme_dark || "Dark Mode") : (dict.theme_light || "Light Mode");
}

function changeLanguage(lang, showToastNotification = true) {
    currentLanguage = lang;
    const selectEl = document.getElementById("select-language");
    if (selectEl) selectEl.value = lang;
    const settingsSelectEl = document.getElementById("settings-select-language");
    if (settingsSelectEl) settingsSelectEl.value = lang;

    // Update custom language selector card in settings
    const currentNameEl = document.getElementById("settings-current-lang-name");
    const currentSubEl = document.getElementById("settings-current-lang-sub");
    const foundLang = typeof AVAILABLE_LANGUAGES !== "undefined" && AVAILABLE_LANGUAGES.find(l => l.name === lang);
    if (currentNameEl) {
        currentNameEl.innerText = foundLang ? `${foundLang.native} (${foundLang.name})` : lang;
    }
    if (currentSubEl) {
        currentSubEl.innerText = `${lang} Active • Tap to change`;
    }

    // Update active quick pills
    document.querySelectorAll(".lang-pill").forEach(p => {
        if (p.getAttribute("data-lang") === lang) {
            p.classList.add("active");
        } else {
            p.classList.remove("active");
        }
    });

    if (typeof renderLanguagePickerList === "function") {
        renderLanguagePickerList("");
    }

    if (typeof applyI18n === "function") {
        applyI18n(lang);
    }
    const dict = getCurrentDict();
    const code = (typeof getLanguageCode === "function") ? getLanguageCode(currentLanguage) : "en";

    const curTheme = document.documentElement.getAttribute("data-theme") || "dark";
    updateThemeUI(curTheme);

    const seniorTextEl = document.getElementById("senior-mode-text");
    if (seniorTextEl) {
        seniorTextEl.innerText = isSeniorMode ? (dict.senior_mode_on || "Senior Mode: ON 👴") : (dict.senior_mode_off || "Senior Mode: OFF");
    }

    renderSeniorBanner();
    renderGeminiStatusBadge();

    if (currentInboxData && currentInboxData.length) {
        renderInboxCards(filterInboxItems(currentInboxData, activeInboxFilter));
    }

    if (lastBriefData) {
        renderHomeCardLists(lastBriefData.red_actions, lastBriefData.yellow_reviews);
        const redEl = document.getElementById("stat-red-count");
        const yellowEl = document.getElementById("stat-yellow-count");
        const greenEl = document.getElementById("stat-green-count");
        if (redEl) redEl.innerText = (typeof localizeDigits === "function") ? localizeDigits(redEl.getAttribute("data-raw-num") || "0", code) : (redEl.getAttribute("data-raw-num") || "0");
        if (yellowEl) yellowEl.innerText = (typeof localizeDigits === "function") ? localizeDigits(yellowEl.getAttribute("data-raw-num") || "0", code) : (yellowEl.getAttribute("data-raw-num") || "0");
        if (greenEl) greenEl.innerText = (typeof localizeDigits === "function") ? localizeDigits(greenEl.getAttribute("data-raw-num") || "0", code) : (greenEl.getAttribute("data-raw-num") || "0");
    }

    const activeNav = document.querySelector(".nav-item.active");
    if (activeNav) {
        const targetId = activeNav.getAttribute("data-target");
        const titleEl = document.getElementById("current-view-title");
        if (titleEl) {
            if (targetId === "view-home") {
                titleEl.innerText = dict.good_afternoon || "Good afternoon 👋";
            } else {
                const textSpan = activeNav.querySelector(".nav-text") || activeNav.querySelector("span:last-child");
                if (textSpan) titleEl.innerText = textSpan.innerText;
            }
        }
    }

    if (showToastNotification) {
        const prefix = dict.toast_lang_set || "Language set to";
        showToast(`${prefix} ${lang}`);
    }
}

// DAILY BRIEF DATA
async function loadDailyBrief() {
    try {
        const mode = isSeniorMode ? "Senior" : "Adult";
        const res = await fetch(`/api/saathi/brief?user_mode=${mode}`);
        const data = await res.json();

        if (data.status === "success" && data.brief) {
            const brief = data.brief;
            lastBriefData = brief;
            const redEl = document.getElementById("stat-red-count");
            const yellowEl = document.getElementById("stat-yellow-count");
            const greenEl = document.getElementById("stat-green-count");

            const redVal = String(brief.actions_needed_count || 0);
            const yellowVal = String(brief.reviews_needed_count || 0);
            const greenVal = String(brief.handled_count || 0);
            const code = (typeof getLanguageCode === "function") ? getLanguageCode(currentLanguage) : "en";

            if (redEl) {
                redEl.setAttribute("data-raw-num", redVal);
                redEl.innerText = (typeof localizeDigits === "function") ? localizeDigits(redVal, code) : redVal;
            }
            if (yellowEl) {
                yellowEl.setAttribute("data-raw-num", yellowVal);
                yellowEl.innerText = (typeof localizeDigits === "function") ? localizeDigits(yellowVal, code) : yellowVal;
            }
            if (greenEl) {
                greenEl.setAttribute("data-raw-num", greenVal);
                greenEl.innerText = (typeof localizeDigits === "function") ? localizeDigits(greenVal, code) : greenVal;
            }

            renderHomeCardLists(brief.red_actions, brief.yellow_reviews);
        }
    } catch (err) {
        console.warn("Daily brief fetch failed:", err);
    }
}

function renderHomeCardLists(redList, yellowList) {
    const redContainer = document.getElementById("home-red-list");
    const yellowContainer = document.getElementById("home-yellow-list");
    const dict = getCurrentDict();
    const code = (typeof getLanguageCode === "function") ? getLanguageCode(currentLanguage) : "en";

    if (redContainer) {
        if (!redList || redList.length === 0) {
            redContainer.innerHTML = `<div style="color: var(--text-muted); font-size: 13px;" data-i18n="no_threats_blocked">${dict.no_threats_blocked || "No critical threats blocked today."}</div>`;
        } else {
            redContainer.innerHTML = redList.map(item => {
                const title = (typeof translateDynamicText === "function") ? translateDynamicText(item.title, code) : item.title;
                const sender = (typeof translateDynamicText === "function") ? translateDynamicText(item.sender, code) : item.sender;
                const reason = (typeof translateDynamicText === "function") ? translateDynamicText(item.reason, code) : (item.reason || '');
                return `
                <div class="inbox-card risk-high" onclick="switchView('view-mail-shield')">
                    <div>
                        <div style="font-weight: 700;">${escapeHtml(title)}</div>
                        <div style="font-size: 12px; color: var(--text-secondary);">${dict.lbl_from || "From:"} ${escapeHtml(sender)}</div>
                        <div style="font-size: 12px; color: var(--accent-rose); margin-top: 4px;">${dict.lbl_reason || "Reason:"} ${escapeHtml(reason)}</div>
                    </div>
                    <span class="badge critical">${dict.badge_block || "BLOCKED"}</span>
                </div>
            `;
            }).join('');
        }
    }

    if (yellowContainer) {
        if (!yellowList || yellowList.length === 0) {
            yellowContainer.innerHTML = `<div style="color: var(--text-muted); font-size: 13px;" data-i18n="no_pending_reviews">${dict.no_pending_reviews || "No pending reviews."}</div>`;
        } else {
            yellowContainer.innerHTML = yellowList.map(item => {
                const title = (typeof translateDynamicText === "function") ? translateDynamicText(item.title, code) : item.title;
                const sender = (typeof translateDynamicText === "function") ? translateDynamicText(item.sender, code) : item.sender;
                const reason = (typeof translateDynamicText === "function") ? translateDynamicText(item.reason, code) : (item.reason || '');
                return `
                <div class="inbox-card risk-caution" onclick="switchView('view-mail-shield')">
                    <div>
                        <div style="font-weight: 700;">${escapeHtml(title)}</div>
                        <div style="font-size: 12px; color: var(--text-secondary);">${dict.lbl_from || "From:"} ${escapeHtml(sender)}</div>
                        ${reason ? `<div style="font-size: 12px; color: var(--accent-amber); margin-top: 4px;">${dict.lbl_reason || "Reason:"} ${escapeHtml(reason)}</div>` : ''}
                    </div>
                    <span class="badge caution">${dict.badge_ask_user || "ASK USER"}</span>
                </div>
            `;
            }).join('');
        }
    }
}

// ============================================================
// MOBILE SECURITY DASHBOARD & TELEMETRY
// ============================================================
async function loadDashboardSummary() {
    try {
        const res = await fetch("/api/device/dashboard_summary");
        const data = await res.json();
        if (data.status !== "success") return;

        // 1. Safety Score
        const scoreBox = document.querySelector(".safety-score-num");
        const drawerScore = document.getElementById("drawer-user-score-val");
        if (scoreBox && data.stats) {
            const score = data.stats.protection_score || 87;
            scoreBox.setAttribute("data-raw-num", `${score} / 100`);
            scoreBox.innerText = `${score} / 100`;
            const scoreColor = score >= 80 ? "var(--accent-green)" : (score >= 50 ? "var(--accent-amber)" : "var(--accent-rose)");
            scoreBox.style.color = scoreColor;
            if (drawerScore) {
                drawerScore.innerText = `${score} / 100`;
                drawerScore.style.color = scoreColor;
            }
        }

        // 2. 4 Stat Cards
        const msgStat = document.getElementById("stat-home-messages");
        const msgThreats = document.getElementById("stat-home-msg-threats");
        const msgSafe = document.getElementById("stat-home-msg-safe");
        if (msgStat && data.stats?.messages) {
            msgStat.innerText = `${data.stats.messages.total} Total`;
            if (msgThreats) msgThreats.innerText = `${data.stats.messages.insecure} Threats`;
            if (msgSafe) msgSafe.innerText = `${data.stats.messages.secure} Safe`;
        }

        const linkStat = document.getElementById("stat-home-links");
        const linksRed = document.getElementById("stat-home-links-red");
        const linksYellow = document.getElementById("stat-home-links-yellow");
        const linksGreen = document.getElementById("stat-home-links-green");
        if (linkStat && data.stats?.links) {
            linkStat.innerText = `${data.stats.links.total} Audited`;
            if (linksRed) linksRed.innerText = `${data.stats.links.red} Red`;
            if (linksYellow) linksYellow.innerText = `${data.stats.links.yellow} Yellow`;
            if (linksGreen) linksGreen.innerText = `${data.stats.links.green} Green`;
        }

        const dlStat = document.getElementById("stat-home-downloads");
        const dlBlocked = document.getElementById("stat-home-dl-blocked");
        const dlFree = document.getElementById("stat-home-dl-free");
        if (dlStat && data.stats?.downloads) {
            dlStat.innerText = `${data.stats.downloads.total} Inspected`;
            if (dlBlocked) dlBlocked.innerText = `${data.stats.downloads.blocked} Blocked`;
            if (dlFree) dlFree.innerText = `${data.stats.downloads.free_to_download} Allowed`;
        }

        const gmailVal = document.getElementById("stat-home-gmail-val");
        const gmailSub = document.getElementById("stat-home-gmail-status");
        if (gmailVal && data.gmail_status) {
            if (data.gmail_status.is_connected) {
                gmailVal.innerText = "Protected";
                if (gmailSub) {
                    gmailSub.innerText = `🟢 ${data.gmail_status.connected_email}`;
                    gmailSub.style.color = "var(--accent-green)";
                }
            } else {
                gmailVal.innerText = "Mail Shield";
                if (gmailSub) {
                    gmailSub.innerText = "Ready to Connect";
                    gmailSub.style.color = "var(--accent-cyan)";
                }
            }
        }

        // 3. Render Live Activity Feeds
        renderHomeMessagesFeed(data.recent_messages || []);
        renderHomeLinksFeed(data.recent_links || []);
        renderHomeDownloadsFeed(data.recent_downloads || []);

    } catch (err) {
        console.warn("Failed to load dashboard summary:", err);
    }
}

function renderHomeMessagesFeed(messages) {
    const container = document.getElementById("home-live-messages-feed");
    if (!container) return;
    if (!messages || messages.length === 0) {
        container.innerHTML = `<div style="color: var(--text-muted); font-size: 13px; padding: 12px; text-align: center;">No mobile messages scanned yet.</div>`;
        return;
    }
    container.innerHTML = messages.slice(0, 4).map(msg => {
        const isThreat = msg.security_status === "INSECURE";
        const badgeColor = isThreat ? "var(--accent-rose)" : "var(--accent-green)";
        const badgeBg = isThreat ? "rgba(239, 68, 68, 0.15)" : "rgba(16, 185, 129, 0.15)";
        const badgeText = isThreat ? "🚨 BLOCKED FRAUD" : "🟢 VERIFIED SAFE";
        const borderStyle = isThreat ? "1px solid rgba(239, 68, 68, 0.35)" : "1px solid var(--border-color)";
        return `
            <div style="background: var(--bg-subtle); border: ${borderStyle}; border-radius: var(--radius-md); padding: 12px; cursor: pointer; transition: transform 0.15s ease;"
                 onclick="switchView('view-device-messages')">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                    <div style="font-weight: 700; font-size: 13px; display: flex; align-items: center; gap: 6px;">
                        <span>${isThreat ? '⚠️' : '📱'}</span>
                        <span style="color: var(--text-primary);">${escapeHtml(msg.sender || 'SMS')}</span>
                        <span style="font-size: 10.5px; background: var(--bg-card); padding: 2px 6px; border-radius: 4px; color: var(--text-muted);">${escapeHtml(msg.app || 'SMS')}</span>
                    </div>
                    <span class="badge" style="background: ${badgeBg}; color: ${badgeColor}; font-size: 10px; font-weight: 700; padding: 2px 8px; border-radius: 6px;">
                        ${badgeText}
                    </span>
                </div>
                <div style="font-size: 12px; color: var(--text-secondary); margin-bottom: 6px; line-height: 1.4;">
                    ${escapeHtml(msg.body ? (msg.body.length > 110 ? msg.body.substring(0, 110) + '...' : msg.body) : '')}
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; font-size: 11px;">
                    <span style="color: ${isThreat ? 'var(--accent-rose)' : 'var(--accent-cyan)'}; font-weight: 600;">
                        ${escapeHtml(msg.threat_category || 'General SMS')}
                    </span>
                    <span style="color: var(--text-muted);">${formatHistoryTimestamp(msg.timestamp)}</span>
                </div>
            </div>
        `;
    }).join('');
}

function renderHomeLinksFeed(links) {
    const container = document.getElementById("home-live-links-feed");
    if (!container) return;
    if (!links || links.length === 0) {
        container.innerHTML = `<div style="color: var(--text-muted); font-size: 13px; padding: 12px; text-align: center;">No links audited yet.</div>`;
        return;
    }
    container.innerHTML = links.slice(0, 4).map(link => {
        const risk = (link.risk_level || 'GREEN').toUpperCase();
        let badgeColor = "var(--accent-green)";
        let badgeBg = "rgba(16, 185, 129, 0.15)";
        if (risk === "RED") {
            badgeColor = "var(--accent-rose)";
            badgeBg = "rgba(239, 68, 68, 0.15)";
        } else if (risk === "YELLOW") {
            badgeColor = "var(--accent-amber)";
            badgeBg = "rgba(245, 158, 11, 0.15)";
        }
        return `
            <div style="background: var(--bg-subtle); border: 1px solid var(--border-color); border-radius: var(--radius-md); padding: 12px; cursor: pointer;"
                 onclick="switchView('view-link-shield')">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                    <div style="font-weight: 700; font-size: 12.5px; display: flex; align-items: center; gap: 6px;">
                        <span>🔗</span>
                        <span style="color: var(--accent-cyan);">${escapeHtml(link.domain || 'domain')}</span>
                        <span style="font-size: 10px; background: var(--bg-card); padding: 2px 6px; border-radius: 4px; color: var(--text-muted);">${escapeHtml(link.source_app || 'App')}</span>
                    </div>
                    <span class="badge" style="background: ${badgeBg}; color: ${badgeColor}; font-size: 10px; font-weight: 700; padding: 2px 8px; border-radius: 6px;">
                        ${risk}
                    </span>
                </div>
                <div style="font-size: 11.5px; color: var(--text-secondary); word-break: break-all; margin-bottom: 4px;">
                    ${escapeHtml(link.url ? (link.url.length > 60 ? link.url.substring(0, 60) + '...' : link.url) : '')}
                </div>
                <div style="display: flex; justify-content: space-between; font-size: 10.5px; color: var(--text-muted);">
                    <span>${escapeHtml(link.verdict || '')}</span>
                    <span>${formatHistoryTimestamp(link.timestamp)}</span>
                </div>
            </div>
        `;
    }).join('');
}

function renderHomeDownloadsFeed(downloads) {
    const container = document.getElementById("home-live-downloads-feed");
    if (!container) return;
    if (!downloads || downloads.length === 0) {
        container.innerHTML = `<div style="color: var(--text-muted); font-size: 13px; padding: 12px; text-align: center;">No downloads inspected yet.</div>`;
        return;
    }
    container.innerHTML = downloads.slice(0, 3).map(dl => {
        const isFree = dl.is_free_to_download !== false;
        const badgeColor = isFree ? "var(--accent-green)" : "var(--accent-rose)";
        const badgeBg = isFree ? "rgba(16, 185, 129, 0.15)" : "rgba(239, 68, 68, 0.15)";
        const badgeText = isFree ? "FREE TO DOWNLOAD" : "⚠️ BLOCKED";
        return `
            <div style="background: var(--bg-subtle); border: 1px solid var(--border-color); border-radius: var(--radius-md); padding: 12px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; cursor: pointer;"
                 onclick="switchView('view-downloads')">
                <div>
                    <div style="font-weight: 700; font-size: 13px; display: flex; align-items: center; gap: 6px;">
                        <span>📦</span>
                        <span style="color: var(--text-primary);">${escapeHtml(dl.file_name || 'file')}</span>
                        <span style="font-size: 10.5px; background: var(--bg-card); padding: 2px 6px; border-radius: 4px; color: var(--text-muted);">(${escapeHtml(dl.source_type || 'OUTER_SOURCE')})</span>
                    </div>
                    <div style="font-size: 11.5px; color: var(--text-secondary); margin-top: 3px;">
                        ${escapeHtml(dl.verdict || dl.recommendation || '')}
                    </div>
                </div>
                <div style="display: flex; align-items: center; gap: 10px;">
                    <span class="badge" style="background: ${badgeBg}; color: ${badgeColor}; font-size: 10px; font-weight: 700; padding: 2px 8px; border-radius: 6px;">
                        ${badgeText}
                    </span>
                    <span style="font-size: 11px; color: var(--text-muted);">${formatHistoryTimestamp(dl.timestamp)}</span>
                </div>
            </div>
        `;
    }).join('');
}

function refreshDashboardLive() {
    loadDashboardSummary();
    loadDeviceMessages();
    loadLinkHistory();
    loadDownloadHistory();
    checkGmailStatus();
    showToast("✓ Live Mobile Telemetry Synced!");
}

// MAIL SHIELD & INBOX
async function loadInboxData() {
    try {
        const mode = isSeniorMode ? "Senior" : "Adult";
        const res = await fetch(`/api/email/inbox?user_mode=${mode}`);
        const data = await res.json();

        if (data.status === "success" && data.inbox) {
            currentInboxData = data.inbox;
            renderInboxCards(filterInboxItems(data.inbox, activeInboxFilter));
        }
    } catch (err) {
        console.warn("Inbox fetch failed:", err);
    }
}

function refreshInbox() {
    loadInboxData();
    showToast("Inbox refreshed");
}

function filterInboxCategory(cat) {
    activeInboxFilter = cat;
    renderInboxCards(filterInboxItems(currentInboxData, cat));
}

function filterInboxItems(inbox, cat) {
    if (cat === "ALL") return inbox;
    return inbox.filter(item => {
        const decision = item.computed_decision || "ALLOW";
        const risk = item.computed_risk || "LOW";
        if (cat === "HIGH") return decision === "BLOCK" || risk === "CRITICAL" || risk === "HIGH";
        if (cat === "CAUTION") return decision === "ASK_USER" || risk === "CAUTION";
        if (cat === "LOW") return decision === "ALLOW" && risk === "LOW";
        return true;
    });
}

function renderInboxCards(inbox) {
    const container = document.getElementById("inbox-cards-list");
    if (!container) return;
    const dict = getCurrentDict();
    const code = (typeof getLanguageCode === "function") ? getLanguageCode(currentLanguage) : "en";

    if (!inbox || inbox.length === 0) {
        container.innerHTML = `<div style="color: var(--text-muted); padding: 20px;">${dict.no_messages_found || "No messages found in this category."}</div>`;
        return;
    }

    container.innerHTML = inbox.map(item => {
        const evalRes = item.firewall_evaluation || {};
        const decision = evalRes.decision || item.computed_decision || "ALLOW";
        const risk = evalRes.risk_level || item.computed_risk || "LOW";

        let riskClass = "risk-low";
        let badgeClass = "low";
        if (decision === "BLOCK" || risk === "CRITICAL" || risk === "HIGH") {
            riskClass = "risk-high";
            badgeClass = "critical";
        } else if (decision === "ASK_USER" || risk === "CAUTION") {
            riskClass = "risk-caution";
            badgeClass = "caution";
        }

        const localizedBadge = getLocalizedBadge(decision, dict);
        const localizedDate = formatLocalizedDate(item.date, dict);
        const localizedSubject = (typeof translateDynamicText === "function") ? translateDynamicText(item.subject, code) : item.subject;
        const localizedSenderName = (typeof translateDynamicText === "function") ? translateDynamicText(item.sender_name, code) : item.sender_name;
        const localizedBody = (typeof translateDynamicText === "function") ? translateDynamicText(item.body, code) : item.body;

        return `
            <div class="inbox-card ${riskClass}" onclick="openEmailModal('${item.id}')">
                <div style="flex: 1; padding-right: 16px;">
                    <div style="display: flex; gap: 8px; align-items: center; margin-bottom: 4px;">
                        <span class="badge ${badgeClass}">${escapeHtml(localizedBadge)}</span>
                        <span style="font-size: 12px; font-weight: 600; color: var(--text-muted);">${escapeHtml(localizedDate)}</span>
                    </div>
                    <div style="font-weight: 700; font-size: 15px; margin-bottom: 4px;">${escapeHtml(localizedSubject)}</div>
                    <div style="font-size: 12px; color: var(--text-secondary); margin-bottom: 6px;">${dict.lbl_from || "From:"} ${escapeHtml(localizedSenderName)} (${escapeHtml(item.sender)})</div>
                    <div style="font-size: 13px; color: var(--text-muted); text-overflow: ellipsis; overflow: hidden; white-space: nowrap;">${escapeHtml(localizedBody)}</div>
                </div>
                <div style="font-size: 12px; color: var(--accent-cyan); font-weight: 600;">${dict.btn_view_details || "View Details →"}</div>
            </div>
        `;
    }).join('');
}

function openEmailModal(emailId) {
    const item = currentInboxData.find(e => e.id === emailId);
    if (!item) return;
    const dict = getCurrentDict();
    const code = (typeof getLanguageCode === "function") ? getLanguageCode(currentLanguage) : "en";

    const modal = document.getElementById("email-modal");
    const subjectEl = document.getElementById("modal-email-subject");
    const bodyEl = document.getElementById("modal-email-body");
    const evalEl = document.getElementById("modal-email-firewall");

    const rawSub = item.subject || dict.email_modal_default_title || "Email Details";
    const localizedSubject = (typeof translateDynamicText === "function") ? translateDynamicText(rawSub, code) : rawSub;
    if (subjectEl) subjectEl.innerText = localizedSubject;
    const localizedDate = formatLocalizedDate(item.date, dict);
    const localizedSenderName = (typeof translateDynamicText === "function") ? translateDynamicText(item.sender_name, code) : item.sender_name;
    const localizedBody = (typeof translateDynamicText === "function") ? translateDynamicText(item.body, code) : item.body;

    if (bodyEl) {
        bodyEl.innerHTML = `
            <strong>${dict.lbl_from || "From:"}</strong> ${escapeHtml(localizedSenderName)} &lt;${escapeHtml(item.sender)}&gt;<br>
            <strong>${dict.lbl_date || "Date:"}</strong> ${escapeHtml(localizedDate)}<br><br>
            ${escapeHtml(localizedBody).replace(/\n/g, '<br>')}
        `;
    }

    const evalRes = item.firewall_evaluation || {};
    const decision = evalRes.decision || item.computed_decision || "ALLOW";
    const localizedDecision = getLocalizedBadge(decision, dict);
    const riskLevel = evalRes.risk_level || item.computed_risk || "LOW";
    const whyList = (evalRes.why || []).map(w => (typeof translateDynamicText === "function") ? translateDynamicText(w, code) : w);
    const recAction = (typeof translateDynamicText === "function") ? translateDynamicText(evalRes.recommended_action || "Safe to proceed", code) : (evalRes.recommended_action || "Safe to proceed");

    if (evalEl) {
        evalEl.innerHTML = `
            <div style="background: var(--bg-subtle); padding: 16px; border-radius: var(--radius-md); border: 1px solid var(--border-color);">
                <div style="display: flex; gap: 10px; align-items: center; margin-bottom: 8px;">
                    <span class="badge ${decision === 'BLOCK' ? 'critical' : decision === 'ASK_USER' ? 'caution' : 'low'}">
                        ${dict.lbl_firewall_decision || 'FIREWALL DECISION:'} ${escapeHtml(localizedDecision)}
                    </span>
                    <span style="font-weight: 600; font-size: 13px;">${dict.lbl_risk || 'Risk:'} ${escapeHtml(riskLevel)}</span>
                </div>
                ${whyList.length ? `<div style="font-size: 13px; color: var(--text-secondary); margin-bottom: 6px;"><strong>${dict.lbl_why || 'WHY:'}</strong> ${escapeHtml(whyList.join(' • '))}</div>` : ''}
                <div style="font-size: 12px; color: var(--accent-cyan);">${dict.lbl_recommended_action || 'Recommended Action:'} ${escapeHtml(recAction)}</div>
            </div>
        `;
    }

    if (modal) modal.style.display = "flex";
}

function closeEmailModal() {
    const modal = document.getElementById("email-modal");
    if (modal) modal.style.display = "none";
}

// TRUST LENS ANALYZER
async function runTrustLensAnalysis() {
    const input = document.getElementById("trust-lens-input");
    const container = document.getElementById("trust-lens-output-container");
    const btn = document.getElementById("btn-analyze-lens");

    if (!input || !container) return;
    const text = input.value.trim();
    if (!text) {
        container.innerHTML = `<div style="color: var(--accent-rose);">Please enter text content to evaluate.</div>`;
        return;
    }

    if (btn) { btn.innerText = "Analyzing..."; btn.disabled = true; }

    try {
        const mode = isSeniorMode ? "Senior" : "Adult";
        const res = await fetch("/api/verify", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: text })
        });
        const data = await res.json();

        if (data.trust_lens) {
            const tl = data.trust_lens;
            const highlighted = data.highlighted_text || (data.verification && data.verification.highlighted_text);
            const dict = getCurrentDict();

            container.innerHTML = `
                <div class="card-panel">
                    <div style="display: flex; gap: 12px; align-items: center; margin-bottom: 14px;">
                        <span class="badge ${tl.verdict_badge === 'CRITICAL WARNING' || tl.verdict_badge === 'SUSPICIOUS' ? 'critical' : 'low'}">
                            ${escapeHtml(tl.verdict_badge)}
                        </span>
                        <span style="font-size: 14px; font-weight: 700;">${dict.lbl_score || 'Score:'} ${tl.risk_score} / 100</span>
                    </div>

                    <div style="margin-bottom: 14px; line-height: 1.6;">
                        <strong>${dict.lbl_why || 'WHY?'}</strong>
                        <ul style="padding-left: 20px; color: var(--text-secondary); margin-top: 4px;">
                            ${tl.why_reasons ? tl.why_reasons.map(w => `<li>${escapeHtml(w)}</li>`).join('') : `<li>${dict.lbl_clean_evaluation || 'Clean evaluation'}</li>`}
                        </ul>
                    </div>

                    <div style="margin-bottom: 14px; background: rgba(0,240,255,0.08); padding: 12px; border-radius: 8px; font-weight: 600; color: var(--accent-cyan);">
                        💡 ${dict.lbl_recommended_action || 'Recommended Action:'} ${escapeHtml(tl.actionable_recommendation)}
                    </div>

                    ${highlighted ? `
                        <div style="font-size: 12px; font-weight: 700; margin-bottom: 4px;">${dict.lbl_sensational_words || 'Highlighted Sensational Words:'}</div>
                        <div style="background: var(--bg-subtle); padding: 12px; border-radius: 6px; font-size: 13px; line-height: 1.5;">
                            ${highlighted}
                        </div>
                    ` : ''}
                </div>
            `;
            showToast("✓ Trust Lens Analysis Complete");
        }
    } catch (err) {
        container.innerHTML = `<div style="color: var(--accent-rose);">Evaluation failed. Please try again.</div>`;
    } finally {
        if (btn) { btn.innerText = "Analyze"; btn.disabled = false; }
    }
}

// BHARAT SCAM SHIELD SCANNER
async function runScamShieldScan() {
    const input = document.getElementById("scam-shield-input");
    const container = document.getElementById("scam-shield-output");
    const btn = document.getElementById("btn-scan-scam");

    if (!input || !container) return;
    const text = input.value.trim();
    if (!text) return;

    if (btn) { btn.innerText = "Analyzing..."; btn.disabled = true; }

    try {
        const mode = isSeniorMode ? "Senior" : "Adult";
        const res = await fetch("/api/trust/firewall", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action_name: "check_message", content: text, user_mode: mode })
        });
        const data = await res.json();

        if (data.status === "success" && data.evaluation) {
            const evalRes = data.evaluation;
            const dna = evalRes.scam_dna || {};
            const scores = dna.scam_dna_scores || {};
            const dict = getCurrentDict();
            const localizedBadge = getLocalizedBadge(evalRes.decision, dict);

            container.innerHTML = `
                <div class="card-panel">
                    <div style="display: flex; gap: 10px; align-items: center; margin-bottom: 12px;">
                        <span class="badge ${evalRes.decision === 'BLOCK' ? 'critical' : 'low'}">${escapeHtml(localizedBadge)}</span>
                        <span style="font-weight: 700;">${dict.lbl_pattern || 'Pattern:'} ${escapeHtml(dna.top_attack_vector || 'General Message')}</span>
                    </div>

                    <div style="margin-bottom: 16px;">
                        <div style="font-size: 13px; font-weight: 700; margin-bottom: 8px;">${dict.lbl_scam_dna || 'SCAM DNA PROFILE:'}</div>
                        ${Object.entries(scores).map(([k, v]) => `
                            <div style="margin-bottom: 8px;">
                                <div style="display: flex; justify-content: space-between; font-size: 12px;">
                                    <span>${escapeHtml(k)}</span>
                                    <span>${v}%</span>
                                </div>
                                <div class="progress-bar-bg"><div class="progress-bar-fill" style="width: ${v}%;"></div></div>
                            </div>
                        `).join('')}
                    </div>

                    ${evalRes.hinglish_advice ? `
                        <div style="background: rgba(16,185,129,0.1); border: 1px solid var(--accent-green); padding: 12px; border-radius: 8px; color: var(--accent-green); font-size: 13.5px; font-weight: 600;">
                            ${dict.saathi_advice_lbl || 'Saathi Advice:'} ${escapeHtml(evalRes.hinglish_advice)}
                        </div>
                    ` : ''}
                </div>
            `;
        }
    } catch (err) {
        container.innerHTML = `<div style="color: var(--accent-rose);">Scam scan failed.</div>`;
    } finally {
        if (btn) { btn.innerText = "Analyze"; btn.disabled = false; }
    }
}

function filterScamCategory(cat) {
    const input = document.getElementById("scam-shield-input");
    if (!input) return;

    const samples = {
        KYC: "URGENT: Your bank account 4589XXXX2109 will be suspended today! Click http://sbi-kyc-update-login.com to verify KYC.",
        UPI: "Congratulations! You won Rs 50,000. Enter your UPI PIN to claim money instantly.",
        OTP: "SBI Alert: Share OTP 4589 with customer executive to unblock your account.",
        INVESTMENT: "Guaranteed Rs 50,000 daily passive income! Pay Rs 999 registration fee via UPI.",
        JOB: "Part time WFH job: Earn Rs 5000 daily by liking YouTube videos. Telegram us now.",
        COURIER: "Your India Post parcel is held due to wrong address. Click link and pay Rs 25 redelivery fee."
    };

    input.value = samples[cat] || "";
    runScamShieldScan();
}

// PRIVACY SCANNER
async function scanPrivacyInput() {
    const input = document.getElementById("privacy-input-text");
    const out = document.getElementById("privacy-scan-output");
    if (!input || !out) return;

    const text = input.value.trim();
    if (!text) return;

    try {
        const res = await fetch("/api/verify", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: text })
        });
        const data = await res.json();

        if (data.privacy_analysis) {
            const p = data.privacy_analysis;
            const dict = getCurrentDict();
            out.innerHTML = `
                <div style="background: var(--bg-subtle); padding: 16px; border-radius: var(--radius-md); border: 1px solid var(--border-color);">
                    <div style="font-weight: 700; margin-bottom: 6px;">${dict.lbl_privacy_risk || 'Privacy Risk:'} ${p.privacy_risk} (${dict.lbl_grade || 'Grade:'} ${p.privacy_grade})</div>
                    <div style="font-size: 13px; color: var(--text-secondary); margin-bottom: 10px;">${escapeHtml(p.explanation)}</div>
                    
                    <div style="font-size: 12px; font-weight: 700; color: var(--accent-green); margin-bottom: 4px;">${dict.lbl_masked_output || 'Masked Output:'}</div>
                    <div style="font-family: var(--font-mono); background: var(--bg-card); padding: 10px; border-radius: 6px; font-size: 13px;">
                        ${escapeHtml(p.masked_text)}
                    </div>
                </div>
            `;
            showToast("✓ Privacy Scan & Masking Complete");
        }
    } catch (err) {
        out.innerHTML = `<div style="color: var(--accent-rose);">Privacy scan failed.</div>`;
    }
}

// POLICY PERMISSIONS UPDATER
async function updatePolicySetting(cat, val) {
    try {
        const mode = isSeniorMode ? "Senior" : "Adult";
        const res = await fetch("/api/policy/settings", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ user_mode: mode, allow_medium_risk: (val === "ALWAYS_ALLOW") })
        });
        const data = await res.json();

        if (data.status === "success") {
            showToast(`✓ Permission updated for ${cat.toUpperCase()}: ${val}`);
        }
    } catch (err) {
        showToast("⚠ Policy update failed");
    }
}

// AI SAATHI CHAT ARCHITECTURE & CONVERSATION MEMORY
let currentConversationId = null;

function handleChatKeyPress(event) {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendChatMessage();
    }
}

function autoResizeChatInput(el) {
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 120) + "px";
}
window.autoResizeChatInput = autoResizeChatInput;

async function sendChatMessage() {
    const input = document.getElementById("chat-input-text");
    const btn = document.getElementById("btn-chat-send");
    const indicator = document.getElementById("typing-indicator");
    if (!input || !input.value.trim()) return;

    const userMsg = input.value.trim();
    input.value = "";
    input.style.height = "auto";

    appendChatBubble(userMsg, "user");
    if (btn) btn.disabled = true;
    if (indicator) indicator.style.display = "block";

    try {
        const mode = isSeniorMode ? "Senior" : "Adult";
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                message: userMsg,
                conversation_id: currentConversationId,
                user_name: userName,
                user_mode: mode,
                language: currentLanguage
            })
        });
        const data = await res.json();

        if (data && data.message) {
            currentConversationId = data.conversation_id || currentConversationId;
            updateChatSessionBadge(currentConversationId);

            // Append main AI response bubble
            appendChatBubble(data.message, "saathi", data);

            // Handle ASK_CONFIRMATION card rendering
            if (data.action === "ASK_CONFIRMATION" && data.tool_requested) {
                renderActionConfirmationCard(data);
            }
        } else {
            appendChatBubble("⚠️ Service responded with an unexpected structure. Please try again.", "saathi");
        }
    } catch (err) {
        appendChatBubbleWithRetry("🔌 AI service is temporarily unavailable. Local safety tools remain active.", userMsg);
    } finally {
        if (btn) btn.disabled = false;
        if (indicator) indicator.style.display = "none";
    }
}

function updateChatSessionBadge(convId) {
    const badge = document.getElementById("chat-conv-badge");
    if (badge && convId) {
        badge.innerText = `Session: ${convId.slice(0, 10)}...`;
    }
}

function startNewConversation() {
    currentConversationId = null;
    const log = document.getElementById("chat-log");
    const badge = document.getElementById("chat-conv-badge");
    if (badge) badge.innerText = "Session: Active";

    if (log) {
        log.innerHTML = `
            <div class="msg-bubble saathi" data-initial-greeting="true">
                <strong>Namaste ${escapeHtml(userName)}! I am your AI Saathi 🙏</strong><br>
                Main aapki digital safety, inbox management aur scam detection me madad karta hoon.<br>
                Ask me: <em>"Is this message safe?"</em>, <em>"What is phishing?"</em>, or paste any suspicious text.
            </div>
        `;
    }
    showToast("✓ Started new conversation session");
    const input = document.getElementById("chat-input-text");
    if (input) input.focus();
}

async function clearCurrentConversation() {
    if (!currentConversationId) {
        startNewConversation();
        return;
    }

    try {
        await fetch(`/api/chat/history/${currentConversationId}`, { method: "DELETE" });
        startNewConversation();
        showToast("✓ Conversation memory cleared");
    } catch (err) {
        showToast("Failed to clear memory");
    }
}

// ============================================================
// CHAT HISTORY & CONVERSATION MANAGEMENT
// ============================================================
let cachedHistoryConversations = [];

function openChatHistoryModal() {
    const modal = document.getElementById("chat-history-modal");
    if (modal) {
        modal.style.setProperty("display", "flex", "important");
        modal.classList.add("open");
    }
    const searchInput = document.getElementById("chat-history-search");
    if (searchInput) searchInput.value = "";
    loadChatHistoryList();
}

function closeChatHistoryModal() {
    const modal = document.getElementById("chat-history-modal");
    if (modal) {
        modal.style.setProperty("display", "none", "important");
        modal.classList.remove("open");
    }
}

async function loadChatHistoryList() {
    const listContainer = document.getElementById("chat-history-list");
    const countEl = document.getElementById("chat-history-status-count");
    if (!listContainer) return;

    // 1. Instant render if cached
    if (cachedHistoryConversations && cachedHistoryConversations.length > 0) {
        renderChatHistoryList(cachedHistoryConversations);
    } else {
        // 2. High-tech cyber skeleton shimmer cards instead of plain spinner text
        listContainer.innerHTML = `
            <div class="chat-skeleton-container">
                <div class="chat-skeleton-card">
                    <div class="skeleton-line" style="width: 65%; height: 16px; margin-bottom: 8px;"></div>
                    <div class="skeleton-line" style="width: 90%; height: 12px; margin-bottom: 6px;"></div>
                    <div class="skeleton-line" style="width: 40%; height: 10px;"></div>
                </div>
                <div class="chat-skeleton-card">
                    <div class="skeleton-line" style="width: 75%; height: 16px; margin-bottom: 8px;"></div>
                    <div class="skeleton-line" style="width: 85%; height: 12px; margin-bottom: 6px;"></div>
                    <div class="skeleton-line" style="width: 35%; height: 10px;"></div>
                </div>
                <div class="chat-skeleton-card">
                    <div class="skeleton-line" style="width: 50%; height: 16px; margin-bottom: 8px;"></div>
                    <div class="skeleton-line" style="width: 70%; height: 12px; margin-bottom: 6px;"></div>
                    <div class="skeleton-line" style="width: 45%; height: 10px;"></div>
                </div>
            </div>
        `;
        if (countEl) countEl.innerText = "Connecting to history...";
    }

    try {
        const res = await fetch("/api/chat/conversations");
        const data = await res.json();
        let convs = (data && data.conversations) ? data.conversations : [];

        // If current user has chats, prioritize them to top of list
        if (userName && userName.trim() && convs.length > 0) {
            const trimmed = userName.trim().toLowerCase();
            convs.sort((a, b) => {
                const aMatch = ((a.user_name || "").toLowerCase() === trimmed) ? 1 : 0;
                const bMatch = ((b.user_name || "").toLowerCase() === trimmed) ? 1 : 0;
                return bMatch - aMatch;
            });
        }

        cachedHistoryConversations = convs;
        renderChatHistoryList(cachedHistoryConversations);
    } catch (err) {
        if (!cachedHistoryConversations || cachedHistoryConversations.length === 0) {
            listContainer.innerHTML = `
                <div style="text-align: center; padding: 40px 20px; color: var(--accent-rose); font-size: 13.5px;">
                    ⚠️ Failed to load previous conversations.
                    <br><br>
                    <button class="quick-btn" onclick="loadChatHistoryList()">🔄 Retry</button>
                </div>
            `;
            if (countEl) countEl.innerText = "Error loading history";
        }
    }
}

async function prefetchChatHistory() {
    try {
        const res = await fetch("/api/chat/conversations");
        const data = await res.json();
        if (data && data.conversations && data.conversations.length > 0) {
            cachedHistoryConversations = data.conversations;
        }
    } catch (e) {
        // silent prefetch fail
    }
}
window.prefetchChatHistory = prefetchChatHistory;

function filterChatHistoryList() {
    const searchInput = document.getElementById("chat-history-search");
    const query = searchInput ? searchInput.value.trim().toLowerCase() : "";
    if (!query) {
        renderChatHistoryList(cachedHistoryConversations);
        return;
    }

    const filtered = cachedHistoryConversations.filter(c => {
        const title = (c.title || "").toLowerCase();
        const snippet = (c.snippet || "").toLowerCase();
        const convId = (c.conversation_id || "").toLowerCase();
        const uName = (c.user_name || "").toLowerCase();
        return title.includes(query) || snippet.includes(query) || convId.includes(query) || uName.includes(query);
    });

    renderChatHistoryList(filtered);
}

function renderChatHistoryList(conversations) {
    const listContainer = document.getElementById("chat-history-list");
    const countEl = document.getElementById("chat-history-status-count");
    if (!listContainer) return;

    const dict = getCurrentDict();
    const openLabel = dict.btn_open_chat || "Open & Continue";
    const deleteLabel = dict.btn_delete_chat || "Delete";
    const noChatsLabel = dict.no_chats_found || "No previous conversations found.";

    if (!conversations || conversations.length === 0) {
        listContainer.innerHTML = `
            <div style="text-align: center; padding: 48px 20px; color: var(--text-muted);">
                <div style="font-size: 32px; margin-bottom: 12px;">💬</div>
                <div style="font-weight: 600; font-size: 14.5px; margin-bottom: 6px; color: var(--text-primary);">${escapeHtml(noChatsLabel)}</div>
                <div style="font-size: 12.5px; margin-bottom: 20px; color: var(--text-secondary);">Start a new conversation with AI Saathi to see your chat history here.</div>
                <button class="btn-send" style="padding: 8px 18px; font-size: 13px;" onclick="startNewConversationFromHistory()">➕ Start New Chat</button>
            </div>
        `;
        if (countEl) countEl.innerText = "0 conversations";
        return;
    }

    if (countEl) {
        countEl.innerText = `Showing ${conversations.length} conversation${conversations.length === 1 ? '' : 's'}`;
    }

    let html = "";
    conversations.forEach(conv => {
        const isActive = (conv.conversation_id === currentConversationId);
        const title = conv.title || "Conversation";
        const snippet = conv.snippet || "";
        const msgCount = conv.message_count || 1;
        const formattedDate = formatHistoryTimestamp(conv.last_updated);
        const activeBadge = isActive ? `<span class="badge" style="background: rgba(0, 240, 255, 0.15); color: var(--accent-cyan); border: 1px solid var(--accent-cyan); font-size: 10px; padding: 2px 7px;">● Active Now</span>` : "";

        html += `
            <div class="chat-history-item ${isActive ? 'active' : ''}" onclick="loadConversation('${escapeHtml(conv.conversation_id)}')">
                <div class="chat-history-item-content">
                    <div class="chat-history-item-title">
                        <span>💬 ${escapeHtml(title)}</span>
                        ${activeBadge}
                    </div>
                    ${snippet ? `<div class="chat-history-item-snippet">${escapeHtml(snippet)}</div>` : ''}
                    <div class="chat-history-item-meta">
                        <span>🕒 ${escapeHtml(formattedDate)}</span>
                        <span>💬 ${msgCount} message${msgCount === 1 ? '' : 's'}</span>
                    </div>
                </div>
                <div class="chat-history-actions" onclick="event.stopPropagation()">
                    <button class="btn-history-open" title="${openLabel}" onclick="loadConversation('${escapeHtml(conv.conversation_id)}')">
                        ▶ ${openLabel}
                    </button>
                    <button class="btn-history-delete" title="${deleteLabel}" onclick="deleteConversation('${escapeHtml(conv.conversation_id)}', event)">
                        🗑️
                    </button>
                </div>
            </div>
        `;
    });

    listContainer.innerHTML = html;
}

function formatHistoryTimestamp(isoString) {
    if (!isoString) return "Recently";
    try {
        const date = new Date(isoString);
        if (isNaN(date.getTime())) {
            const d = new Date(isoString.replace(" ", "T") + "Z");
            if (!isNaN(d.getTime())) {
                return d.toLocaleDateString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
            }
            return isoString.slice(0, 16);
        }
        const now = new Date();
        const diffMs = now - date;
        const diffHours = diffMs / (1000 * 60 * 60);

        if (diffHours < 24 && date.getDate() === now.getDate()) {
            return `Today, ${date.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" })}`;
        }
        if (diffHours < 48 && date.getDate() === now.getDate() - 1) {
            return `Yesterday, ${date.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" })}`;
        }
        return date.toLocaleDateString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
    } catch {
        return "Recently";
    }
}

async function loadConversation(convId) {
    if (!convId) return;

    showToast("⏳ Loading conversation...");
    try {
        const res = await fetch(`/api/chat/history/${encodeURIComponent(convId)}?limit=100`);
        const data = await res.json();

        if (data && data.status === "success" && Array.isArray(data.history)) {
            currentConversationId = convId;
            updateChatSessionBadge(convId);

            const log = document.getElementById("chat-log");
            if (log) {
                log.innerHTML = "";
                if (data.history.length === 0) {
                    log.innerHTML = `
                        <div class="msg-bubble saathi">
                            <strong>Namaste ${escapeHtml(userName)}! I am your AI Saathi 🙏</strong><br>
                            This conversation session is active. How can I assist you now?
                        </div>
                    `;
                } else {
                    data.history.forEach(item => {
                        appendChatBubble(item.message, item.role === "user" ? "user" : "saathi", item.meta);
                    });
                }
                log.scrollTop = log.scrollHeight;
            }

            closeChatHistoryModal();
            showToast("✓ Resumed conversation session");
            
            // Switch to AI Saathi view
            switchView("view-saathi");

            setTimeout(() => {
                const input = document.getElementById("chat-input-text");
                if (input) input.focus();
            }, 100);
        } else {
            showToast("⚠️ Could not load conversation history");
        }
    } catch (err) {
        showToast("⚠️ Failed to load conversation");
    }
}

async function deleteConversation(convId, event) {
    if (event) event.stopPropagation();
    if (!convId) return;

    const dict = getCurrentDict();
    const confirmMsg = dict.confirm_delete_chat || "Are you sure you want to delete this conversation?";
    if (!confirm(confirmMsg)) {
        return;
    }

    try {
        const res = await fetch(`/api/chat/history/${encodeURIComponent(convId)}`, {
            method: "DELETE"
        });
        const data = await res.json();

        if (data && data.status === "success") {
            showToast("✓ Conversation deleted");

            // Remove from cached list
            cachedHistoryConversations = cachedHistoryConversations.filter(c => c.conversation_id !== convId);
            renderChatHistoryList(cachedHistoryConversations);

            // If deleted conversation was open in workspace, reset to clean new chat
            if (currentConversationId === convId) {
                startNewConversation();
            }
        } else {
            showToast("⚠️ Failed to delete conversation");
        }
    } catch (err) {
        showToast("⚠️ Error deleting conversation");
    }
}

function startNewConversationFromHistory() {
    closeChatHistoryModal();
    startNewConversation();
}

function refreshChatHistoryList() {
    loadChatHistoryList();
}

function renderActionConfirmationCard(chatData) {
    const log = document.getElementById("chat-log");
    if (!log) return;
    const dict = getCurrentDict();

    const tool = chatData.tool_requested || {};
    const div = document.createElement("div");
    div.className = "card-panel";
    div.style.background = "var(--bg-subtle)";
    div.style.border = "1px solid var(--accent-amber)";
    div.style.margin = "8px 0";

    div.innerHTML = `
        <div style="font-weight: 700; color: var(--accent-amber); margin-bottom: 6px;">
            ${dict.confirm_required || "⚠️ CONFIRMATION REQUIRED"}
        </div>
        <div style="font-size: 13.5px; margin-bottom: 10px;">
            ${dict.confirm_tool_desc || "AI Saathi requested to execute tool:"} <strong>${escapeHtml(tool.name || 'External Communication')}</strong>
        </div>
        <div style="display: flex; gap: 10px;">
            <button class="btn-send" style="background: var(--accent-green); color: #000;" onclick="confirmPendingAction(true, '${tool.name}', this)">${dict.btn_approve || "✓ Approve & Execute"}</button>
            <button class="quick-btn" style="border-color: var(--accent-rose); color: var(--accent-rose);" onclick="confirmPendingAction(false, '${tool.name}', this)">${dict.btn_decline || "✕ Decline"}</button>
        </div>
    `;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
}

async function confirmPendingAction(approved, toolName, btnEl) {
    const parentCard = btnEl ? btnEl.closest('.card-panel') : null;
    if (parentCard) {
        parentCard.innerHTML = `<div style="font-size: 13px; font-weight: 600; color: var(--text-secondary);">${approved ? '⏳ Processing approval...' : '🚫 Action cancelled by user.'}</div>`;
    }

    try {
        const res = await fetch("/api/chat/confirm_action", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                conversation_id: currentConversationId,
                user_approved: approved,
                action_type: toolName,
                action_details: {}
            })
        });
        const data = await res.json();
        if (data && data.result) {
            appendChatBubble(data.result.message, "saathi");
        }
    } catch (err) {
        showToast("Action execution update failed");
    }
}

function sendQuickPrompt(promptText) {
    switchView("view-saathi");
    const input = document.getElementById("chat-input-text");
    if (input) {
        input.value = promptText;
        sendChatMessage();
    }
}

function appendChatBubble(text, sender, meta) {
    const log = document.getElementById("chat-log");
    if (!log) return;

    const div = document.createElement("div");
    div.className = `msg-bubble ${sender}`;
    if (meta && meta.action === "BLOCK") {
        div.style.border = "1px solid var(--accent-rose)";
    }

    if (sender === "saathi") {
        let content = parseMarkdown(text);
        if (meta && meta.system1) {
            const s1 = meta.system1;
            const latency = s1.latency_ms || "25";
            const actionColor = s1.action === "BLOCK" ? "var(--accent-rose)" : (s1.action === "ASK_CONFIRMATION" ? "var(--accent-amber)" : "var(--accent-cyan)");
            const badgeHtml = `
                <div style="display: flex; align-items: center; justify-content: space-between; margin-top: 10px; padding-top: 8px; border-top: 1px solid var(--border-subtle); font-size: 11px; color: var(--text-muted);">
                    <span>⚡ <strong style="color: ${actionColor};">System 1 (Laya)</strong>: ${s1.action} (${latency}ms)</span>
                    <span style="color: var(--accent-cyan);">🧠 <strong>System 2</strong>: Gemini Reasoning</span>
                </div>
            `;
            content += badgeHtml;
        }
        div.innerHTML = content;
    } else {
        div.innerHTML = escapeHtml(text).replace(/\n/g, "<br>");
    }

    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
}

function parseMarkdown(text) {
    if (!text) return "";
    let html = escapeHtml(text);
    const dict = getCurrentDict();
    const copyLabel = dict.btn_copy_code || "Copy Code";

    // Code blocks with Copy Code button
    html = html.replace(/```([a-zA-Z0-9_\-#\+]*)\n([\s\S]*?)```/g, (match, lang, code) => {
        const cleanLang = lang.trim() || "code";
        return `<div class="code-block-wrapper" style="background: #11131a; border: 1px solid var(--border-color); border-radius: 8px; margin: 10px 0; overflow: hidden;"><div style="display: flex; justify-content: space-between; align-items: center; background: rgba(255,255,255,0.05); padding: 6px 12px; font-size: 11px; font-weight: 600; color: var(--accent-cyan); text-transform: uppercase;"><span>${cleanLang}</span><button class="quick-btn" style="padding: 2px 8px; font-size: 10px;" onclick="copyCode(this)">${copyLabel}</button></div><pre style="margin:0; padding:12px; font-family: var(--font-mono); font-size: 13px; overflow-x: auto;"><code>${code.trim()}</code></pre></div>`;
    });

    // Inline Code
    html = html.replace(/`([^`]+)`/g, '<code style="background: rgba(0,240,255,0.1); color: var(--accent-cyan); padding: 2px 6px; border-radius: 4px; font-family: var(--font-mono); font-size: 12.5px;">$1</code>');

    // Headings
    html = html.replace(/^### (.*$)/gim, '<h3 style="font-size: 15px; font-weight: 700; margin: 10px 0 6px 0;">$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2 style="font-size: 17px; font-weight: 800; margin: 12px 0 6px 0;">$1</h2>');
    html = html.replace(/^# (.*$)/gim, '<h1 style="font-size: 19px; font-weight: 800; margin: 14px 0 8px 0;">$1</h1>');

    // Bold & Italic
    html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');

    // Bullet points
    html = html.replace(/^\s*[-•]\s+(.*$)/gim, '<li style="margin-left: 18px;">$1</li>');

    // New lines
    html = html.replace(/\n/g, '<br>');

    return html;
}

function copyCode(btnEl) {
    const codeWrapper = btnEl.closest('.code-block-wrapper');
    if (codeWrapper) {
        const codeBlock = codeWrapper.querySelector('code');
        if (codeBlock) {
            const text = codeBlock.innerText;
            const dict = getCurrentDict();
            navigator.clipboard.writeText(text).then(() => {
                const orig = btnEl.innerText;
                btnEl.innerText = dict.copied_success || "✓ Copied!";
                setTimeout(() => { btnEl.innerText = orig; }, 2000);
            }).catch(() => {
                showToast("Copied code to clipboard");
            });
        }
    }
}

function appendChatBubbleWithRetry(text, retryQuery) {
    const log = document.getElementById("chat-log");
    if (!log) return;
    const dict = getCurrentDict();

    const div = document.createElement("div");
    div.className = "msg-bubble saathi";
    div.style.border = "1px solid var(--accent-amber)";
    div.innerHTML = `
        ${escapeHtml(text)}<br><br>
        <button class="quick-btn" style="font-size: 11px; padding: 4px 10px;" onclick="retryChatQuery('${escapeHtml(retryQuery)}')">${dict.btn_retry || "🔄 Retry Request"}</button>
    `;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
}

function retryChatQuery(query) {
    const input = document.getElementById("chat-input-text");
    if (input) {
        input.value = query;
        sendChatMessage();
    }
}

// DEMO SCENARIO PRESET
function loadKycDemoScenario() {
    switchView("view-trust-lens");
    const input = document.getElementById("trust-lens-input");
    if (input) {
        input.value = "URGENT: Your SBI Bank account 4589XXXX2109 will be suspended today! Click http://sbi-kyc-update-login.com/login and enter NetBanking OTP immediately.";
    }
    runTrustLensAnalysis();
}

// TOAST NOTIFICATIONS
function showToast(msg) {
    const toast = document.getElementById("toast-banner");
    if (!toast) return;

    toast.innerText = msg;
    toast.style.display = "block";
    setTimeout(() => { toast.style.display = "none"; }, 3000);
}

function escapeHtml(str) {
    if (!str) return "";
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#039;");
}

// Global window bindings for conversation history actions
window.openChatHistoryModal = openChatHistoryModal;
window.closeChatHistoryModal = closeChatHistoryModal;
window.loadChatHistoryList = loadChatHistoryList;
window.filterChatHistoryList = filterChatHistoryList;
window.renderChatHistoryList = renderChatHistoryList;
window.loadConversation = loadConversation;
window.deleteConversation = deleteConversation;
window.startNewConversationFromHistory = startNewConversationFromHistory;
window.refreshChatHistoryList = refreshChatHistoryList;
window.startNewConversation = startNewConversation;

// Auto-bind history button event listener
(function bindHistoryButton() {
    const attach = () => {
        const btnHistory = document.getElementById("btn-chat-history");
        if (btnHistory) {
            btnHistory.onclick = (e) => {
                e.preventDefault();
                openChatHistoryModal();
            };
        }
    };
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", attach);
    } else {
        attach();
    }
})();


// ============================================================
// REAL MOBILE SECURITY MODULES: GMAIL, LINKS, DOWNLOADS, MESSAGES
// ============================================================

// --- 1. REAL GMAIL IMAP CONNECTION & LIVE SYNC ---
let gmailState = {
    isConnected: false,
    email: null,
    lastSync: null
};

async function checkGmailStatus() {
    try {
        const res = await fetch("/api/gmail/status", { cache: "no-store" });
        if (!res.ok) return;
        const data = await res.json();
        gmailState.isConnected = data.is_connected;
        gmailState.email = data.connected_email;
        gmailState.lastSync = data.last_sync;
        updateGmailUI();
    } catch (err) {
        console.warn("Gmail status check failed:", err);
    }
}

function updateGmailUI() {
    const titleEl = document.getElementById("gmail-status-title");
    const badgeEl = document.getElementById("gmail-active-badge");
    const descEl = document.getElementById("gmail-account-desc");
    const connectBtn = document.getElementById("btn-connect-gmail");
    const syncBtn = document.getElementById("btn-sync-gmail");
    const disconnectBtn = document.getElementById("btn-disconnect-gmail");

    if (gmailState.isConnected && gmailState.email) {
        if (titleEl) titleEl.innerText = `Live Gmail Active: ${gmailState.email}`;
        if (badgeEl) {
            badgeEl.className = "badge";
            badgeEl.style.background = "rgba(16, 185, 129, 0.2)";
            badgeEl.style.color = "var(--accent-green)";
            badgeEl.innerText = "LIVE IMAP CONNECTED";
        }
        if (descEl) descEl.innerText = `Connected via secure IMAP SSL. Trust Firewall scans all incoming messages in real-time.`;
        if (connectBtn) connectBtn.style.display = "none";
        if (syncBtn) syncBtn.style.display = "inline-block";
        if (disconnectBtn) disconnectBtn.style.display = "inline-block";
    } else {
        if (titleEl) titleEl.innerText = "Live Gmail Protection (IMAP)";
        if (badgeEl) {
            badgeEl.className = "badge";
            badgeEl.style.background = "rgba(100, 116, 139, 0.2)";
            badgeEl.style.color = "var(--text-muted)";
            badgeEl.innerText = "SANDBOX DEMO MODE";
        }
        if (descEl) descEl.innerText = "Connect your Gmail with a 16-character Google App Password to filter all incoming emails into Spam/Phishing and Safe in real time.";
        if (connectBtn) connectBtn.style.display = "inline-block";
        if (syncBtn) syncBtn.style.display = "none";
        if (disconnectBtn) disconnectBtn.style.display = "none";
    }
}

function openGmailModal() {
    const modal = document.getElementById("modal-gmail-connect");
    if (modal) modal.style.display = "flex";
    const errEl = document.getElementById("gmail-connect-error");
    if (errEl) errEl.style.display = "none";
}

function closeGmailModal() {
    const modal = document.getElementById("modal-gmail-connect");
    if (modal) modal.style.display = "none";
}

async function submitGmailConnect() {
    const emailInput = document.getElementById("gmail-connect-email");
    const passInput = document.getElementById("gmail-connect-password");
    const submitBtn = document.getElementById("btn-submit-gmail-connect");
    const errEl = document.getElementById("gmail-connect-error");

    const email = emailInput ? emailInput.value.trim() : "";
    const pass = passInput ? passInput.value.trim() : "";

    if (!email || !pass) {
        if (errEl) {
            errEl.innerText = "Please enter both your Gmail address and 16-character Google App Password.";
            errEl.style.display = "block";
        }
        return;
    }

    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerText = "Connecting to IMAP...";
    }
    if (errEl) errEl.style.display = "none";

    try {
        const res = await fetch("/api/gmail/connect", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email_address: email, app_password: pass })
        });
        const data = await res.json();

        if (data.status === "success") {
            gmailState.isConnected = true;
            gmailState.email = data.connected_email;
            updateGmailUI();
            closeGmailModal();
            showToast(`Connected to ${email}! Syncing inbox...`);
            loadInboxData();
        } else {
            if (errEl) {
                errEl.innerText = data.message || "Failed to authenticate with Gmail IMAP.";
                errEl.style.display = "block";
            }
        }
    } catch (err) {
        if (errEl) {
            errEl.innerText = `Network/Connection error: ${err.message}`;
            errEl.style.display = "block";
        }
    } finally {
        if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerText = "Connect & Sync Inbox";
        }
    }
}

async function syncLiveGmail() {
    showToast("Syncing with live Gmail...");
    try {
        const res = await fetch("/api/gmail/sync", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            cache: "no-store"
        });
        const data = await res.json();
        if (data.status === "success" && data.inbox) {
            currentInboxData = data.inbox;
            renderInboxCards(filterInboxItems(currentInboxData, activeInboxFilter));
            showToast(`Synced ${data.count} live emails from Gmail!`);
        } else {
            loadInboxData();
        }
    } catch (err) {
        console.warn("Live Gmail sync failed:", err);
        loadInboxData();
    }
}

async function disconnectLiveGmail() {
    try {
        await fetch("/api/gmail/disconnect", { method: "POST" });
        gmailState.isConnected = false;
        gmailState.email = null;
        updateGmailUI();
        showToast("Gmail disconnected. Reverted to demo sandbox.");
        loadInboxData();
    } catch (err) {
        console.warn("Disconnect failed:", err);
    }
}

// --- 2. UNIVERSAL LINK SHIELD (RED / YELLOW / GREEN TIMELINE) ---
let cachedLinkTimeline = [];
let activeLinkFilter = "ALL";

async function loadLinkHistory() {
    try {
        const res = await fetch("/api/device/link_history?limit=100", { cache: "no-store" });
        if (!res.ok) return;
        const data = await res.json();
        const newTimeline = data.timeline || [];
        const isSame = cachedLinkTimeline.length === newTimeline.length &&
            (newTimeline.length === 0 || cachedLinkTimeline[0]?.id === newTimeline[0]?.id);
        cachedLinkTimeline = newTimeline;

        // Compute counts
        let total = cachedLinkTimeline.length;
        let red = 0, yellow = 0, green = 0;
        cachedLinkTimeline.forEach(item => {
            const risk = (item.risk_level || "GREEN").toUpperCase();
            if (risk === "RED") red++;
            else if (risk === "YELLOW") yellow++;
            else green++;
        });

        const totalEl = document.getElementById("link-stat-total");
        const redEl = document.getElementById("link-stat-red");
        const yellowEl = document.getElementById("link-stat-yellow");
        const greenEl = document.getElementById("link-stat-green");

        if (totalEl) totalEl.innerText = total;
        if (redEl) redEl.innerText = red;
        if (yellowEl) yellowEl.innerText = yellow;
        if (greenEl) greenEl.innerText = green;

        if (!isSame || !document.getElementById("link-timeline-list")?.children?.length) {
            renderLinkTimeline(filterLinks(cachedLinkTimeline, activeLinkFilter));
        }
        updateLinkGuardStatus();
    } catch (err) {
        console.warn("Link history fetch failed:", err);
    }
}

function filterLinkTimeline(filter) {
    activeLinkFilter = filter;
    ["all", "red", "yellow", "green"].forEach(f => {
        const btn = document.getElementById(`btn-link-filter-${f}`);
        if (btn) {
            if (f === filter.toLowerCase()) btn.classList.add("active");
            else btn.classList.remove("active");
        }
    });
    renderLinkTimeline(filterLinks(cachedLinkTimeline, activeLinkFilter));
}

function filterLinks(links, filter) {
    if (filter === "ALL") return links;
    return links.filter(l => (l.risk_level || "").toUpperCase() === filter.toUpperCase());
}

function formatTimelineDate(isoStr) {
    if (!isoStr) return "";
    try {
        const d = new Date(isoStr);
        if (isNaN(d.getTime())) return isoStr;
        return d.toLocaleString("en-IN", {
            day: "2-digit",
            month: "short",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
            hour12: true
        });
    } catch (e) {
        return isoStr;
    }
}

function renderLinkTimeline(links) {
    const container = document.getElementById("link-timeline-list");
    if (!container) return;

    if (!links || links.length === 0) {
        container.innerHTML = `
            <div style="padding: 28px; text-align: center; color: var(--text-muted); background: var(--bg-card); border-radius: var(--radius-md); border: 1px dashed var(--border-color);">
                <div style="font-size: 24px; margin-bottom: 8px;">🛡️</div>
                <div style="font-weight: 700; font-size: 14px; color: var(--text-primary); margin-bottom: 4px;">No Links Intercepted Yet</div>
                <div style="font-size: 12px; color: var(--text-secondary);">Whenever you click a link in WhatsApp, Telegram, or SMS, VeristasOS intercepts it and displays the live security audit here.</div>
            </div>
        `;
        return;
    }

    container.innerHTML = links.map(item => {
        const risk = (item.risk_level || "GREEN").toUpperCase();
        let cardClass = "timeline-card-green";
        let badgeClass = "badge-green";
        let statusText = "🟢 SAFE (GREEN)";
        let icon = "🛡️";

        if (risk === "RED") {
            cardClass = "timeline-card-red";
            badgeClass = "badge-red";
            statusText = "🔴 THREAT / FRAUD (BLOCKED)";
            icon = "🚨";
        } else if (risk === "YELLOW") {
            cardClass = "timeline-card-yellow";
            badgeClass = "badge-yellow";
            statusText = "🟡 SUSPICIOUS (CAUTION)";
            icon = "⚠️";
        }

        const dateFormatted = formatTimelineDate(item.timestamp);
        const reasonsList = Array.isArray(item.reasons) ? item.reasons : [item.reasons || "Clean destination"];
        const reasonsHtml = reasonsList.map(r => `<span style="font-size: 11px; background: rgba(0,0,0,0.25); padding: 3px 8px; border-radius: 4px; border: 1px solid var(--border-color);">${escapeHtml(r)}</span>`).join(" ");

        let urlDisplayHtml = "";
        if (risk === "RED") {
            urlDisplayHtml = `
                <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                    <span style="font-size: 13px; color: var(--accent-rose); text-decoration: line-through; word-break: break-all; font-family: monospace;">
                        ${escapeHtml(item.url)}
                    </span>
                    <span class="badge badge-red" style="font-size: 10px; padding: 2px 6px;">🚫 Browser Blocked</span>
                </div>
            `;
        } else if (risk === "YELLOW") {
            urlDisplayHtml = `
                <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                    <span style="font-size: 13px; color: var(--accent-amber); word-break: break-all; font-family: monospace;">
                        ${escapeHtml(item.url)}
                    </span>
                    <span class="badge badge-yellow" style="font-size: 10px; padding: 2px 6px;">⚠️ Caution</span>
                </div>
            `;
        } else {
            urlDisplayHtml = `
                <a href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer" style="font-size: 13px; color: var(--accent-cyan); text-decoration: underline; word-break: break-all; font-family: monospace;">
                    ${escapeHtml(item.url)}
                </a>
            `;
        }

        return `
            <div class="timeline-item-card ${cardClass}" style="margin-bottom: 12px; padding: 14px 16px;">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; margin-bottom: 6px; flex-wrap: wrap;">
                    <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                        <span class="badge ${badgeClass}" style="font-weight: 700;">${statusText}</span>
                        <span class="app-chip">📱 App: ${escapeHtml(item.source_app || "Browser")}</span>
                        <span style="font-weight: 700; font-size: 13.5px; color: var(--text-primary);">${icon} ${escapeHtml(item.verdict || "Inspected Link")}</span>
                    </div>
                    <span style="font-size: 11.5px; font-weight: 600; color: var(--text-muted); font-family: monospace;">${escapeHtml(dateFormatted)}</span>
                </div>
                <div style="margin: 6px 0;">
                    ${urlDisplayHtml}
                </div>
                <div style="font-size: 11.5px; color: var(--text-secondary); margin-bottom: 6px;">
                    Destination Host: <b style="color: var(--text-primary);">${escapeHtml(item.domain || "")}</b>
                </div>
                <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px;">
                    ${reasonsHtml}
                </div>
            </div>
        `;
    }).join("");
}

function updateLinkGuardStatus() {
    const banner = document.getElementById("android-link-guard-banner");
    if (!banner) return;
    const isDefault = window.AndroidGuard && typeof window.AndroidGuard.isDefaultBrowser === "function" 
        ? window.AndroidGuard.isDefaultBrowser() 
        : false;
    
    const statusTextEl = document.getElementById("link-guard-status-desc");
    const statusBtnEl = document.getElementById("link-guard-action-btn");
    const liveBadge = document.getElementById("link-live-status-badge");
    
    if (isDefault) {
        banner.style.borderColor = "rgba(16, 185, 129, 0.4)";
        banner.style.background = "linear-gradient(135deg, rgba(16, 185, 129, 0.1), rgba(0, 240, 255, 0.05))";
        if (statusTextEl) {
            statusTextEl.innerHTML = `<span style="color: #10B981; font-weight: 600;">✅ Active Default Link Guard:</span> All links tapped across WhatsApp, SMS, Telegram, and Chrome are intercepted & protected by VeristasOS!`;
        }
        if (statusBtnEl) {
            statusBtnEl.innerText = "⚙️ Manage App Link Settings";
            statusBtnEl.style.background = "rgba(16, 185, 129, 0.2)";
            statusBtnEl.style.color = "#10B981";
            statusBtnEl.style.borderColor = "#10B981";
        }
        if (liveBadge) {
            liveBadge.className = "badge badge-green";
            liveBadge.innerText = "🟢 System Default Link Shield Active";
        }
    } else {
        if (statusTextEl) {
            statusTextEl.innerHTML = `⚠️ <strong style="color: #F59E0B;">Not Default Link Guard Yet:</strong> Set VeristasOS as your Default Browser so whenever you tap a link in WhatsApp, SMS, or Telegram, VeristasOS verifies it before opening!`;
        }
        if (statusBtnEl) {
            statusBtnEl.innerText = "⚡ Set as Default Link Guard";
            statusBtnEl.style.background = "";
            statusBtnEl.style.color = "";
            statusBtnEl.style.borderColor = "";
        }
        if (liveBadge) {
            liveBadge.className = "badge badge-yellow";
            liveBadge.innerText = "🟡 In-App & Accessibility Active (Tap to Set Default)";
        }
    }
}

function setVeristasAsLinkGuard() {
    if (window.AndroidGuard && typeof window.AndroidGuard.openDefaultBrowserSettings === "function") {
        window.AndroidGuard.openDefaultBrowserSettings();
    } else {
        alert("To enable Universal Link Protection across all apps:\n\n1. Open Android Settings\n2. Go to 'Apps' > 'Default Apps'\n3. Tap 'Browser App' and choose 'VeristasOS'\n\nNow every link clicked in WhatsApp, Telegram, and SMS will be intercepted & verified before opening!");
    }
}

function testPresetLink(url, app) {
    setLinkInput(url, app);
    if (window.AndroidGuard && typeof window.AndroidGuard.testLinkShield === "function") {
        window.AndroidGuard.testLinkShield(url);
    } else {
        submitCheckLink();
    }
}

function setLinkInput(url, app) {
    const input = document.getElementById("link-check-input");
    const appSelect = document.getElementById("link-check-app");
    if (input) input.value = url;
    if (appSelect) appSelect.value = app;
    if (typeof syncLinkAppUI === "function") syncLinkAppUI(app);
}

async function submitCheckLink() {
    const input = document.getElementById("link-check-input");
    const appSelect = document.getElementById("link-check-app");
    const url = input ? input.value.trim() : "";
    const sourceApp = appSelect ? appSelect.value : "WhatsApp";

    if (!url) {
        showToast("Please enter a URL to inspect.");
        return;
    }

    try {
        const res = await fetch("/api/device/check_link", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url: url, source_app: sourceApp })
        });
        const data = await res.json();
        if (data.status === "success") {
            const result = data.result || {};
            const risk = (result.risk_level || "GREEN").toUpperCase();
            if (risk === "RED") {
                showToast("🚨 THREAT DETECTED: Link flagged RED! (Browser Blocked)");
            } else if (risk === "YELLOW") {
                showToast("⚠️ CAUTION: Link flagged YELLOW!");
            } else {
                showToast("🟢 SAFE: Link verified GREEN!");
            }
            if (input) input.value = "";
            loadLinkHistory();
        }
    } catch (err) {
        showToast(`Inspection failed: ${err.message}`);
    }
}

async function clearLinkHistory() {
    if (!confirm("Clear all recorded link history from mobile audit database?")) return;
    try {
        await fetch("/api/device/link_history", { method: "DELETE" });
        showToast("Link history cleared.");
        loadLinkHistory();
    } catch (err) {
        console.warn("Clear link history failed:", err);
    }
}

// --- 3. OUTER-SOURCE DOWNLOAD GUARD ---
let cachedDownloadHistory = [];

async function loadDownloadHistory() {
    try {
        const res = await fetch("/api/device/download_history?limit=50", { cache: "no-store" });
        if (!res.ok) return;
        const data = await res.json();
        cachedDownloadHistory = data.history || [];

        let total = cachedDownloadHistory.length;
        let blocked = 0, free = 0, permsCount = 0;

        cachedDownloadHistory.forEach(item => {
            if (item.is_free_to_download) free++;
            else blocked++;
            if (item.permissions_flagged && item.permissions_flagged.length > 0) permsCount++;
        });

        const totalEl = document.getElementById("dl-stat-total");
        const blockedEl = document.getElementById("dl-stat-blocked");
        const freeEl = document.getElementById("dl-stat-free");
        const permsEl = document.getElementById("dl-stat-perms");

        if (totalEl) totalEl.innerText = total;
        if (blockedEl) blockedEl.innerText = blocked;
        if (freeEl) freeEl.innerText = free;
        if (permsEl) permsEl.innerText = permsCount;

        renderDownloadHistory(cachedDownloadHistory);
    } catch (err) {
        console.warn("Download history fetch failed:", err);
    }
}

function renderDownloadHistory(items) {
    const container = document.getElementById("download-history-list");
    if (!container) return;

    if (!items || items.length === 0) {
        container.innerHTML = `
            <div style="padding: 24px; text-align: center; color: var(--text-muted); background: var(--bg-card); border-radius: var(--radius-md); border: 1px dashed var(--border-color);">
                No downloads intercepted yet. Use the simulator above to test outer-source APK inspection.
            </div>
        `;
        return;
    }

    container.innerHTML = items.map(item => {
        const isFree = item.is_free_to_download;
        const cardBorder = isFree ? "border-left: 5px solid var(--accent-green);" : "border-left: 5px solid var(--accent-rose);";
        const bgGrad = isFree ? "linear-gradient(90deg, rgba(16, 185, 129, 0.05) 0%, var(--bg-card) 25%)" : "linear-gradient(90deg, rgba(239, 68, 68, 0.05) 0%, var(--bg-card) 25%)";
        const badge = isFree
            ? `<span class="badge badge-green">🟢 FREE TO DOWNLOAD</span>`
            : `<span class="badge badge-red">🔴 WARNING: BLOCKED</span>`;

        const originTag = item.source_type === "PLAY_STORE"
            ? `<span class="app-chip" style="color: var(--accent-green);">🛍️ Play Store</span>`
            : `<span class="app-chip" style="color: var(--accent-amber);">🌐 Outer Source Sideload</span>`;

        const dateFormatted = formatTimelineDate(item.timestamp);
        const perms = (item.permissions_flagged || []).map(p => `<span style="font-size: 11px; background: rgba(239,68,68,0.15); color: #f87171; padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(239,68,68,0.3);">${escapeHtml(p)}</span>`).join(" ");
        const reasons = (item.reasons || []).map(r => `<li>${escapeHtml(r)}</li>`).join("");

        return `
            <div class="stat-card" style="flex-direction: column; align-items: stretch; margin-bottom: 14px; padding: 18px; ${cardBorder} background: ${bgGrad};">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 8px; flex-wrap: wrap;">
                    <div style="display: flex; align-items: center; gap: 8px;">
                        ${badge}
                        ${originTag}
                        <span style="font-weight: 700; font-size: 15px; color: var(--text-primary);">${escapeHtml(item.file_name)}</span>
                    </div>
                    <span style="font-size: 12px; font-weight: 600; color: var(--text-muted);">${escapeHtml(dateFormatted)}</span>
                </div>
                <div style="font-size: 12px; color: var(--text-muted); font-family: monospace; margin-bottom: 6px; word-break: break-all;">
                    Source: ${escapeHtml(item.source_url)}
                </div>
                <div style="font-size: 13px; font-weight: 600; color: var(--text-secondary); margin-bottom: 8px;">
                    Verdict: <span style="color: ${isFree ? 'var(--accent-green)' : 'var(--accent-rose)'};">${escapeHtml(item.verdict)}</span> — ${escapeHtml(item.recommendation || "")}
                </div>
                ${perms ? `<div style="display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 8px; align-items: center;"><span style="font-size: 11.5px; font-weight: 700; color: var(--accent-rose);">Intrusive Permissions:</span> ${perms}</div>` : ""}
                <ul style="margin: 0; padding-left: 20px; font-size: 12px; color: var(--text-secondary); line-height: 1.5;">
                    ${reasons}
                </ul>
            </div>
        `;
    }).join("");
}

function setDownloadPreset(type) {
    const nameInput = document.getElementById("dl-input-name");
    const urlInput = document.getElementById("dl-input-url");
    const sourceSelect = document.getElementById("dl-input-source-type");
    const smsBox = document.getElementById("perm-read-sms");
    const recvBox = document.getElementById("perm-recv-sms");
    const overlayBox = document.getElementById("perm-overlay");
    const installBox = document.getElementById("perm-install");
    const accessBox = document.getElementById("perm-access");

    if (type === "trojan") {
        if (nameInput) nameInput.value = "YONO_SBI_QuickUpdate_v4.apk";
        if (urlInput) urlInput.value = "http://sbi-banking-support.top/dl/YONO_SBI_QuickUpdate_v4.apk";
        if (sourceSelect) sourceSelect.value = "OUTER_SOURCE";
        if (smsBox) smsBox.checked = true;
        if (recvBox) recvBox.checked = true;
        if (overlayBox) overlayBox.checked = true;
        if (installBox) installBox.checked = true;
        if (accessBox) accessBox.checked = false;
        if (typeof syncDownloadSourceUI === "function") syncDownloadSourceUI("OUTER_SOURCE");
    } else if (type === "mod") {
        if (nameInput) nameInput.value = "WhatsApp_Gold_VIP.apk";
        if (urlInput) urlInput.value = "http://telegram-downloads-cdn.xyz/mod/WhatsApp_Gold.apk";
        if (sourceSelect) sourceSelect.value = "OUTER_SOURCE";
        if (smsBox) smsBox.checked = true;
        if (recvBox) recvBox.checked = false;
        if (overlayBox) overlayBox.checked = false;
        if (installBox) installBox.checked = false;
        if (accessBox) accessBox.checked = true;
        if (typeof syncDownloadSourceUI === "function") syncDownloadSourceUI("OUTER_SOURCE");
    } else {
        if (nameInput) nameInput.value = "assignment_notes.pdf";
        if (urlInput) urlInput.value = "https://drive.google.com/uc?id=9a8b7c6d5e&export=download";
        if (sourceSelect) sourceSelect.value = "OUTER_SOURCE";
        if (smsBox) smsBox.checked = false;
        if (recvBox) recvBox.checked = false;
        if (overlayBox) overlayBox.checked = false;
        if (installBox) installBox.checked = false;
        if (accessBox) accessBox.checked = false;
        if (typeof syncDownloadSourceUI === "function") syncDownloadSourceUI("OUTER_SOURCE");
    }
}

async function submitInspectDownload() {
    const nameInput = document.getElementById("dl-input-name");
    const urlInput = document.getElementById("dl-input-url");
    const sourceSelect = document.getElementById("dl-input-source-type");

    const fileName = nameInput ? nameInput.value.trim() : "";
    const sourceUrl = urlInput ? urlInput.value.trim() : "";
    const sourceType = sourceSelect ? sourceSelect.value : "OUTER_SOURCE";

    if (!fileName || !sourceUrl) {
        showToast("Please enter file name and source URL.");
        return;
    }

    const perms = [];
    ["read-sms", "recv-sms", "overlay", "install", "access"].forEach(id => {
        const el = document.getElementById(`perm-${id}`);
        if (el && el.checked) perms.push(el.value);
    });

    try {
        const res = await fetch("/api/device/inspect_download", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                file_name: fileName,
                source_url: sourceUrl,
                source_type: sourceType,
                permissions_requested: perms
            })
        });
        const data = await res.json();
        if (data.status === "success" && data.verdict) {
            const v = data.verdict;
            if (v.is_free_to_download) {
                showToast(`🟢 CLEARANCE: Free to download!`);
            } else {
                showToast(`🚨 WARNING: Download blocked as potential threat!`);
            }
            loadDownloadHistory();
        }
    } catch (err) {
        showToast(`Download inspection failed: ${err.message}`);
    }
}

async function clearDownloadHistory() {
    if (!confirm("Clear download audit history?")) return;
    try {
        await fetch("/api/device/download_history", { method: "DELETE" });
        showToast("Download audit log cleared.");
        loadDownloadHistory();
    } catch (err) {
        console.warn("Clear downloads failed:", err);
    }
}

// --- 4. DEVICE MESSAGES & SMS SECURITY SCANNER ---
let cachedDeviceMessages = [];
let activeMessageFilter = "ALL";

function getAppDeviceId() {
    if (window.AndroidGuard && typeof window.AndroidGuard.getDeviceId === "function") {
        try {
            const did = window.AndroidGuard.getDeviceId();
            if (did && did.trim()) return did.trim();
        } catch (e) {}
    }
    return null;
}

async function syncRealDeviceSms() {
    if (window.AndroidGuard && typeof window.AndroidGuard.readDeviceSms === "function") {
        try {
            const raw = window.AndroidGuard.readDeviceSms();
            if (raw && raw !== "[]") {
                const parsed = JSON.parse(raw);
                if (Array.isArray(parsed) && parsed.length > 0) {
                    const did = getAppDeviceId();
                    const payload = { messages: parsed, user_name: "Phone User" };
                    if (did) payload.device_id = did;
                    await fetch("/api/device/sync_messages", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify(payload)
                    });
                }
            }
        } catch (bridgeErr) {
            console.warn("Bridge SMS sync error:", bridgeErr);
        }
    }
}

async function triggerPhoneSmsSync() {
    if (window.AndroidGuard && typeof window.AndroidGuard.syncNow === "function") {
        window.AndroidGuard.syncNow();
        showToast("Scanning device SMS inbox with Laya Reflex...");
        setTimeout(loadDeviceMessages, 1500);
        return;
    }
    if (window.AndroidGuard && typeof window.AndroidGuard.requestSmsPermissions === "function") {
        window.AndroidGuard.requestSmsPermissions();
        return;
    }
    await syncRealDeviceSms();
    await loadDeviceMessages();
    showToast("Messages refreshed.");
}

async function loadDeviceMessages() {
    try {
        const did = getAppDeviceId();
        const msgUrl = did ? `/api/device/messages?limit=100&device_id=${encodeURIComponent(did)}` : "/api/device/messages?limit=100";
        const statsUrl = did ? `/api/device/message_stats?device_id=${encodeURIComponent(did)}` : "/api/device/message_stats";
        const [msgRes, statsRes] = await Promise.all([
            fetch(msgUrl, { cache: "no-store" }),
            fetch(statsUrl, { cache: "no-store" })
        ]);

        if (msgRes.ok) {
            const data = await msgRes.json();
            const newMessages = data.messages || [];
            const isSame = cachedDeviceMessages.length === newMessages.length &&
                (newMessages.length === 0 || cachedDeviceMessages[0]?.id === newMessages[0]?.id);
            cachedDeviceMessages = newMessages;
            const pillEl = document.getElementById("live-msg-count-pill");
            if (pillEl) {
                pillEl.innerText = `${cachedDeviceMessages.length} Messages Synced from Phone`;
            }
            if (!isSame || !document.getElementById("device-messages-list")?.children?.length) {
                renderDeviceMessages(filterMessages(cachedDeviceMessages, activeMessageFilter));
            }
        }

        if (statsRes.ok) {
            const statsData = await statsRes.json();
            const stats = statsData.stats || {};
            const totalEl = document.getElementById("msg-stat-total");
            const secureEl = document.getElementById("msg-stat-secure");
            const insecureEl = document.getElementById("msg-stat-insecure");
            const scoreEl = document.getElementById("msg-stat-score");

            if (totalEl) totalEl.innerText = stats.total || 0;
            if (secureEl) secureEl.innerText = stats.secure || 0;
            if (insecureEl) insecureEl.innerText = stats.insecure || 0;
            if (scoreEl) scoreEl.innerText = `${stats.protection_score || 100}%`;
        }
    } catch (err) {
        console.warn("Device messages fetch failed:", err);
    }
}

function filterDeviceMessages(filter) {
    activeMessageFilter = filter;
    ["all", "secure", "insecure", "caution"].forEach(f => {
        const btn = document.getElementById(`btn-msg-filter-${f}`);
        if (btn) {
            if (f === filter.toLowerCase()) btn.classList.add("active");
            else btn.classList.remove("active");
        }
    });
    renderDeviceMessages(filterMessages(cachedDeviceMessages, activeMessageFilter));
}

function filterMessages(messages, filter) {
    if (filter === "ALL") return messages;
    return messages.filter(m => (m.security_status || "").toUpperCase() === filter.toUpperCase());
}

function renderDeviceMessages(messages) {
    const container = document.getElementById("device-messages-list");
    if (!container) return;

    if (!messages || messages.length === 0) {
        container.innerHTML = `
            <div style="padding: 32px 20px; text-align: center; color: var(--text-muted); background: var(--bg-card); border-radius: var(--radius-md); border: 1px dashed var(--border-color);">
                <div style="font-size: 32px; margin-bottom: 8px;">📱</div>
                <div style="font-weight: 700; font-size: 14px; color: var(--text-primary); margin-bottom: 6px;">No Scanned Messages Yet</div>
                <p style="font-size: 12.5px; max-width: 380px; margin: 0 auto 16px auto; line-height: 1.5;">
                    Tap below to read and analyze your phone's real SMS inbox with Laya Threat Engine, or inspect an individual message above.
                </p>
                <button class="btn-primary" onclick="triggerPhoneSmsSync()" style="font-size: 12.5px; padding: 8px 18px;">
                    📲 Sync Phone SMS Now
                </button>
            </div>
        `;
        return;
    }

    container.innerHTML = messages.map(item => {
        const status = (item.security_status || "SECURE").toUpperCase();
        let cardBorder = "border-left: 5px solid var(--accent-green);";
        let bgGrad = "linear-gradient(90deg, rgba(16, 185, 129, 0.05) 0%, var(--bg-card) 25%)";
        let badge = `<span class="badge badge-green">🟢 SECURE</span>`;

        if (status === "INSECURE") {
            cardBorder = "border-left: 5px solid var(--accent-rose);";
            bgGrad = "linear-gradient(90deg, rgba(239, 68, 68, 0.05) 0%, var(--bg-card) 25%)";
            badge = `<span class="badge badge-red">🔴 INSECURE (THREAT)</span>`;
        } else if (status === "CAUTION") {
            cardBorder = "border-left: 5px solid var(--accent-amber);";
            bgGrad = "linear-gradient(90deg, rgba(245, 158, 11, 0.05) 0%, var(--bg-card) 25%)";
            badge = `<span class="badge badge-yellow">🟡 CAUTION</span>`;
        }

        const dateFormatted = formatTimelineDate(item.timestamp);
        const links = (item.extracted_links || []).map(l => `<a href="${escapeHtml(l)}" target="_blank" style="font-size: 11.5px; color: var(--accent-cyan); text-decoration: underline; margin-right: 6px;">🔗 ${escapeHtml(l)}</a>`).join("");
        const reasons = (item.reasons || []).map(r => `<li>${escapeHtml(r)}</li>`).join("");

        return `
            <div class="stat-card" style="flex-direction: column; align-items: stretch; margin-bottom: 14px; padding: 18px; ${cardBorder} background: ${bgGrad};">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 8px; flex-wrap: wrap;">
                    <div style="display: flex; align-items: center; gap: 8px;">
                        ${badge}
                        <span class="app-chip">📱 ${escapeHtml(item.app || "SMS")}</span>
                        <span style="font-weight: 700; font-size: 14.5px; color: var(--text-primary);">${escapeHtml(item.sender)}</span>
                        ${item.is_otp ? `<span class="badge" style="background: rgba(0, 240, 255, 0.15); color: var(--accent-cyan); font-size: 10px;">OTP / 2FA</span>` : ""}
                    </div>
                    <span style="font-size: 12px; font-weight: 600; color: var(--text-muted);">${escapeHtml(dateFormatted)}</span>
                </div>
                <div style="font-weight: 600; font-size: 13.5px; color: var(--text-primary); margin-bottom: 6px;">
                    Category: <span style="color: ${status === 'INSECURE' ? 'var(--accent-rose)' : 'var(--text-primary)'};">${escapeHtml(item.threat_category || "Standard Communication")}</span>
                </div>
                <div style="font-size: 13px; line-height: 1.5; color: var(--text-secondary); background: var(--bg-subtle); padding: 10px 12px; border-radius: 6px; border: 1px solid var(--border-color); margin-bottom: 8px;">
                    ${escapeHtml(item.body)}
                </div>
                <div style="font-size: 12px; color: var(--text-muted); margin-bottom: 6px;">
                    <b>Saathi Analysis:</b> ${escapeHtml(item.analysis_summary || "")}
                </div>
                ${links ? `<div style="margin-bottom: 6px;"><b>Detected Links:</b> ${links}</div>` : ""}
                ${reasons ? `<ul style="margin: 0; padding-left: 18px; font-size: 11.5px; color: var(--text-muted);">${reasons}</ul>` : ""}
            </div>
        `;
    }).join("");
}

function setMessagePreset(type) {
    const senderInput = document.getElementById("msg-input-sender");
    const bodyInput = document.getElementById("msg-input-body");
    const appSelect = document.getElementById("msg-input-app");

    if (type === "electricity") {
        if (senderInput) senderInput.value = "+918812345678";
        if (bodyInput) bodyInput.value = "Dear consumer, your electricity power will be disconnected tonight at 9:30 PM from electricity office because your previous month bill was not updated. Please immediately contact our officer at 8812345678.";
        if (appSelect) appSelect.value = "SMS";
        if (typeof syncMsgAppUI === "function") syncMsgAppUI("SMS");
    } else if (type === "sbi_kyc") {
        if (senderInput) senderInput.value = "+919876543210";
        if (bodyInput) bodyInput.value = "Dear Customer, your SBI YONO account will be blocked today. Please update your PAN immediately to avoid suspension: http://sbi-kyc-update-login.com/pan";
        if (appSelect) appSelect.value = "SMS";
        if (typeof syncMsgAppUI === "function") syncMsgAppUI("SMS");
    } else if (type === "bank_legit") {
        if (senderInput) senderInput.value = "VK-SBIINB";
        if (bodyInput) bodyInput.value = "Dear Customer, INR 4,500.00 debited from A/C XX4921 on 11-Oct-26 via UPI/Ref 6284910294. Call 1800111109 if not done by you.";
        if (appSelect) appSelect.value = "SMS";
        if (typeof syncMsgAppUI === "function") syncMsgAppUI("SMS");
    } else {
        if (senderInput) senderInput.value = "AX-GOOGLE";
        if (bodyInput) bodyInput.value = "G-492194 is your Google verification code. Never share this code with anyone.";
        if (appSelect) appSelect.value = "SMS";
        if (typeof syncMsgAppUI === "function") syncMsgAppUI("SMS");
    }
}

async function submitAnalyzeMessage() {
    const senderInput = document.getElementById("msg-input-sender");
    const bodyInput = document.getElementById("msg-input-body");
    const appSelect = document.getElementById("msg-input-app");

    const sender = senderInput ? senderInput.value.trim() : "";
    const body = bodyInput ? bodyInput.value.trim() : "";
    const app = appSelect ? appSelect.value : "SMS";

    if (!sender || !body) {
        showToast("Please enter both sender ID and message text.");
        return;
    }

    try {
        const res = await fetch("/api/device/sync_messages", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                messages: [{ sender: sender, body: body, app: app }]
            })
        });
        const data = await res.json();
        if (data.status === "success") {
            const first = (data.messages && data.messages[0]) || {};
            const status = (first.security_status || "SECURE").toUpperCase();
            if (status === "INSECURE") {
                showToast(`🚨 THREAT FLAGGED: ${first.threat_category || "Insecure Message"}`);
            } else {
                showToast(`🟢 SECURE: Message verified safe.`);
            }
            if (bodyInput) bodyInput.value = "";
            loadDeviceMessages();
        }
    } catch (err) {
        showToast(`Message analysis failed: ${err.message}`);
    }
}

async function clearDeviceMessages() {
    if (!confirm("Clear scanned device messages from database?")) return;
    try {
        const did = getAppDeviceId();
        const clearUrl = did ? `/api/device/messages?device_id=${encodeURIComponent(did)}` : "/api/device/messages";
        await fetch(clearUrl, { method: "DELETE" });
        showToast("Device messages cleared.");
        loadDeviceMessages();
    } catch (err) {
        console.warn("Clear device messages failed:", err);
    }
}

// --- 5. MOBILE PERMISSION ONBOARDING MODAL ---
function openMobileSetupModal() {
    const modal = document.getElementById("modal-mobile-setup");
    if (modal) modal.style.display = "flex";
}

function closeMobileSetupModal() {
    const modal = document.getElementById("modal-mobile-setup");
    if (modal) modal.style.display = "none";
}

function saveMobilePermissions() {
    localStorage.setItem("veristasos_mobile_permissions_granted", "true");
    closeMobileSetupModal();
    if (window.AndroidGuard && typeof window.AndroidGuard.requestSmsPermissions === "function") {
        window.AndroidGuard.requestSmsPermissions();
    }
    showToast("🛡️ Mobile device protection active and permissions saved!");
    const badgeText = document.getElementById("mobile-badge-text");
    if (badgeText) badgeText.innerText = "Mobile Guard: ACTIVE";
}

function checkMobileOnboarding() {
    // Keep dashboard clean on launch without jarring auto-popup
    // User can tap 'Setup & Permissions' button whenever ready
}

// Export functions to window for onclick handlers
window.checkGmailStatus = checkGmailStatus;
window.openGmailModal = openGmailModal;
window.closeGmailModal = closeGmailModal;
window.submitGmailConnect = submitGmailConnect;
window.syncLiveGmail = syncLiveGmail;
window.disconnectLiveGmail = disconnectLiveGmail;

window.loadLinkHistory = loadLinkHistory;
window.filterLinkTimeline = filterLinkTimeline;
window.setLinkInput = setLinkInput;
window.submitCheckLink = submitCheckLink;
window.clearLinkHistory = clearLinkHistory;
window.setVeristasAsLinkGuard = setVeristasAsLinkGuard;
window.updateLinkGuardStatus = updateLinkGuardStatus;
window.testPresetLink = testPresetLink;

window.loadDownloadHistory = loadDownloadHistory;
window.setDownloadPreset = setDownloadPreset;
window.submitInspectDownload = submitInspectDownload;
window.clearDownloadHistory = clearDownloadHistory;

window.loadDeviceMessages = loadDeviceMessages;
window.filterDeviceMessages = filterDeviceMessages;
window.setMessagePreset = setMessagePreset;
window.submitAnalyzeMessage = submitAnalyzeMessage;
window.clearDeviceMessages = clearDeviceMessages;
window.triggerPhoneSmsSync = triggerPhoneSmsSync;
window.syncRealDeviceSms = syncRealDeviceSms;

window.openMobileSetupModal = openMobileSetupModal;
window.closeMobileSetupModal = closeMobileSetupModal;
window.saveMobilePermissions = saveMobilePermissions;

// ============================================================
// CUSTOM CYBER OS MULTILINGUAL PICKER ENGINE
// ============================================================
const AVAILABLE_LANGUAGES = [
    { name: "English", native: "English", sub: "Global English", code: "en", initial: "EN" },
    { name: "Hinglish", native: "Hinglish", sub: "Hindi + English Blend", code: "hinglish", initial: "HI-EN" },
    { name: "Hindi", native: "हिन्दी", sub: "Hindi • National", code: "hi", initial: "हि" },
    { name: "Bengali", native: "বাংলা", sub: "Bengali (Bangla)", code: "bn", initial: "বা" },
    { name: "Telugu", native: "తెలుగు", sub: "Telugu", code: "te", initial: "తె" },
    { name: "Marathi", native: "मराठी", sub: "Marathi", code: "mr", initial: "म" },
    { name: "Tamil", native: "தமிழ்", sub: "Tamil", code: "ta", initial: "த" },
    { name: "Gujarati", native: "ગુજરાતી", sub: "Gujarati", code: "gu", initial: "ગુ" },
    { name: "Kannada", native: "ಕನ್ನಡ", sub: "Kannada", code: "kn", initial: "ಕ" },
    { name: "Malayalam", native: "മലയാളം", sub: "Malayalam", code: "ml", initial: "മ" },
    { name: "Punjabi", native: "ਪੰਜਾਬੀ", sub: "Punjabi", code: "pa", initial: "ਪੰ" },
    { name: "Odia", native: "ଓଡ଼ିଆ", sub: "Odia", code: "or", initial: "ଓ" },
    { name: "Assamese", native: "অসমীয়া", sub: "Assamese", code: "as", initial: "অ" },
    { name: "Urdu", native: "اردو", sub: "Urdu", code: "ur", initial: "ار" },
    { name: "Auto", native: "Auto Detect", sub: "Browser / Device Default", code: "auto", initial: "✨" }
];

function renderLanguagePickerList(filterQuery = "") {
    const container = document.getElementById("lang-picker-options-list");
    if (!container) return;

    const q = filterQuery.trim().toLowerCase();
    const cur = currentLanguage || "English";

    let html = "";
    AVAILABLE_LANGUAGES.forEach(item => {
        if (q) {
            const matchName = item.name.toLowerCase().includes(q);
            const matchNative = item.native.toLowerCase().includes(q);
            const matchSub = item.sub.toLowerCase().includes(q);
            const matchCode = item.code.toLowerCase().includes(q);
            if (!matchName && !matchNative && !matchSub && !matchCode) return;
        }

        const isSelected = (item.name === cur);
        html += `
            <div class="lang-option-row ${isSelected ? 'selected' : ''}" onclick="selectLanguageFromPicker('${item.name}')">
                <div class="lang-option-left">
                    <div class="lang-avatar">${item.initial}</div>
                    <div>
                        <div class="lang-name-native">${item.native}</div>
                        <div class="lang-name-en">${item.sub}</div>
                    </div>
                </div>
                <div class="lang-radio-indicator">
                    <span class="lang-radio-dot"></span>
                </div>
            </div>
        `;
    });

    if (!html) {
        html = `<div style="text-align: center; padding: 30px 10px; color: var(--text-muted); font-size: 13px;">No matching languages found for "${escapeHtml(filterQuery)}"</div>`;
    }

    container.innerHTML = html;
}

function filterLanguagePicker(query) {
    const clearBtn = document.getElementById("lang-picker-clear-search");
    if (clearBtn) {
        clearBtn.style.display = query ? "block" : "none";
    }
    renderLanguagePickerList(query);
}

function clearLanguageSearch() {
    const input = document.getElementById("lang-picker-search");
    if (input) {
        input.value = "";
    }
    const clearBtn = document.getElementById("lang-picker-clear-search");
    if (clearBtn) clearBtn.style.display = "none";
    renderLanguagePickerList("");
}

function selectLanguageFromPicker(lang) {
    changeLanguage(lang, true);
    closeLanguagePickerModal();
    if (navigator.vibrate) {
        try { navigator.vibrate(25); } catch(e) {}
    }
}

function openLanguagePickerModal() {
    const modal = document.getElementById("modal-language-picker");
    if (modal) {
        modal.style.setProperty("display", "flex", "important");
        modal.classList.add("open");
    }
    clearLanguageSearch();
    renderLanguagePickerList("");
}

function closeLanguagePickerModal() {
    const modal = document.getElementById("modal-language-picker");
    if (modal) {
        modal.style.setProperty("display", "none", "important");
        modal.classList.remove("open");
    }
}

window.AVAILABLE_LANGUAGES = AVAILABLE_LANGUAGES;
window.renderLanguagePickerList = renderLanguagePickerList;
window.filterLanguagePicker = filterLanguagePicker;
window.clearLanguageSearch = clearLanguageSearch;
window.selectLanguageFromPicker = selectLanguageFromPicker;
window.openLanguagePickerModal = openLanguagePickerModal;
window.closeLanguagePickerModal = closeLanguagePickerModal;

// ============================================================
// CUSTOM CYBER SELECT CONTROLLERS (ORIGIN TYPE, MSG APP, LINK APP)
// ============================================================

// 1. DOWNLOAD ORIGIN TYPE CONTROLLER
function syncDownloadSourceUI(val) {
    const sel = document.getElementById("dl-input-source-type");
    if (sel && sel.value !== val) sel.value = val;

    const label = document.getElementById("dl-source-label");
    const sub = document.getElementById("dl-source-sub");
    const icon = document.getElementById("dl-source-icon");

    if (val === "PLAY_STORE") {
        if (label) label.innerText = "GOOGLE PLAY STORE";
        if (sub) sub.innerText = "Official Google Play Store (Verified Signature)";
        if (icon) icon.innerText = "🛍️";
    } else {
        if (label) label.innerText = "OUTER SOURCE";
        if (sub) sub.innerText = "Third-Party / Browser / Telegram";
        if (icon) icon.innerText = "🌐";
    }

    const optOuter = document.getElementById("opt-dl-outer");
    const optPlay = document.getElementById("opt-dl-play");
    const chipOuter = document.getElementById("chip-dl-outer");
    const chipPlay = document.getElementById("chip-dl-play");

    if (optOuter) optOuter.classList.toggle("selected", val !== "PLAY_STORE");
    if (optPlay) optPlay.classList.toggle("selected", val === "PLAY_STORE");
    if (chipOuter) chipOuter.classList.toggle("active", val !== "PLAY_STORE");
    if (chipPlay) chipPlay.classList.toggle("active", val === "PLAY_STORE");
}

function selectDownloadSource(val) {
    syncDownloadSourceUI(val);
    closeDownloadSourceModal();
    if (navigator.vibrate) {
        try { navigator.vibrate(25); } catch(e) {}
    }
}

function openDownloadSourceModal() {
    const m = document.getElementById("modal-download-source-picker");
    if (m) {
        m.style.setProperty("display", "flex", "important");
        m.classList.add("open");
    }
    const curVal = document.getElementById("dl-input-source-type")?.value || "OUTER_SOURCE";
    syncDownloadSourceUI(curVal);
}

function closeDownloadSourceModal() {
    const m = document.getElementById("modal-download-source-picker");
    if (m) {
        m.style.setProperty("display", "none", "important");
        m.classList.remove("open");
    }
}

// 2. MESSAGE INSPECTOR APP CONTROLLER
const MSG_APP_METAS = {
    SMS: { title: "SMS", sub: "Cellular Text & OTPs", icon: "📩" },
    WhatsApp: { title: "WhatsApp", sub: "Messenger Chats & Groups", icon: "💬" },
    Telegram: { title: "Telegram", sub: "Channels, Bots & Files", icon: "✈️" }
};

function syncMsgAppUI(val) {
    const sel = document.getElementById("msg-input-app");
    if (sel && sel.value !== val) sel.value = val;

    const meta = MSG_APP_METAS[val] || MSG_APP_METAS.SMS;
    const label = document.getElementById("msg-app-label");
    const sub = document.getElementById("msg-app-sub");
    const icon = document.getElementById("msg-app-icon");

    if (label) label.innerText = meta.title;
    if (sub) sub.innerText = meta.sub;
    if (icon) icon.innerText = meta.icon;

    ["sms", "whatsapp", "telegram"].forEach(k => {
        const isTarget = (val.toLowerCase() === k);
        const opt = document.getElementById(`opt-msg-${k}`);
        const chip = document.getElementById(`chip-msg-${k}`);
        if (opt) opt.classList.toggle("selected", isTarget);
        if (chip) chip.classList.toggle("active", isTarget);
    });
}

function selectMsgApp(val) {
    syncMsgAppUI(val);
    closeMsgAppModal();
    if (navigator.vibrate) {
        try { navigator.vibrate(25); } catch(e) {}
    }
}

function openMsgAppModal() {
    const m = document.getElementById("modal-msg-app-picker");
    if (m) {
        m.style.setProperty("display", "flex", "important");
        m.classList.add("open");
    }
    const curVal = document.getElementById("msg-input-app")?.value || "SMS";
    syncMsgAppUI(curVal);
}

function closeMsgAppModal() {
    const m = document.getElementById("modal-msg-app-picker");
    if (m) {
        m.style.setProperty("display", "none", "important");
        m.classList.remove("open");
    }
}

// 3. LINK INSPECTOR APP CONTROLLER
const LINK_APP_METAS = {
    WhatsApp: { title: "WhatsApp", sub: "Messenger Chats", icon: "💬" },
    Telegram: { title: "Telegram", sub: "Channels & Bots", icon: "✈️" },
    Chrome: { title: "Google Chrome", sub: "Web Browser", icon: "🌐" },
    SMS: { title: "SMS", sub: "Text Message Links", icon: "📩" },
    Instagram: { title: "Instagram", sub: "Bio & DM Links", icon: "📷" }
};

function syncLinkAppUI(val) {
    const sel = document.getElementById("link-check-app");
    if (sel && sel.value !== val) sel.value = val;

    const meta = LINK_APP_METAS[val] || LINK_APP_METAS.WhatsApp;
    const label = document.getElementById("link-app-label");
    const sub = document.getElementById("link-app-sub");
    const icon = document.getElementById("link-app-icon");

    if (label) label.innerText = meta.title;
    if (sub) sub.innerText = meta.sub;
    if (icon) icon.innerText = meta.icon;

    ["whatsapp", "telegram", "chrome", "sms", "instagram"].forEach(k => {
        const isTarget = (val.toLowerCase() === k);
        const opt = document.getElementById(`opt-link-${k}`);
        const chip = document.getElementById(`chip-link-${k}`);
        if (opt) opt.classList.toggle("selected", isTarget);
        if (chip) chip.classList.toggle("active", isTarget);
    });
}

function selectLinkApp(val) {
    syncLinkAppUI(val);
    closeLinkAppModal();
    if (navigator.vibrate) {
        try { navigator.vibrate(25); } catch(e) {}
    }
}

function openLinkAppModal() {
    const m = document.getElementById("modal-link-app-picker");
    if (m) {
        m.style.setProperty("display", "flex", "important");
        m.classList.add("open");
    }
    const curVal = document.getElementById("link-check-app")?.value || "WhatsApp";
    syncLinkAppUI(curVal);
}

function closeLinkAppModal() {
    const m = document.getElementById("modal-link-app-picker");
    if (m) {
        m.style.setProperty("display", "none", "important");
        m.classList.remove("open");
    }
}

window.syncDownloadSourceUI = syncDownloadSourceUI;
window.selectDownloadSource = selectDownloadSource;
window.openDownloadSourceModal = openDownloadSourceModal;
window.closeDownloadSourceModal = closeDownloadSourceModal;

window.syncMsgAppUI = syncMsgAppUI;
window.selectMsgApp = selectMsgApp;
window.openMsgAppModal = openMsgAppModal;
window.closeMsgAppModal = closeMsgAppModal;

window.syncLinkAppUI = syncLinkAppUI;
window.selectLinkApp = selectLinkApp;
window.openLinkAppModal = openLinkAppModal;
window.closeLinkAppModal = closeLinkAppModal;

// ============================================================
// FAMILY SAFETY GUARDIAN ACTIONS
// ============================================================
function broadcastFamilyAlert() {
    if (navigator.vibrate) try { navigator.vibrate([30, 50, 30]); } catch(e) {}
    showToast("📢 Scam alert broadcasted to Dad, Mom & Aarav: 'Electricity Bill SMS Scam active in your area!'");
}

function emergencyFamilyLock() {
    if (navigator.vibrate) try { navigator.vibrate(50); } catch(e) {}
    showToast("🔒 Emergency Banking Freeze activated across all 4 family companion devices.");
}

function openAddFamilyMemberModal() {
    showToast("📱 Generating Pairing QR code & Invitation Link for new family device...");
}

function openDadScamModal() {
    const modal = document.getElementById("email-modal");
    const subj = document.getElementById("modal-email-subject");
    const body = document.getElementById("modal-email-body");
    const firewall = document.getElementById("modal-email-firewall");
    if (subj) subj.innerText = "🚨 Dad's Intercepted Incident: SBI KYC Expiry Scam";
    if (body) {
        body.innerHTML = `
            <div style="background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.35); padding: 14px; border-radius: 12px; margin-bottom: 14px;">
                <div style="font-weight: 700; color: var(--accent-rose); font-size: 14px; margin-bottom: 4px;">Intercepted on Rajesh's Samsung Galaxy S24</div>
                <div style="font-size: 12px; color: var(--text-secondary);">Sender: support@sbi-kyc-renewal.top (Spoofed Bank Header)</div>
            </div>
            <p><strong>Message:</strong> Dear Customer, your SBI account 4589XXXX2109 has been suspended due to pending KYC. Tap http://sbi-kyc-update-login.com to avoid permanent account block.</p>
            <div style="margin-top: 14px; padding: 10px; background: rgba(16, 185, 129, 0.1); border-radius: 8px; color: var(--accent-green); font-size: 12px; font-weight: 600;">
                ✓ VeristasOS Action: Phishing form blocked before submission. Dad's NetBanking credentials secured.
            </div>
        `;
    }
    if (firewall) firewall.innerHTML = "";
    if (modal) {
        modal.style.setProperty("display", "flex", "important");
        modal.classList.add("open");
    }
}

function runFamilyAudit(name) {
    if (navigator.vibrate) try { navigator.vibrate(25); } catch(e) {}
    showToast(`✓ Running deep security audit on ${name}'s device... All 42 permissions safe.`);
}

function viewChildMonitoredLinks() {
    showToast("🎮 Child Device: 2 links safely monitored (Roblox mod APK & Discord invite). No malware found.");
}

function toggleSeniorFromFamily() {
    toggleSeniorMode();
}

function pingFamilyDevice(name) {
    if (navigator.vibrate) try { navigator.vibrate(20); } catch(e) {}
    showToast(`📡 Ping sent to ${name}'s device. Status: ONLINE & ACTIVE DEFENSE.`);
}

window.broadcastFamilyAlert = broadcastFamilyAlert;
window.emergencyFamilyLock = emergencyFamilyLock;
window.openAddFamilyMemberModal = openAddFamilyMemberModal;
window.openDadScamModal = openDadScamModal;
window.runFamilyAudit = runFamilyAudit;
window.viewChildMonitoredLinks = viewChildMonitoredLinks;
window.toggleSeniorFromFamily = toggleSeniorFromFamily;
window.pingFamilyDevice = pingFamilyDevice;


// ============================================================
// DEEPSHIELD DEEPFAKE DETECTION LAB (PROJECT-007 INTEGRATION)
// ============================================================

let _lastDeepfakeImageResult = null;
let _lastDeepfakeVideoResult = null;

function switchDeepfakeSubtab(mode) {
    const imgPanel = document.getElementById("df-panel-image");
    const vidPanel = document.getElementById("df-panel-video");
    const btnImg = document.getElementById("df-tab-btn-image");
    const btnVid = document.getElementById("df-tab-btn-video");

    if (mode === "video") {
        if (imgPanel) imgPanel.style.display = "none";
        if (vidPanel) vidPanel.style.display = "block";
        if (btnImg) btnImg.classList.remove("active");
        if (btnVid) btnVid.classList.add("active");
    } else {
        if (imgPanel) imgPanel.style.display = "block";
        if (vidPanel) vidPanel.style.display = "none";
        if (btnImg) btnImg.classList.add("active");
        if (btnVid) btnVid.classList.remove("active");
    }
}

async function refreshDeepfakeStatus() {
    const badge = document.getElementById("deepfake-engine-badge");
    const dlBtn = document.getElementById("btn-deepfake-download-model");
    const homeStatus = document.getElementById("stat-home-deepfake-status");

    try {
        const res = await fetch(`${API_BASE}/api/deepfake/status`);
        const data = await res.json();
        if (data.weights_present && data.torch_available) {
            if (badge) {
                badge.className = "badge badge-green";
                badge.innerText = `🟢 ${data.model_name} (${(data.device || "cpu").toUpperCase()})`;
            }
            if (dlBtn) dlBtn.style.display = "none";
            if (homeStatus) homeStatus.innerText = "EfficientNet-B0 · Ready";
        } else {
            if (badge) {
                badge.className = "badge badge-amber";
                badge.innerText = "🟡 Forensic + FFT Fallback (Weights Optional)";
            }
            if (dlBtn) dlBtn.style.display = "inline-flex";
            if (homeStatus) homeStatus.innerText = "Forensic + FFT Mode";
        }
    } catch (err) {
        if (badge) {
            badge.className = "badge badge-rose";
            badge.innerText = "🔴 Engine Offline";
        }
    }
}

async function downloadDeepfakeModel() {
    const dlBtn = document.getElementById("btn-deepfake-download-model");
    if (dlBtn) {
        dlBtn.disabled = true;
        dlBtn.innerText = "⏳ Downloading (~16 MB)...";
    }
    try {
        const res = await fetch(`${API_BASE}/api/deepfake/download-model`, { method: "POST" });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Download failed");
        showToast("✅ DeepShield EfficientNet-B0 weights downloaded and ready!");
        await refreshDeepfakeStatus();
    } catch (err) {
        showToast(`❌ Model download failed: ${err.message}`);
        if (dlBtn) {
            dlBtn.disabled = false;
            dlBtn.innerText = "⬇️ Download Neural Weights (16 MB)";
        }
    }
}

function _dfImageParams() {
    const gradcam = document.getElementById("df-img-gradcam")?.checked ?? true;
    const cropFace = document.getElementById("df-img-crop-face")?.checked ?? false;
    const alpha = document.getElementById("df-img-alpha")?.value ?? "0.5";
    return `gradcam=${gradcam}&alpha=${encodeURIComponent(alpha)}&crop_face=${cropFace}`;
}

async function runDeepfakeDemoImage(sampleType) {
    const outEl = document.getElementById("df-image-output");
    if (outEl) outEl.innerHTML = `<div class="card-panel" style="text-align:center; padding:28px;">⏳ Running DeepShield EfficientNet-B0 + Grad-CAM on ${escapeHtml(sampleType)} demo...</div>`;
    try {
        const res = await fetch(`${API_BASE}/api/deepfake/demo/${encodeURIComponent(sampleType)}?${_dfImageParams()}`, {
            method: "POST",
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Demo inference failed");
        _lastDeepfakeImageResult = data;
        renderDeepfakeImageResult(data);
    } catch (err) {
        if (outEl) outEl.innerHTML = `<div class="card-panel" style="color:var(--accent-rose);">❌ Error: ${escapeHtml(err.message)}</div>`;
    }
}

async function runDeepfakeImageUpload() {
    const fileInput = document.getElementById("df-image-input");
    const outEl = document.getElementById("df-image-output");
    if (!fileInput || !fileInput.files || !fileInput.files[0]) {
        showToast("Please select an image file first (or try a Demo Sample).");
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    if (outEl) outEl.innerHTML = `<div class="card-panel" style="text-align:center; padding:28px;">⏳ Analyzing image with DeepShield EfficientNet-B0 + Grad-CAM...</div>`;
    try {
        const res = await fetch(`${API_BASE}/api/deepfake/analyze-image?${_dfImageParams()}`, {
            method: "POST",
            body: formData,
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Image analysis failed");
        _lastDeepfakeImageResult = data;
        renderDeepfakeImageResult(data);
    } catch (err) {
        if (outEl) outEl.innerHTML = `<div class="card-panel" style="color:var(--accent-rose);">❌ Error: ${escapeHtml(err.message)}</div>`;
    }
}

function _dfBadgeStyle(displayLabel) {
    if (displayLabel === "Real") return { bg: "rgba(16,185,129,0.14)", border: "#10b981", color: "#10b981", icon: "✅" };
    if (displayLabel === "Fake") return { bg: "rgba(239,68,68,0.14)", border: "#ef4444", color: "#ef4444", icon: "🚨" };
    return { bg: "rgba(245,158,11,0.14)", border: "#f59e0b", color: "#f59e0b", icon: "⚠️" };
}

function renderDeepfakeImageResult(data) {
    const outEl = document.getElementById("df-image-output");
    if (!outEl) return;

    const st = _dfBadgeStyle(data.display_label);
    const realPct = (Number(data.prob_real || 0) * 100).toFixed(1);
    const fakePct = (Number(data.prob_fake || 0) * 100).toFixed(1);
    const confPct = (Number(data.confidence || 0) * 100).toFixed(1);
    const fw = data.trust_firewall || { decision: "ALLOW", risk_level: "LOW" };

    const faceBannerColor = data.face_count === 0 ? "var(--accent-amber)" : (data.face_count >= 1 ? "var(--accent-green)" : "var(--text-muted)");
    const focusHtml = data.focus_stats
        ? `<div style="font-size:11.5px; color:var(--text-muted); margin-top:6px;">Mean Grad-CAM focus: <b>${(data.focus_stats.mean_focus * 100).toFixed(1)}%</b> · High-activation area: <b>${data.focus_stats.high_focus_pct}%</b></div>`
        : "";

    outEl.innerHTML = `
        <div class="card-panel" style="border-left: 4px solid ${st.border};">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:14px;">
                <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                    <span style="font-size:24px;">${st.icon}</span>
                    <div>
                        <div style="font-size:18px; font-weight:800; color:${st.color};">${escapeHtml(data.display_label)} (${confPct}% Strength)</div>
                        <div style="font-size:12px; color:var(--text-secondary);">Real likelihood ${realPct}% · Fake likelihood ${fakePct}% · Clarity: <b>${escapeHtml(data.clarity || "")}</b></div>
                    </div>
                </div>
                <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
                    <span class="badge" style="background:${st.bg}; color:${st.color}; border:1px solid ${st.border};">Trust Gate: ${escapeHtml(fw.decision)}</span>
                    <span style="font-size:11.5px; color:var(--text-muted);">⏱️ ${data.inference_time_ms} ms</span>
                </div>
            </div>

            <div style="margin-bottom:12px;">
                <div style="height:10px; border-radius:999px; background:rgba(255,255,255,0.08); overflow:hidden; display:flex;">
                    <div style="width:${realPct}%; background:#10b981;" title="Real ${realPct}%"></div>
                    <div style="width:${fakePct}%; background:#ef4444;" title="Fake ${fakePct}%"></div>
                </div>
            </div>

            <div style="font-size:12.5px; padding:10px 12px; border-radius:10px; background:rgba(255,255,255,0.04); border:1px solid var(--border-color); color:${faceBannerColor}; margin-bottom:14px;">
                👤 <b>Face Check:</b> ${escapeHtml(data.face_status || "")}
            </div>

            ${data.display_label === "Uncertain" ? `
                <div style="font-size:12.5px; padding:10px 12px; border-radius:10px; background:rgba(245,158,11,0.12); border:1px solid rgba(245,158,11,0.35); color:#fbbf24; margin-bottom:14px;">
                    ⚠️ Score is in the borderline zone (40–60%). Low lighting, compression, or non-face framing can reduce certainty. Check the Grad-CAM heatmap below.
                </div>
            ` : ""}

            <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:14px; margin-bottom:14px;">
                <div style="background:rgba(0,0,0,0.2); padding:10px; border-radius:10px; border:1px solid var(--border-color); text-align:center;">
                    <div style="font-size:12px; font-weight:700; margin-bottom:8px;">Original Input (${data.dimensions?.width || "?"}×${data.dimensions?.height || "?"})</div>
                    ${data.original_preview_b64 ? `<img src="${data.original_preview_b64}" style="max-width:100%; max-height:260px; border-radius:8px; object-fit:contain;">` : ""}
                </div>
                ${data.gradcam_overlay_b64 ? `
                <div style="background:rgba(0,0,0,0.2); padding:10px; border-radius:10px; border:1px solid var(--border-color); text-align:center;">
                    <div style="font-size:12px; font-weight:700; margin-bottom:8px;">Grad-CAM Suspicious Regions</div>
                    <img src="${data.gradcam_overlay_b64}" style="max-width:100%; max-height:260px; border-radius:8px; object-fit:contain;">
                    <div style="font-size:11px; color:var(--text-muted); margin-top:6px;">🔵 Low contribution → 🔴 High suspicion focus</div>
                    ${focusHtml}
                </div>` : ""}
                ${data.fft_spectrum_b64 ? `
                <div style="background:rgba(0,0,0,0.2); padding:10px; border-radius:10px; border:1px solid var(--border-color); text-align:center;">
                    <div style="font-size:12px; font-weight:700; margin-bottom:8px;">2D FFT Frequency Spectrum</div>
                    <img src="${data.fft_spectrum_b64}" style="max-width:100%; max-height:260px; border-radius:8px; object-fit:contain;">
                    <div style="font-size:11px; color:var(--text-muted); margin-top:6px;">High-freq ratio: <b>${(Number(data.high_freq_ratio || 0) * 100).toFixed(1)}%</b></div>
                </div>` : ""}
            </div>

            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; padding-top:10px; border-top:1px solid var(--border-color);">
                <div style="font-size:11.5px; color:var(--text-muted);">
                    Guide: <b>90%+</b> likely authentic · <b>60–90%</b> probably real · <b>40–60%</b> borderline · <b>&lt;40%</b> likely deepfake
                </div>
                <div style="display:flex; gap:8px; flex-wrap:wrap;">
                    <button class="quick-btn" onclick="copyDeepfakeSummary('image')">📋 Copy Summary</button>
                    <button class="quick-btn" onclick="downloadDeepfakeHtmlReport('image')">📄 Download Forensic Report</button>
                </div>
            </div>
        </div>
    `;
}

async function runDeepfakeDemoVideo() {
    const outEl = document.getElementById("df-video-output");
    const numFrames = Math.min(8, Number(document.getElementById("df-vid-frames")?.value || 8));
    const gradcam = document.getElementById("df-vid-gradcam")?.checked ?? true;
    if (outEl) outEl.innerHTML = `<div class="card-panel" style="text-align:center; padding:28px;">⏳ Building & analyzing 8-frame demo video clip...</div>`;

    try {
        const res = await fetch(`${API_BASE}/api/deepfake/demo-video?num_frames=${numFrames}&gradcam=${gradcam}`, {
            method: "POST",
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Demo video failed");
        _lastDeepfakeVideoResult = data;
        renderDeepfakeVideoResult(data);
    } catch (err) {
        if (outEl) outEl.innerHTML = `<div class="card-panel" style="color:var(--accent-rose);">❌ Error: ${escapeHtml(err.message)}</div>`;
    }
}

async function runDeepfakeVideoUpload() {
    const fileInput = document.getElementById("df-video-input");
    const outEl = document.getElementById("df-video-output");
    if (!fileInput || !fileInput.files || !fileInput.files[0]) {
        showToast("Please select a video file first (or click Try Demo Video).");
        return;
    }

    const numFrames = Number(document.getElementById("df-vid-frames")?.value || 16);
    const gradcam = document.getElementById("df-vid-gradcam")?.checked ?? true;
    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    if (outEl) outEl.innerHTML = `<div class="card-panel" style="text-align:center; padding:28px;">⏳ Sampling ${numFrames} frames & running DeepShield EfficientNet-B0...</div>`;
    try {
        const res = await fetch(`${API_BASE}/api/deepfake/analyze-video?num_frames=${numFrames}&gradcam=${gradcam}`, {
            method: "POST",
            body: formData,
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Video analysis failed");
        _lastDeepfakeVideoResult = data;
        renderDeepfakeVideoResult(data);
    } catch (err) {
        if (outEl) outEl.innerHTML = `<div class="card-panel" style="color:var(--accent-rose);">❌ Error: ${escapeHtml(err.message)}</div>`;
    }
}

function _buildTimelineSvg(frameResults) {
    if (!frameResults || frameResults.length === 0) return "";
    const w = 640, h = 150, pad = 24;
    const n = frameResults.length;
    const pts = frameResults.map((r, i) => {
        const x = n === 1 ? w / 2 : pad + (i / (n - 1)) * (w - pad * 2);
        const y = h - pad - Number(r.prob_real || 0) * (h - pad * 2);
        return { x, y, r };
    });
    const polyline = pts.map(p => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
    const midY = (h / 2).toFixed(1);
    const dots = pts.map(p => {
        const c = p.r.prob_real >= 0.5 ? "#10b981" : "#ef4444";
        return `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="4" fill="${c}"><title>Frame ${p.r.frame_idx}: ${(p.r.prob_real * 100).toFixed(1)}% Real</title></circle>`;
    }).join("");

    return `
        <svg viewBox="0 0 ${w} ${h}" style="width:100%; height:150px; background:rgba(0,0,0,0.22); border-radius:10px; border:1px solid var(--border-color);">
            <line x1="${pad}" y1="${midY}" x2="${w - pad}" y2="${midY}" stroke="#f59e0b" stroke-dasharray="5,5" stroke-width="1.2" opacity="0.7"/>
            <text x="${pad + 4}" y="${Number(midY) - 5}" fill="#f59e0b" font-size="10">50% Borderline Threshold</text>
            <polyline fill="none" stroke="#00f0ff" stroke-width="2.2" points="${polyline}"/>
            ${dots}
        </svg>
    `;
}

function renderDeepfakeVideoResult(data) {
    const outEl = document.getElementById("df-video-output");
    if (!outEl) return;

    const st = _dfBadgeStyle(data.display_label);
    const realPct = (Number(data.prob_real || 0) * 100).toFixed(1);
    const fakePct = (Number(data.prob_fake || 0) * 100).toFixed(1);
    const fw = data.trust_firewall || { decision: "ALLOW" };

    const suspiciousHtml = (data.suspicious_frames || []).map(f => `
        <div style="background:rgba(0,0,0,0.2); padding:10px; border-radius:10px; border:1px solid var(--border-color);">
            <div style="font-size:11.5px; font-weight:700; margin-bottom:6px; color:${f.prob_real >= 0.5 ? '#10b981' : '#ef4444'};">
                Frame #${f.frame_idx} (${f.timestamp_sec}s) · Real ${(f.prob_real * 100).toFixed(1)}%
            </div>
            <div style="display:grid; grid-template-columns:${f.gradcam_overlay_b64 ? '1fr 1fr' : '1fr'}; gap:6px;">
                <img src="${f.thumbnail_b64}" style="width:100%; border-radius:6px; object-fit:cover;">
                ${f.gradcam_overlay_b64 ? `<img src="${f.gradcam_overlay_b64}" style="width:100%; border-radius:6px; object-fit:cover;">` : ""}
            </div>
        </div>
    `).join("");

    const rowsHtml = (data.frame_results || []).map(r => `
        <tr style="border-bottom:1px solid rgba(255,255,255,0.06);">
            <td style="padding:6px 8px;">#${r.frame_idx}</td>
            <td style="padding:6px 8px;">${r.timestamp_sec}s</td>
            <td style="padding:6px 8px; color:${r.label === 'Real' ? '#10b981' : '#ef4444'}; font-weight:700;">${escapeHtml(r.display_label)}</td>
            <td style="padding:6px 8px;">${(r.prob_real * 100).toFixed(1)}%</td>
            <td style="padding:6px 8px;">${r.face_count >= 0 ? r.face_count : "—"}</td>
        </tr>
    `).join("");

    outEl.innerHTML = `
        <div class="card-panel" style="border-left: 4px solid ${st.border};">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:14px;">
                <div style="display:flex; align-items:center; gap:10px;">
                    <span style="font-size:24px;">${st.icon}</span>
                    <div>
                        <div style="font-size:18px; font-weight:800; color:${st.color};">${escapeHtml(data.display_label)} Video Verdict</div>
                        <div style="font-size:12px; color:var(--text-secondary);">
                            Avg Real: <b>${realPct}%</b> · Avg Fake: <b>${fakePct}%</b> · Real frames: <b>${data.real_frames}/${data.frames_analyzed}</b>
                        </div>
                    </div>
                </div>
                <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
                    <span class="badge" style="background:${st.bg}; color:${st.color}; border:1px solid ${st.border};">Trust Gate: ${escapeHtml(fw.decision)}</span>
                    <span style="font-size:11.5px; color:var(--text-muted);">⏱️ ${data.inference_time_ms} ms</span>
                </div>
            </div>

            <div style="margin-bottom:14px;">
                <div style="font-size:12.5px; font-weight:700; margin-bottom:6px;">📈 Frame-by-Frame Authenticity Timeline (P(Real))</div>
                ${_buildTimelineSvg(data.frame_results)}
            </div>

            ${suspiciousHtml ? `
                <div style="margin-bottom:14px;">
                    <div style="font-size:12.5px; font-weight:700; margin-bottom:8px;">🔍 Most Suspicious Sampled Frames (Original vs Grad-CAM)</div>
                    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:10px;">
                        ${suspiciousHtml}
                    </div>
                </div>
            ` : ""}

            <details style="margin-bottom:12px;">
                <summary style="cursor:pointer; font-size:12.5px; font-weight:700; color:var(--accent-cyan);">View all ${data.frames_analyzed} sampled frames</summary>
                <div style="overflow-x:auto; margin-top:8px;">
                    <table style="width:100%; border-collapse:collapse; font-size:12px; text-align:left;">
                        <thead>
                            <tr style="border-bottom:1px solid var(--border-color); color:var(--text-muted);">
                                <th style="padding:6px 8px;">Frame</th>
                                <th style="padding:6px 8px;">Time</th>
                                <th style="padding:6px 8px;">Verdict</th>
                                <th style="padding:6px 8px;">P(Real)</th>
                                <th style="padding:6px 8px;">Faces</th>
                            </tr>
                        </thead>
                        <tbody>${rowsHtml}</tbody>
                    </table>
                </div>
            </details>

            <div style="display:flex; gap:8px; flex-wrap:wrap; padding-top:10px; border-top:1px solid var(--border-color);">
                <button class="quick-btn" onclick="copyDeepfakeSummary('video')">📋 Copy Summary</button>
                <button class="quick-btn" onclick="downloadDeepfakeHtmlReport('video')">📄 Download Forensic Report</button>
            </div>
        </div>
    `;
}

function copyDeepfakeSummary(kind) {
    const data = kind === "video" ? _lastDeepfakeVideoResult : _lastDeepfakeImageResult;
    if (!data) return;
    const conf = (Number(data.confidence || 0) * 100).toFixed(1);
    const realPct = (Number(data.prob_real || 0) * 100).toFixed(1);
    const extra = kind === "video" ? ` · ${data.frames_analyzed} frames` : "";
    const text = `VeristasOS DeepShield: ${data.display_label} · ${conf}% strength · Realness=${realPct}%${extra}`;
    if (navigator.clipboard) {
        navigator.clipboard.writeText(text).then(() => showToast("📋 Summary copied to clipboard!"));
    } else {
        showToast(text);
    }
}

function downloadDeepfakeHtmlReport(kind) {
    const data = kind === "video" ? _lastDeepfakeVideoResult : _lastDeepfakeImageResult;
    if (!data) return;
    const htmlDoc = `<!DOCTYPE html><html><head><meta charset="utf-8"><title>VeristasOS DeepShield Forensic Report</title>
<style>body{font-family:system-ui,sans-serif;max-width:860px;margin:28px auto;padding:20px;color:#0f172a;background:#f8fafc}
.card{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:24px}img{max-width:100%;border-radius:8px;border:1px solid #cbd5e1}</style></head>
<body><div class="card"><h1>VeristasOS DeepShield Forensic Report</h1>
<p><b>File:</b> ${escapeHtml(data.filename || "")} | <b>Model:</b> ${escapeHtml(data.model || "")} | <b>Generated:</b> ${new Date().toISOString()}</p>
<h2>Verdict: ${escapeHtml(data.display_label)} (P(Real): ${(data.prob_real * 100).toFixed(1)}%, P(Fake): ${(data.prob_fake * 100).toFixed(1)}%)</h2>
<p>${escapeHtml(data.explanation || "")}</p>
${data.original_preview_b64 ? `<h3>Original Image</h3><img src="${data.original_preview_b64}" width="320">` : ""}
${data.gradcam_overlay_b64 ? `<h3>Grad-CAM Overlay</h3><img src="${data.gradcam_overlay_b64}" width="320">` : ""}
${data.fft_spectrum_b64 ? `<h3>2D FFT Spectrum</h3><img src="${data.fft_spectrum_b64}" width="260">` : ""}
</div></body></html>`;
    const blob = new Blob([htmlDoc], { type: "text/html" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `veristasos_deepfake_report_${Date.now()}.html`;
    a.click();
}

window.switchDeepfakeSubtab = switchDeepfakeSubtab;
window.refreshDeepfakeStatus = refreshDeepfakeStatus;
window.downloadDeepfakeModel = downloadDeepfakeModel;
window.runDeepfakeDemoImage = runDeepfakeDemoImage;
window.runDeepfakeImageUpload = runDeepfakeImageUpload;
window.runDeepfakeDemoVideo = runDeepfakeDemoVideo;
window.runDeepfakeVideoUpload = runDeepfakeVideoUpload;
window.copyDeepfakeSummary = copyDeepfakeSummary;
window.downloadDeepfakeHtmlReport = downloadDeepfakeHtmlReport;
