import { api, getToken, setToken } from "./api.js";
import { esc, icon, initials, toast } from "./ui.js";
import { renderAuth } from "./views/auth.js";
import { ADMIN_NAV, renderAdminView } from "./views/admin.js";
import { DOCTOR_NAV, renderDoctorView } from "./views/doctor.js";
import { PATIENT_NAV, renderPatientView } from "./views/patient.js";
import { RECEPTIONIST_NAV, renderReceptionistView } from "./views/receptionist.js";

const ROLE_CONFIG = {
  patient: { title: "Patient Portal", nav: PATIENT_NAV, render: renderPatientView },
  doctor: { title: "Doctor Dashboard", nav: DOCTOR_NAV, render: renderDoctorView },
  receptionist: { title: "Receptionist Dashboard", nav: RECEPTIONIST_NAV, render: renderReceptionistView },
  admin: { title: "Admin Dashboard", nav: ADMIN_NAV, render: renderAdminView },
};

const appEl = document.getElementById("app");
let currentUser = null;
let currentTab = "overview";

function renderShell() {
  const cfg = ROLE_CONFIG[currentUser.role] || ROLE_CONFIG.patient;
  const activeItem = cfg.nav.find((n) => n.id === currentTab) || cfg.nav[0];
  currentTab = activeItem.id;

  function openAccountModal(title) {
    const modalRoot = document.getElementById("modal-root");
    if (!modalRoot) return;
    modalRoot.innerHTML = `
      <div class="modal-backdrop" id="account-modal-backdrop">
        <div class="modal" role="dialog" aria-modal="true" aria-labelledby="account-modal-title">
          <div class="modal-header">
            <h3 id="account-modal-title">${esc(title)}</h3>
            <button class="modal-close" id="account-modal-close" aria-label="Close">&times;</button>
          </div>
          <div class="modal-body">
            <div class="account-modal-profile">
              <div class="avatar">${esc(initials(currentUser.full_name))}</div>
              <div>
                <div class="account-modal-name">${esc(currentUser.full_name)}</div>
                <div class="account-modal-role">${esc(currentUser.role)}</div>
              </div>
            </div>
            <div class="info-grid">
              <div class="info-item"><span>Email</span><strong>${esc(currentUser.email)}</strong></div>
              <div class="info-item"><span>Role</span><strong>${esc(currentUser.role)}</strong></div>
            </div>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" id="account-modal-done">Close</button>
          </div>
        </div>
      </div>
    `;
    const close = () => { modalRoot.innerHTML = ""; };
    document.getElementById("account-modal-close")?.addEventListener("click", close);
    document.getElementById("account-modal-done")?.addEventListener("click", close);
    document.getElementById("account-modal-backdrop")?.addEventListener("click", (event) => {
      if (event.target.id === "account-modal-backdrop") close();
    });
  }

  appEl.innerHTML = `
    <div class="app-shell">
      <aside class="sidebar" id="sidebar">
        <div class="sidebar-brand">
          <div class="brand-mark dark">${icon("logo")}</div>
          <div>
            <div class="brand-name">MediDesk</div>
            <div class="brand-sub">${esc(cfg.title)}</div>
          </div>
        </div>

        <nav class="sidebar-nav">
          <div class="nav-section">Workspace</div>
          ${cfg.nav
            .map(
              (item) => `
              <button class="nav-item ${item.id === currentTab ? "active" : ""}" data-nav="${esc(item.id)}">
                <span class="nav-icon">${icon(item.icon)}</span>
                <span>${esc(item.label)}</span>
              </button>
            `
            )
            .join("")}
        </nav>

      </aside>

      <div class="main-area">
        <header class="topbar">
          <div class="topbar-left">
            <button class="mobile-menu-btn" id="menu-toggle" aria-label="Toggle menu">${icon("menu")}</button>
            <div>
              <h1 class="page-title">${esc(activeItem.label)}</h1>
              <div class="page-subtitle">${esc(cfg.title)} &bull; ${esc(currentUser.email)}</div>
            </div>
          </div>
          <div class="topbar-right">
            <button class="btn btn-secondary btn-sm" id="refresh-btn">Refresh</button>
            <a class="btn btn-ghost btn-sm" href="/docs" target="_blank" rel="noopener">API Docs</a>
            <div class="topbar-profile">
              <button class="topbar-profile-trigger" id="profile-trigger" aria-haspopup="menu" aria-expanded="false">
                <div class="avatar">${esc(initials(currentUser.full_name))}</div>
                <div class="user-meta">
                  <div class="user-name">${esc(currentUser.full_name)}</div>
                  <div class="user-role">${esc(currentUser.role)}</div>
                </div>
                <span class="profile-chevron" aria-hidden="true">⌄</span>
              </button>
              <div class="profile-dropdown" id="profile-dropdown" role="menu" hidden>
                <button type="button" class="profile-menu-item" data-profile-action="view" role="menuitem">
                  ${icon("user")}<span>View Profile</span>
                </button>
                <button type="button" class="profile-menu-item" data-profile-action="settings" role="menuitem">
                  ${icon("settings")}<span>Settings</span>
                </button>
                <div class="profile-menu-divider"></div>
                <button type="button" class="profile-menu-item profile-menu-danger" id="logout-btn" role="menuitem">
                  ${icon("logout")}<span>Logout</span>
                </button>
              </div>
            </div>
          </div>
        </header>

        <main class="content" id="view-content"></main>
      </div>
    </div>
  `;

  document.getElementById("menu-toggle")?.addEventListener("click", () => {
    document.getElementById("sidebar")?.classList.toggle("open");
  });

  document.querySelectorAll("[data-nav]").forEach((btn) => {
    btn.addEventListener("click", () => {
      currentTab = btn.dataset.nav;
      renderShell();
    });
  });

  document.getElementById("refresh-btn")?.addEventListener("click", () => renderActiveView());

  const profileTrigger = document.getElementById("profile-trigger");
  const profileDropdown = document.getElementById("profile-dropdown");
  profileTrigger?.addEventListener("click", (event) => {
    event.stopPropagation();
    const isOpen = !profileDropdown.hidden;
    profileDropdown.hidden = isOpen;
    profileTrigger.setAttribute("aria-expanded", String(!isOpen));
  });

  document.querySelectorAll("[data-profile-action]").forEach((button) => {
    button.addEventListener("click", () => {
      profileDropdown.hidden = true;
      profileTrigger.setAttribute("aria-expanded", "false");
      if (button.dataset.profileAction === "view") {
        if (currentUser.role === "patient" && cfg.nav.some((item) => item.id === "profile")) {
          currentTab = "profile";
          renderShell();
        } else {
          openAccountModal("View Profile");
        }
      } else {
        openAccountModal("Settings");
      }
    });
  });

  document.addEventListener("click", () => {
    if (profileDropdown) {
      profileDropdown.hidden = true;
      profileTrigger?.setAttribute("aria-expanded", "false");
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && profileDropdown) {
      profileDropdown.hidden = true;
      profileTrigger?.setAttribute("aria-expanded", "false");
    }
  });

  document.getElementById("logout-btn")?.addEventListener("click", () => {
    setToken(null);
    currentUser = null;
    currentTab = "overview";
    toast("Signed out", "info");
    showAuth();
  });

  renderActiveView();
}

function renderActiveView() {
  const cfg = ROLE_CONFIG[currentUser.role] || ROLE_CONFIG.patient;
  const contentEl = document.getElementById("view-content");
  if (contentEl) {
    cfg.render(contentEl, currentUser, currentTab, () => renderActiveView());
  }
}

function showAuth() {
  renderAuth(appEl, (user) => {
    currentUser = user;
    currentTab = "overview";
    renderShell();
  });
}

async function bootstrap() {
  if (!getToken()) {
    showAuth();
    return;
  }
  try {
    currentUser = await api("/api/auth/me");
    renderShell();
  } catch {
    setToken(null);
    showAuth();
  }
}

bootstrap();
