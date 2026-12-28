import { api } from "../api.js";
import { confirmDialog, esc, fmtDateTime, icon, statusBadge, toast } from "../ui.js";
import {
  openBookAppointmentModal,
  openPatientHistoryModal,
  openPatientModal,
  openUploadModal,
  renderFilesTable,
  wireFileActions,
} from "./shared.js";

export const RECEPTIONIST_NAV = [
  { id: "overview", label: "Queue & Desk", icon: "queue" },
  { id: "appointments", label: "Appointments", icon: "calendar" },
  { id: "patients", label: "Patients", icon: "users" },
  { id: "files", label: "Documents (S3)", icon: "cloud" },
];

export async function renderReceptionistView(container, _user, tab, rerender) {
  container.innerHTML = `<div class="spinner"></div>`;
  try {
    const [summary, queueRes, appointments, patients, doctors, files] = await Promise.all([
      api("/api/dashboard/summary"),
      api("/api/dashboard/queue"),
      api("/api/appointments"),
      api("/api/patients"),
      api("/api/doctors"),
      api("/api/files"),
    ]);

    const patientMap = Object.fromEntries(patients.map((p) => [p.id, p.full_name || p.patient_code]));

    if (tab === "overview") {
      container.innerHTML = `
        <div class="kpi-grid">
          <div class="kpi-card">
            <div><div class="kpi-label">Active Queue</div><div class="kpi-value">${queueRes.waiting_count}</div><div class="kpi-note">Checked in & scheduled today</div></div>
            <div class="kpi-icon amber">${icon("queue")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">Checked In Today</div><div class="kpi-value">${summary.appointments_by_status.checked_in}</div><div class="kpi-note">Waiting for doctor</div></div>
            <div class="kpi-icon teal">${icon("calendar")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">Total Patients</div><div class="kpi-value">${summary.total_patients}</div><div class="kpi-note">Registered profiles</div></div>
            <div class="kpi-icon blue">${icon("users")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">Available Doctors</div><div class="kpi-value">${summary.doctors_available}/${summary.doctors_total}</div><div class="kpi-note">On duty</div></div>
            <div class="kpi-icon green">${icon("stethoscope")}</div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Live Receptionist Queue (${esc(queueRes.date)})</h2><p class="card-desc">Check patients in to assign automatic queue numbers</p></div>
            <div class="toolbar">
              <button class="btn btn-secondary btn-sm" id="rc-new-pat">${icon("plus")} New Patient</button>
              <button class="btn btn-primary btn-sm" id="rc-book-btn">${icon("plus")} Book Visit</button>
            </div>
          </div>
          ${
            queueRes.queue.length
              ? `
                <div class="table-wrap">
                  <table>
                    <thead><tr><th>Queue #</th><th>Patient</th><th>Doctor</th><th>Time</th><th>Status</th><th>Actions</th></tr></thead>
                    <tbody>
                      ${queueRes.queue
                        .map(
                          (a) => `
                          <tr>
                            <td>${a.queue_number ? `<span class="queue-num">#${a.queue_number}</span>` : `<span class="cell-sub">—</span>`}</td>
                            <td><div class="cell-primary">${esc(a.patient_name || a.patient_code)}</div><div class="cell-sub">${esc(a.patient_code)}</div></td>
                            <td><div class="cell-primary">${esc(a.doctor_name)}</div><div class="cell-sub">${esc(a.room_number || a.specialty)}</div></td>
                            <td>${fmtDateTime(a.scheduled_at)}</td>
                            <td>${statusBadge(a.status)}</td>
                            <td>
                              <div class="actions-cell">
                                ${a.status === "scheduled" ? `<button class="btn btn-primary btn-sm" data-status-id="${esc(a.id)}" data-status="checked_in">Check In</button>` : ""}
                                ${a.status === "checked_in" ? `<button class="btn btn-primary btn-sm" data-status-id="${esc(a.id)}" data-status="completed">Complete</button>` : ""}
                                <button class="btn btn-secondary btn-sm" data-status-id="${esc(a.id)}" data-status="no_show">No Show</button>
                                <button class="btn btn-danger btn-sm" data-status-id="${esc(a.id)}" data-status="cancelled">Cancel</button>
                              </div>
                            </td>
                          </tr>
                        `
                        )
                        .join("")}
                    </tbody>
                  </table>
                </div>
              `
              : `<div class="empty-state"><strong>Queue is clear for today</strong><span>Book a new appointment to add a patient to the queue.</span></div>`
          }
        </div>
      `;
      document.getElementById("rc-new-pat")?.addEventListener("click", () =>
        openPatientModal({ onDone: rerender })
      );
      document.getElementById("rc-book-btn")?.addEventListener("click", () =>
        openBookAppointmentModal({ doctors, patients, onDone: rerender })
      );
      wireStatusButtons(container, rerender);
      return;
    }

    if (tab === "appointments") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">All Appointments</h2><p class="card-desc">Book, check in, complete, or cancel visits</p></div>
            <button class="btn btn-primary btn-sm" id="rc-book-btn">${icon("plus")} Book Appointment</button>
          </div>
          ${
            appointments.length
              ? `
                <div class="table-wrap">
                  <table>
                    <thead><tr><th>Queue</th><th>Patient</th><th>Doctor</th><th>Date & Time</th><th>Status</th><th>Actions</th></tr></thead>
                    <tbody>
                      ${appointments
                        .map(
                          (a) => `
                          <tr>
                            <td>${a.queue_number ? `<span class="queue-num">#${a.queue_number}</span>` : "—"}</td>
                            <td><div class="cell-primary">${esc(a.patient_name || a.patient_code)}</div><div class="cell-sub">${esc(a.patient_code)}</div></td>
                            <td><div class="cell-primary">${esc(a.doctor_name)}</div><div class="cell-sub">${esc(a.specialty)}</div></td>
                            <td>${fmtDateTime(a.scheduled_at)}</td>
                            <td>${statusBadge(a.status)}</td>
                            <td>
                              <div class="actions-cell">
                                ${a.status === "scheduled" ? `<button class="btn btn-primary btn-sm" data-status-id="${esc(a.id)}" data-status="checked_in">Check In</button>` : ""}
                                ${a.status === "checked_in" ? `<button class="btn btn-primary btn-sm" data-status-id="${esc(a.id)}" data-status="completed">Complete</button>` : ""}
                                <button class="btn btn-danger btn-sm" data-del-appt="${esc(a.id)}">Delete</button>
                              </div>
                            </td>
                          </tr>
                        `
                        )
                        .join("")}
                    </tbody>
                  </table>
                </div>
              `
              : `<div class="empty-state"><strong>No appointments scheduled</strong></div>`
          }
        </div>
      `;
      document.getElementById("rc-book-btn")?.addEventListener("click", () =>
        openBookAppointmentModal({ doctors, patients, onDone: rerender })
      );
      wireStatusButtons(container, rerender);
      container.querySelectorAll("[data-del-appt]").forEach((btn) =>
        btn.addEventListener("click", async () => {
          if (!(await confirmDialog("Delete this appointment?"))) return;
          try {
            await api(`/api/appointments/${btn.dataset.delAppt}`, { method: "DELETE" });
            toast("Appointment deleted", "success");
            rerender();
          } catch (err) {
            toast(err.message, "error");
          }
        })
      );
      return;
    }

    if (tab === "patients") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Patient Management</h2><p class="card-desc">Register, edit, and view patient profiles</p></div>
            <div class="toolbar">
              <input class="input search-input" id="rc-pat-search" placeholder="Search patients..." />
              <button class="btn btn-primary btn-sm" id="rc-new-pat">${icon("plus")} Register Patient</button>
            </div>
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Patient</th><th>Code</th><th>Phone</th><th>Blood</th><th>Allergies</th><th>Actions</th></tr></thead>
              <tbody id="rc-pat-body"></tbody>
            </table>
          </div>
        </div>
      `;
      document.getElementById("rc-new-pat")?.addEventListener("click", () =>
        openPatientModal({ onDone: rerender })
      );
      const body = document.getElementById("rc-pat-body");
      const drawRows = (q = "") => {
        const filtered = patients.filter((p) =>
          `${p.full_name} ${p.patient_code} ${p.email}`.toLowerCase().includes(q.toLowerCase())
        );
        body.innerHTML = filtered
          .map(
            (p) => `
            <tr>
              <td><div class="cell-primary">${esc(p.full_name || "Unnamed")}</div><div class="cell-sub">${esc(p.email || "—")}</div></td>
              <td><span class="badge badge-slate">${esc(p.patient_code)}</span></td>
              <td>${esc(p.phone || "—")}</td>
              <td>${esc(p.blood_type || "—")}</td>
              <td>${esc(p.allergies || "None")}</td>
              <td>
                <div class="actions-cell">
                  <button class="btn btn-secondary btn-sm" data-hist="${esc(p.id)}">History</button>
                  <button class="btn btn-secondary btn-sm" data-edit-pat="${esc(p.id)}">Edit</button>
                  <button class="btn btn-danger btn-sm" data-del-pat="${esc(p.id)}">Delete</button>
                </div>
              </td>
            </tr>
          `
          )
          .join("");
        body.querySelectorAll("[data-hist]").forEach((b) =>
          b.addEventListener("click", () => openPatientHistoryModal(b.dataset.hist))
        );
        body.querySelectorAll("[data-edit-pat]").forEach((b) =>
          b.addEventListener("click", () =>
            openPatientModal({ patient: patients.find((x) => x.id === b.dataset.editPat), onDone: rerender })
          )
        );
        body.querySelectorAll("[data-del-pat]").forEach((b) =>
          b.addEventListener("click", async () => {
            if (!(await confirmDialog("Delete this patient and all associated records?"))) return;
            try {
              await api(`/api/patients/${b.dataset.delPat}`, { method: "DELETE" });
              toast("Patient deleted", "success");
              rerender();
            } catch (err) {
              toast(err.message, "error");
            }
          })
        );
      };
      drawRows();
      document.getElementById("rc-pat-search")?.addEventListener("input", (e) => drawRows(e.target.value));
      return;
    }

    if (tab === "files") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Clinic Documents (LocalStack S3)</h2><p class="card-desc">Upload patient files and inspect Lambda processing receipts</p></div>
            <button class="btn btn-primary btn-sm" id="rc-upload-btn">${icon("upload")} Upload Document</button>
          </div>
          ${renderFilesTable(files, { canDelete: true, showPatient: true, patientMap })}
        </div>
      `;
      document.getElementById("rc-upload-btn")?.addEventListener("click", () =>
        openUploadModal({ patients, onDone: rerender })
      );
      wireFileActions(container, rerender);
    }
  } catch (err) {
    container.innerHTML = `<div class="alert alert-error">${esc(err.message)}</div>`;
  }
}

function wireStatusButtons(container, rerender) {
  container.querySelectorAll("[data-status-id]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api(`/api/appointments/${btn.dataset.statusId}/status`, {
          method: "PATCH",
          body: { status: btn.dataset.status },
        });
        toast(`Status updated to ${btn.dataset.status.replace(/_/g, " ")}`, "success");
        rerender();
      } catch (err) {
        toast(err.message, "error");
      }
    });
  });
}
