import { api, setToken } from "../api.js";
import { esc, icon, toast } from "../ui.js";

export function renderAuth(container, onAuthenticated) {
  let mode = "login";

  function draw() {
    container.innerHTML = `
      <div class="auth-shell">
        <section class="auth-hero">
          <div class="brand">
            <div class="brand-mark">${icon("logo")}</div>
            <div>
              <div class="brand-name">MediDesk Cloud</div>
              <div class="brand-sub">Clinic Management Platform</div>
            </div>
          </div>

          <div class="hero-body">
            <div class="hero-pill">Track A &bull; AWS LocalStack + PostgreSQL 16</div>
            <h1 class="hero-title">Modern care workflows for every role in the clinic.</h1>
            <p class="hero-text">
              A unified platform connecting patients, doctors, receptionists, and administrators
              with live appointment queues, electronic medical records, and S3-backed document processing.
            </p>
            <div class="hero-features">
              <div class="hero-feature">
                <strong>Patient Portal</strong>
                <span>Bookings, visit history, prescriptions & lab uploads</span>
              </div>
              <div class="hero-feature">
                <strong>Doctor Dashboard</strong>
                <span>Daily schedule, diagnoses & clinical record entry</span>
              </div>
              <div class="hero-feature">
                <strong>Receptionist Desk</strong>
                <span>Live check-in queue & fast patient registration</span>
              </div>
              <div class="hero-feature">
                <strong>Admin & Cloud Ops</strong>
                <span>Staff CRUD, S3 receipts, Lambda & system health</span>
              </div>
            </div>
          </div>

          <div class="hero-footer">
            <span>Role-Based Access Control (JWT)</span>
            <span>Automated Lambda File Receipts</span>
            <span><a href="/docs" style="color:#99f6e4">Swagger API Docs</a></span>
          </div>
        </section>

        <section class="auth-panel">
          <div class="auth-card">
            <div class="auth-tabs">
              <button class="auth-tab ${mode === "login" ? "active" : ""}" id="tab-login">Sign In</button>
              <button class="auth-tab ${mode === "register" ? "active" : ""}" id="tab-register">Patient Sign Up</button>
            </div>

            <div id="auth-error"></div>

            ${
              mode === "login"
                ? `
                  <h2 class="auth-title">Welcome back</h2>
                  <p class="auth-subtitle">Sign in to access your role-specific dashboard.</p>
                  <form id="login-form">
                    <div class="field">
                      <label for="login-email">Email Address</label>
                      <input class="input" id="login-email" type="email" required placeholder="you@medidesk.local" />
                    </div>
                    <div class="field">
                      <label for="login-password">Password</label>
                      <input class="input" id="login-password" type="password" required placeholder="••••••••" />
                    </div>
                    <button class="btn btn-primary btn-block" type="submit" id="login-submit">Sign In</button>
                  </form>
                `
                : `
                  <h2 class="auth-title">Create patient account</h2>
                  <p class="auth-subtitle">Book visits and access your medical records securely.</p>
                  <form id="register-form">
                    <div class="field">
                      <label for="reg-name">Full Name</label>
                      <input class="input" id="reg-name" required placeholder="Full name" />
                    </div>
                    <div class="field">
                      <label for="reg-email">Email Address</label>
                      <input class="input" id="reg-email" type="email" required placeholder="you@example.com" />
                    </div>
                    <div class="form-grid">
                      <div class="field">
                        <label for="reg-password">Password</label>
                        <input class="input" id="reg-password" type="password" minlength="6" required placeholder="Min 6 chars" />
                      </div>
                      <div class="field">
                        <label for="reg-phone">Phone</label>
                        <input class="input" id="reg-phone" placeholder="+251-911-..." />
                      </div>
                    </div>
                    <div class="form-grid">
                      <div class="field">
                        <label for="reg-dob">Date of Birth</label>
                        <input class="input" id="reg-dob" type="date" />
                      </div>
                      <div class="field">
                        <label for="reg-blood">Blood Type</label>
                        <select class="select" id="reg-blood">
                          <option value="">Select</option>
                          ${["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
                            .map((b) => `<option value="${b}">${b}</option>`)
                            .join("")}
                        </select>
                      </div>
                    </div>
                    <button class="btn btn-primary btn-block" type="submit" id="reg-submit">Create Account</button>
                  </form>
                `
            }
          </div>
        </section>
      </div>
    `;

    document.getElementById("tab-login")?.addEventListener("click", () => {
      mode = "login";
      draw();
    });
    document.getElementById("tab-register")?.addEventListener("click", () => {
      mode = "register";
      draw();
    });

    const errBox = document.getElementById("auth-error");
    const showErr = (msg) => {
      errBox.innerHTML = `<div class="alert alert-error">${esc(msg)}</div>`;
    };

    document.getElementById("login-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const submit = document.getElementById("login-submit");
      submit.disabled = true;
      errBox.innerHTML = "";
      try {
        const res = await api("/api/auth/login", {
          method: "POST",
          body: {
            email: document.getElementById("login-email").value.trim(),
            password: document.getElementById("login-password").value,
          },
        });
        setToken(res.access_token);
        toast(`Welcome back, ${res.user.full_name}`, "success");
        onAuthenticated(res.user);
      } catch (err) {
        showErr(err.message);
        submit.disabled = false;
      }
    });

    document.getElementById("register-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const submit = document.getElementById("reg-submit");
      submit.disabled = true;
      errBox.innerHTML = "";
      try {
        const res = await api("/api/auth/register", {
          method: "POST",
          body: {
            full_name: document.getElementById("reg-name").value.trim(),
            email: document.getElementById("reg-email").value.trim(),
            password: document.getElementById("reg-password").value,
            phone: document.getElementById("reg-phone").value.trim() || null,
            date_of_birth: document.getElementById("reg-dob").value || null,
            blood_type: document.getElementById("reg-blood").value || null,
          },
        });
        setToken(res.access_token);
        toast("Account created!", "success");
        onAuthenticated(res.user);
      } catch (err) {
        showErr(err.message);
        submit.disabled = false;
      }
    });
  }

  draw();
}
