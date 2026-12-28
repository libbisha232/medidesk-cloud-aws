import { api } from "../api.js";
import { confirmDialog, esc, fmtDate, fmtDateTime, icon, statusBadge, toast } from "../ui.js";
import {
  openBookAppointmentModal,
  openUploadModal,
  renderFilesTable,
  wireFileActions,
} from "./shared.js";

export const PATIENT_NAV = [
  { id: "overview", label: "Overview", icon: "dashboard" },
  { id: "appointments", label: "Appointments", icon: "calendar" },
  { id: "records", label: "Medical Records", icon: "file" },
  { id: "files", label: "Documents & Labs", icon: "cloud" },
  { id: "profile", label: "My Profile", icon: "user" },
];

export async function renderPatientView(container, user, tab, rerender) {
  container.innerHTML = `<div class="spinner"></div>`;
  try {
    const [doctors, appointments, records, files, patient] = await Promise.all([
      api("/api/doctors"),
      api("/api/appointments"),
      api("/api/records"),
      api("/api/files"),
      user.patient_id ? api(`/api/patients/${user.patient_id}`) : Promise.resolve(null),
    ]);

    const upcoming = appointments.filter((a) => a.status === "scheduled" || a.status === "checked_in");

    if (tab === "overview") {
      container.innerHTML = `
        <div class="kpi-grid">
          <div class="kpi-card">
            <div><div class="kpi-label">Upcoming Visits</div><div class="kpi-value">${upcoming.length}</div><div class="kpi-note">Scheduled & checked in</div></div>
            <div class="kpi-icon teal">${icon("calendar")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">Medical Records</div><div class="kpi-value">${records.length}</div><div class="kpi-note">Visit summaries</div></div>
            <div class="kpi-icon blue">${icon("file")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">Uploaded Files</div><div class="kpi-value">${files.length}</div><div class="kpi-note">Stored in S3</div></div>
            <div class="kpi-icon purple">${icon("cloud")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">Blood Type</div><div class="kpi-value">${esc(patient?.blood_type || "—")}</div><div class="kpi-note">${esc(patient?.patient_code || "")}</div></div>
            <div class="kpi-icon green">${icon("user")}</div>
          </div>
        </div>

        <div class="grid-2">
          <div class="card">
            <div class="card-header">
              <div><h2 class="card-title">Upcoming Appointments</h2><p class="card-desc">Book or manage your scheduled visits</p></div>
              <button class="btn btn-primary btn-sm" id="pt-book-btn">${icon("plus")} Book Visit</button>
            </div>
            ${
              upcoming.length
                ? `
                  <div class="table-wrap">
                    <table>
                      <thead><tr><th>Doctor</th><th>Date</th><th>Status</th></tr></thead>
                      <tbody>
                        ${upcoming
                          .slice(0, 5)
                          .map(
                            (a) => `
                            <tr>
                              <td><div class="cell-primary">${esc(a.doctor_name)}</div><div class="cell-sub">${esc(a.specialty)}</div></td>
                              <td>${fmtDateTime(a.scheduled_at)}</td>
                              <td>${statusBadge(a.status)}</td>
                            </tr>
                          `
                          )
                          .join("")}
                      </tbody>
                    </table>
                  </div>
                `
                : `<div class="empty-state"><strong>No upcoming appointments</strong><span>Click "Book Visit" to schedule with an available doctor.</span></div>`
            }
          </div>

          <div class="card">
            <div class="card-header">
              <div><h2 class="card-title">Available Doctors</h2><p class="card-desc">Specialists currently on duty</p></div>
            </div>
            <div class="card-body">
              ${doctors
                .map(
                  (d) => `
                  <div style="display:flex;justify-content:space-between;align-items:center;padding:10px 0;border-bottom:1px solid var(--border);">
                    <div>
                      <div class="cell-primary">${esc(d.full_name)}</div>
                      <div class="cell-sub">${esc(d.specialty)} ${d.room_number ? `&bull; ${esc(d.room_number)}` : ""}</div>
                    </div>
                    <span class="badge ${d.is_available ? "badge-green" : "badge-slate"}">${d.is_available ? "Available" : "Away"}</span>
                  </div>
                `
                )
                .join("")}
            </div>
          </div>
        </div>
      `;
      document.getElementById("pt-book-btn")?.addEventListener("click", () =>
        openBookAppointmentModal({ doctors, fixedPatientId: user.patient_id, onDone: rerender })
      );
      return;
    }

    if (tab === "appointments") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">My Appointments</h2><p class="card-desc">View, book, or cancel your clinic visits</p></div>
            <button class="btn btn-primary btn-sm" id="pt-book-btn">${icon("plus")} Book Appointment</button>
          </div>
          ${
            appointments.length
              ? `
                <div class="table-wrap">
                  <table>
                    <thead><tr><th>Doctor</th><th>Date & Time</th><th>Queue #</th><th>Reason</th><th>Status</th><th>Action</th></tr></thead>
                    <tbody>
                      ${appointments
                        .map(
                          (a) => `
                          <tr>
                            <td><div class="cell-primary">${esc(a.doctor_name)}</div><div class="cell-sub">${esc(a.specialty)} &bull; ${esc(a.room_number || "TBD")}</div></td>
                            <td>${fmtDateTime(a.scheduled_at)}</td>
                            <td>${a.queue_number ? `<span class="queue-num">#${a.queue_number}</span>` : "—"}</td>
                            <td>${esc(a.reason || "—")}</td>
                            <td>${statusBadge(a.status)}</td>
                            <td>
                              ${
                                a.status === "scheduled"
                                  ? `<button class="btn btn-danger btn-sm" data-cancel-appt="${esc(a.id)}">Cancel</button>`
                                  : `<span class="cell-sub">—</span>`
                              }
                            </td>
                          </tr>
                        `
                        )
                        .join("")}
                    </tbody>
                  </table>
                </div>
              `
              : `<div class="empty-state"><strong>No appointments yet</strong><span>Book your first visit to get started.</span></div>`
          }
        </div>
      `;
      document.getElementById("pt-book-btn")?.addEventListener("click", () =>
        openBookAppointmentModal({ doctors, fixedPatientId: user.patient_id, onDone: rerender })
      );
      container.querySelectorAll("[data-cancel-appt]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          if (!(await confirmDialog("Cancel this appointment?"))) return;
          try {
            await api(`/api/appointments/${btn.dataset.cancelAppt}/status`, {
              method: "PATCH",
              body: { status: "cancelled" },
            });
            toast("Appointment cancelled", "success");
            rerender();
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
      return;
    }

    if (tab === "records") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">My Medical Records</h2><p class="card-desc">Diagnoses, prescriptions, and clinical visit notes</p></div>
          </div>
          ${
            records.length
              ? `
                <div class="card-body">
                  ${records
                    .map(
                      (r) => `
                      <div style="border:1px solid var(--border);border-radius:10px;padding:16px 18px;margin-bottom:12px;">
                        <div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:8px;">
                          <div>
                            <strong style="font-size:15px;">${esc(r.diagnosis)}</strong>
                            <div class="cell-sub">${esc(r.doctor_name)} &bull; ${esc(r.specialty)}</div>
                          </div>
                          <span class="badge badge-teal">${fmtDate(r.visit_date)}</span>
                        </div>
                        <div class="info-grid">
                          <div class="info-item"><span>Symptoms</span><strong>${esc(r.symptoms || "—")}</strong></div>
                          <div class="info-item"><span>Prescription</span><strong>${esc(r.prescription || "—")}</strong></div>
                        </div>
                        ${r.notes ? `<div class="cell-sub" style="margin-top:10px;"><strong>Notes:</strong> ${esc(r.notes)}</div>` : ""}
                      </div>
                    `
                    )
                    .join("")}
                </div>
              `
              : `<div class="empty-state"><strong>No medical records yet</strong><span>Records added by your doctor after a visit will appear here.</span></div>`
          }
        </div>
      `;
      return;
    }

    if (tab === "files") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Documents & Lab Reports</h2><p class="card-desc">Uploaded securely to LocalStack S3 with automated Lambda receipts</p></div>
            <button class="btn btn-primary btn-sm" id="pt-upload-btn">${icon("upload")} Upload Document</button>
          </div>
          ${renderFilesTable(files, { canDelete: false })}
        </div>
      `;
      document.getElementById("pt-upload-btn")?.addEventListener("click", () =>
        openUploadModal({ fixedPatientId: user.patient_id, onDone: rerender })
      );
      wireFileActions(container, rerender);
      return;
    }

    if (tab === "profile" && patient) {
      container.innerHTML = `
        <div class="card" style="max-width:720px;">
          <div class="card-header">
            <div><h2 class="card-title">My Profile</h2><p class="card-desc">Patient Code: ${esc(patient.patient_code)}</p></div>
          </div>
          <div class="card-body">
            <form id="pt-profile-form">
              <div class="form-grid">
                <div class="field"><label>Full Name</label><input class="input" id="pf-name" value="${esc(patient.full_name || "")}" /></div>
                <div class="field"><label>Phone</label><input class="input" id="pf-phone" value="${esc(patient.phone || "")}" /></div>
                <div class="field"><label>Date of Birth</label><input class="input" id="pf-dob" type="date" value="${esc(patient.date_of_birth || "")}" /></div>
                <div class="field">
                  <label>Blood Type</label>
                  <select class="select" id="pf-blood">
                    <option value="">Select</option>
                    ${["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
                      .map((b) => `<option value="${b}" ${patient.blood_type === b ? "selected" : ""}>${b}</option>`)
                      .join("")}
                  </select>
                </div>
                <div class="field full"><label>Allergies</label><input class="input" id="pf-allergies" value="${esc(patient.allergies || "")}" /></div>
                <div class="field full"><label>Emergency Contact</label><input class="input" id="pf-ec" value="${esc(patient.emergency_contact || "")}" /></div>
              </div>
              <button class="btn btn-primary" type="submit">Save Profile</button>
            </form>
          </div>
        </div>
      `;
      document.getElementById("pt-profile-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await api(`/api/patients/${patient.id}`, {
            method: "PUT",
            body: {
              full_name: document.getElementById("pf-name").value.trim() || null,
              phone: document.getElementById("pf-phone").value.trim() || null,
              date_of_birth: document.getElementById("pf-dob").value || null,
              blood_type: document.getElementById("pf-blood").value || null,
              allergies: document.getElementById("pf-allergies").value.trim() || null,
              emergency_contact: document.getElementById("pf-ec").value.trim() || null,
            },
          });
          toast("Profile updated", "success");
          rerender();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    }
  } catch (err) {
    container.innerHTML = `<div class="alert alert-error">${esc(err.message)}</div>`;
  }
}
