import { api } from "../api.js";
import { esc, fmtDate, fmtDateTime, icon, statusBadge, toast } from "../ui.js";
import {
  openPatientHistoryModal,
  openRecordModal,
  openUploadModal,
  renderFilesTable,
  wireFileActions,
} from "./shared.js";

export const DOCTOR_NAV = [
  { id: "overview", label: "Overview", icon: "dashboard" },
  { id: "appointments", label: "My Schedule", icon: "calendar" },
  { id: "patients", label: "Patients", icon: "users" },
  { id: "records", label: "Medical Records", icon: "file" },
  { id: "files", label: "Lab & Documents", icon: "cloud" },
];

export async function renderDoctorView(container, user, tab, rerender) {
  container.innerHTML = `<div class="spinner"></div>`;
  try {
    const doctorQuery = user.doctor_id ? `?doctor_id=${user.doctor_id}` : "";
    const [summary, appointments, patients, records, files] = await Promise.all([
      api("/api/dashboard/summary"),
      api(`/api/appointments${doctorQuery}`),
      api("/api/patients"),
      api(`/api/records${doctorQuery}`),
      api("/api/files"),
    ]);

    const patientMap = Object.fromEntries(patients.map((p) => [p.id, p.full_name || p.patient_code]));
    const checkedIn = appointments.filter((a) => a.status === "checked_in");

    if (tab === "overview") {
      container.innerHTML = `
        <div class="kpi-grid">
          <div class="kpi-card">
            <div><div class="kpi-label">Waiting Queue</div><div class="kpi-value">${checkedIn.length}</div><div class="kpi-note">Checked in for you</div></div>
            <div class="kpi-icon amber">${icon("queue")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">My Appointments</div><div class="kpi-value">${appointments.length}</div><div class="kpi-note">Total assigned</div></div>
            <div class="kpi-icon teal">${icon("calendar")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">Records Authored</div><div class="kpi-value">${records.length}</div><div class="kpi-note">Diagnoses logged</div></div>
            <div class="kpi-icon blue">${icon("file")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">Clinic Patients</div><div class="kpi-value">${summary.total_patients}</div><div class="kpi-note">Registered profiles</div></div>
            <div class="kpi-icon green">${icon("users")}</div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Today's Patient Queue & Schedule</h2><p class="card-desc">Open history, add records, or mark consultations complete</p></div>
            <button class="btn btn-primary btn-sm" id="dr-new-rec">${icon("plus")} New Record</button>
          </div>
          ${
            appointments.length
              ? `
                <div class="table-wrap">
                  <table>
                    <thead><tr><th>Queue</th><th>Patient</th><th>Scheduled</th><th>Reason</th><th>Status</th><th>Actions</th></tr></thead>
                    <tbody>
                      ${appointments
                        .map(
                          (a) => `
                          <tr>
                            <td>${a.queue_number ? `<span class="queue-num">#${a.queue_number}</span>` : "—"}</td>
                            <td><div class="cell-primary">${esc(a.patient_name || a.patient_code)}</div><div class="cell-sub">${esc(a.patient_code)}</div></td>
                            <td>${fmtDateTime(a.scheduled_at)}</td>
                            <td>${esc(a.reason || "—")}</td>
                            <td>${statusBadge(a.status)}</td>
                            <td>
                              <div class="actions-cell">
                                <button class="btn btn-secondary btn-sm" data-hist="${esc(a.patient_id)}">History</button>
                                <button class="btn btn-secondary btn-sm" data-add-rec="${esc(a.patient_id)}" data-appt="${esc(a.id)}">+ Record</button>
                                ${
                                  a.status === "scheduled" || a.status === "checked_in"
                                    ? `<button class="btn btn-primary btn-sm" data-done-appt="${esc(a.id)}">Complete</button>`
                                    : ""
                                }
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
              : `<div class="empty-state"><strong>No appointments assigned yet</strong><span>Appointments booked with you will appear here automatically.</span></div>`
          }
        </div>
      `;
      document.getElementById("dr-new-rec")?.addEventListener("click", () =>
        openRecordModal({ patients, fixedDoctorId: user.doctor_id, onDone: rerender })
      );
      wireDoctorApptActions(container, patients, user, rerender);
      return;
    }

    if (tab === "appointments") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">My Schedule</h2><p class="card-desc">All assigned consultations</p></div>
          </div>
          ${
            appointments.length
              ? `
                <div class="table-wrap">
                  <table>
                    <thead><tr><th>Queue</th><th>Patient</th><th>Scheduled</th><th>Reason</th><th>Status</th><th>Actions</th></tr></thead>
                    <tbody>
                      ${appointments
                        .map(
                          (a) => `
                          <tr>
                            <td>${a.queue_number ? `<span class="queue-num">#${a.queue_number}</span>` : "—"}</td>
                            <td><div class="cell-primary">${esc(a.patient_name || a.patient_code)}</div><div class="cell-sub">${esc(a.patient_code)}</div></td>
                            <td>${fmtDateTime(a.scheduled_at)}</td>
                            <td>${esc(a.reason || "—")}</td>
                            <td>${statusBadge(a.status)}</td>
                            <td>
                              <div class="actions-cell">
                                <button class="btn btn-secondary btn-sm" data-hist="${esc(a.patient_id)}">History</button>
                                <button class="btn btn-secondary btn-sm" data-add-rec="${esc(a.patient_id)}" data-appt="${esc(a.id)}">+ Record</button>
                                ${
                                  a.status === "scheduled" || a.status === "checked_in"
                                    ? `<button class="btn btn-primary btn-sm" data-done-appt="${esc(a.id)}">Complete</button>`
                                    : ""
                                }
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
              : `<div class="empty-state"><strong>Schedule is empty</strong></div>`
          }
        </div>
      `;
      wireDoctorApptActions(container, patients, user, rerender);
      return;
    }

    if (tab === "patients") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Patients Directory</h2><p class="card-desc">Review clinical history and allergies</p></div>
            <input class="input search-input" id="dr-pat-search" placeholder="Search patients..." />
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Patient</th><th>Code</th><th>Blood Type</th><th>Allergies</th><th>Actions</th></tr></thead>
              <tbody id="dr-pat-body"></tbody>
            </table>
          </div>
        </div>
      `;
      const body = document.getElementById("dr-pat-body");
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
              <td>${esc(p.blood_type || "—")}</td>
              <td>${esc(p.allergies || "None")}</td>
              <td>
                <div class="actions-cell">
                  <button class="btn btn-secondary btn-sm" data-hist="${esc(p.id)}">History</button>
                  <button class="btn btn-primary btn-sm" data-add-rec="${esc(p.id)}">+ Record</button>
                </div>
              </td>
            </tr>
          `
          )
          .join("");
        wireDoctorApptActions(body, patients, user, rerender);
      };
      drawRows();
      document.getElementById("dr-pat-search")?.addEventListener("input", (e) => drawRows(e.target.value));
      return;
    }

    if (tab === "records") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Medical Records</h2><p class="card-desc">Diagnoses and prescriptions you created</p></div>
            <button class="btn btn-primary btn-sm" id="dr-new-rec">${icon("plus")} New Record</button>
          </div>
          ${
            records.length
              ? `
                <div class="table-wrap">
                  <table>
                    <thead><tr><th>Patient</th><th>Diagnosis</th><th>Prescription</th><th>Visit Date</th></tr></thead>
                    <tbody>
                      ${records
                        .map(
                          (r) => `
                          <tr>
                            <td><div class="cell-primary">${esc(r.patient_name || r.patient_code)}</div><div class="cell-sub">${esc(r.patient_code)}</div></td>
                            <td><div class="cell-primary">${esc(r.diagnosis)}</div><div class="cell-sub">${esc(r.symptoms || "")}</div></td>
                            <td>${esc(r.prescription || "—")}</td>
                            <td>${fmtDate(r.visit_date)}</td>
                          </tr>
                        `
                        )
                        .join("")}
                    </tbody>
                  </table>
                </div>
              `
              : `<div class="empty-state"><strong>No medical records yet</strong><span>Click "New Record" to document a patient visit.</span></div>`
          }
        </div>
      `;
      document.getElementById("dr-new-rec")?.addEventListener("click", () =>
        openRecordModal({ patients, fixedDoctorId: user.doctor_id, onDone: rerender })
      );
      return;
    }

    if (tab === "files") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Lab Results & Documents</h2><p class="card-desc">LocalStack S3 files with Lambda processing receipts</p></div>
            <button class="btn btn-primary btn-sm" id="dr-upload-btn">${icon("upload")} Upload File</button>
          </div>
          ${renderFilesTable(files, { canDelete: true, showPatient: true, patientMap })}
        </div>
      `;
      document.getElementById("dr-upload-btn")?.addEventListener("click", () =>
        openUploadModal({ patients, onDone: rerender })
      );
      wireFileActions(container, rerender);
    }
  } catch (err) {
    container.innerHTML = `<div class="alert alert-error">${esc(err.message)}</div>`;
  }
}

function wireDoctorApptActions(container, patients, user, rerender) {
  container.querySelectorAll("[data-hist]").forEach((btn) =>
    btn.addEventListener("click", () => openPatientHistoryModal(btn.dataset.hist))
  );
  container.querySelectorAll("[data-add-rec]").forEach((btn) =>
    btn.addEventListener("click", () =>
      openRecordModal({
        patients,
        fixedDoctorId: user.doctor_id,
        patientId: btn.dataset.addRec,
        appointmentId: btn.dataset.appt || null,
        onDone: rerender,
      })
    )
  );
  container.querySelectorAll("[data-done-appt]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      try {
        await api(`/api/appointments/${btn.dataset.doneAppt}/status`, {
          method: "PATCH",
          body: { status: "completed" },
        });
        toast("Appointment marked completed", "success");
        rerender();
      } catch (err) {
        toast(err.message, "error");
      }
    })
  );
}
