import { api } from "../api.js";
import { confirmDialog, esc, fmtDate, fmtDateTime, icon, statusBadge, toast } from "../ui.js";
import {
  openBookAppointmentModal,
  openDoctorModal,
  openPatientHistoryModal,
  openPatientModal,
  openRecordModal,
  openUploadModal,
  renderFilesTable,
  wireFileActions,
} from "./shared.js";

export const ADMIN_NAV = [
  { id: "overview", label: "Overview", icon: "dashboard" },
  { id: "doctors", label: "Doctors", icon: "stethoscope" },
  { id: "patients", label: "Patients", icon: "users" },
  { id: "appointments", label: "Appointments", icon: "calendar" },
  { id: "records", label: "Medical Records", icon: "file" },
  { id: "files", label: "S3 & Lambda Files", icon: "cloud" },
];

export async function renderAdminView(container, _user, tab, rerender) {
  container.innerHTML = `<div class="spinner"></div>`;
  try {
    const [health, summary, doctors, patients, appointments, records, files] = await Promise.all([
      api("/health"),
      api("/api/dashboard/summary"),
      api("/api/doctors"),
      api("/api/patients"),
      api("/api/appointments"),
      api("/api/records"),
      api("/api/files"),
    ]);

    const patientMap = Object.fromEntries(patients.map((p) => [p.id, p.full_name || p.patient_code]));

    if (tab === "overview") {
      container.innerHTML = `
        <div class="kpi-grid">
          <div class="kpi-card">
            <div><div class="kpi-label">Total Patients</div><div class="kpi-value">${summary.total_patients}</div><div class="kpi-note">Active clinic profiles</div></div>
            <div class="kpi-icon teal">${icon("users")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">Doctors</div><div class="kpi-value">${summary.doctors_total}</div><div class="kpi-note">${summary.doctors_available} available</div></div>
            <div class="kpi-icon blue">${icon("stethoscope")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">Appointments Today</div><div class="kpi-value">${summary.appointments_today}</div><div class="kpi-note">${summary.appointments_by_status.checked_in} in queue</div></div>
            <div class="kpi-icon amber">${icon("calendar")}</div>
          </div>
          <div class="kpi-card">
            <div><div class="kpi-label">S3 Documents</div><div class="kpi-value">${summary.total_uploaded_files}</div><div class="kpi-note">${summary.total_medical_records} medical records</div></div>
            <div class="kpi-icon purple">${icon("cloud")}</div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Cloud Infrastructure Health</h2><p class="card-desc">Live connectivity to PostgreSQL 16 and LocalStack AWS services</p></div>
            <a href="/docs" class="btn btn-secondary btn-sm">Open Swagger Docs</a>
          </div>
          <div class="card-body">
            <div class="health-grid">
              <div class="health-tile">
                <div><div class="cell-primary">FastAPI Backend</div><div class="cell-sub">Status: ${esc(health.status)}</div></div>
                ${statusBadge(health.status === "ok" ? "ok" : "pending")}
              </div>
              <div class="health-tile">
                <div><div class="cell-primary">PostgreSQL 16</div><div class="cell-sub">medidesk_clinic</div></div>
                ${statusBadge(health.postgres)}
              </div>
              <div class="health-tile">
                <div><div class="cell-primary">LocalStack S3</div><div class="cell-sub">${esc(health.bucket)}</div></div>
                ${statusBadge(health.s3)}
              </div>
            </div>
          </div>
        </div>

        <div class="grid-equal">
          <div class="card">
            <div class="card-header">
              <h2 class="card-title">Appointments Breakdown (${esc(summary.date)})</h2>
            </div>
            <div class="card-body">
              <div class="info-grid">
                ${Object.entries(summary.appointments_by_status)
                  .map(
                    ([k, v]) => `
                    <div class="info-item"><span>${esc(k.replace(/_/g, " "))}</span><strong>${v}</strong></div>
                  `
                  )
                  .join("")}
              </div>
            </div>
          </div>

          <div class="card">
            <div class="card-header">
              <h2 class="card-title">AWS Services (LocalStack)</h2>
            </div>
            <div class="card-body">
              <div class="info-grid">
                <div class="info-item"><span>S3 Bucket</span><strong>${esc(health.bucket)}</strong></div>
                <div class="info-item"><span>Lambda Processor</span><strong>medidesk-upload-processor</strong></div>
                <div class="info-item"><span>IAM Roles</span><strong>ec2-api-role &bull; lambda-role</strong></div>
                <div class="info-item"><span>EC2 Instance</span><strong>medidesk-api-server (t3.small)</strong></div>
              </div>
            </div>
          </div>
        </div>
      `;
      return;
    }

    if (tab === "doctors") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Doctor Management</h2><p class="card-desc">Add, update, or remove doctors and manage room assignments</p></div>
            <button class="btn btn-primary btn-sm" id="ad-add-doc">${icon("plus")} Add Doctor</button>
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Doctor</th><th>Specialty</th><th>License</th><th>Room</th><th>Status</th><th>Actions</th></tr></thead>
              <tbody>
                ${doctors
                  .map(
                    (d) => `
                    <tr>
                      <td><div class="cell-primary">${esc(d.full_name)}</div><div class="cell-sub">${esc(d.email)}</div></td>
                      <td>${esc(d.specialty)}</td>
                      <td><span class="badge badge-slate">${esc(d.license_number || "—")}</span></td>
                      <td>${esc(d.room_number || "—")}</td>
                      <td><span class="badge ${d.is_available ? "badge-green" : "badge-slate"}">${d.is_available ? "Available" : "Unavailable"}</span></td>
                      <td>
                        <div class="actions-cell">
                          <button class="btn btn-secondary btn-sm" data-edit-doc="${esc(d.id)}">Edit</button>
                          <button class="btn btn-danger btn-sm" data-del-doc="${esc(d.id)}">Delete</button>
                        </div>
                      </td>
                    </tr>
                  `
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>
      `;
      document.getElementById("ad-add-doc")?.addEventListener("click", () =>
        openDoctorModal({ onDone: rerender })
      );
      container.querySelectorAll("[data-edit-doc]").forEach((b) =>
        b.addEventListener("click", () =>
          openDoctorModal({ doctor: doctors.find((x) => x.id === b.dataset.editDoc), onDone: rerender })
        )
      );
      container.querySelectorAll("[data-del-doc]").forEach((b) =>
        b.addEventListener("click", async () => {
          if (!(await confirmDialog("Delete this doctor profile?"))) return;
          try {
            await api(`/api/doctors/${b.dataset.delDoc}`, { method: "DELETE" });
            toast("Doctor deleted", "success");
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
            <div><h2 class="card-title">Patients Directory</h2><p class="card-desc">Full patient CRUD & clinical history access</p></div>
            <div class="toolbar">
              <input class="input search-input" id="ad-pat-search" placeholder="Search patients..." />
              <button class="btn btn-primary btn-sm" id="ad-add-pat">${icon("plus")} New Patient</button>
            </div>
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Patient</th><th>Code</th><th>Phone</th><th>Blood</th><th>Allergies</th><th>Actions</th></tr></thead>
              <tbody id="ad-pat-body"></tbody>
            </table>
          </div>
        </div>
      `;
      document.getElementById("ad-add-pat")?.addEventListener("click", () =>
        openPatientModal({ onDone: rerender })
      );
      const body = document.getElementById("ad-pat-body");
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
            if (!(await confirmDialog("Delete this patient?"))) return;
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
      document.getElementById("ad-pat-search")?.addEventListener("input", (e) => drawRows(e.target.value));
      return;
    }

    if (tab === "appointments") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">All Appointments</h2><p class="card-desc">Clinic-wide scheduling and status management</p></div>
            <button class="btn btn-primary btn-sm" id="ad-book-btn">${icon("plus")} Book Appointment</button>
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
              : `<div class="empty-state"><strong>No appointments yet</strong></div>`
          }
        </div>
      `;
      document.getElementById("ad-book-btn")?.addEventListener("click", () =>
        openBookAppointmentModal({ doctors, patients, onDone: rerender })
      );
      container.querySelectorAll("[data-status-id]").forEach((btn) =>
        btn.addEventListener("click", async () => {
          try {
            await api(`/api/appointments/${btn.dataset.statusId}/status`, {
              method: "PATCH",
              body: { status: btn.dataset.status },
            });
            toast("Status updated", "success");
            rerender();
          } catch (err) {
            toast(err.message, "error");
          }
        })
      );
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

    if (tab === "records") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">Medical Records</h2><p class="card-desc">Clinic-wide visit diagnoses and prescriptions</p></div>
            <button class="btn btn-primary btn-sm" id="ad-add-rec">${icon("plus")} New Record</button>
          </div>
          ${
            records.length
              ? `
                <div class="table-wrap">
                  <table>
                    <thead><tr><th>Patient</th><th>Doctor</th><th>Diagnosis</th><th>Visit Date</th><th>Actions</th></tr></thead>
                    <tbody>
                      ${records
                        .map(
                          (r) => `
                          <tr>
                            <td><div class="cell-primary">${esc(r.patient_name || r.patient_code)}</div><div class="cell-sub">${esc(r.patient_code)}</div></td>
                            <td>${esc(r.doctor_name)}</td>
                            <td><div class="cell-primary">${esc(r.diagnosis)}</div><div class="cell-sub">${esc(r.prescription || "")}</div></td>
                            <td>${fmtDate(r.visit_date)}</td>
                            <td><button class="btn btn-danger btn-sm" data-del-rec="${esc(r.id)}">Delete</button></td>
                          </tr>
                        `
                        )
                        .join("")}
                    </tbody>
                  </table>
                </div>
              `
              : `<div class="empty-state"><strong>No medical records yet</strong></div>`
          }
        </div>
      `;
      document.getElementById("ad-add-rec")?.addEventListener("click", () =>
        openRecordModal({ patients, doctors, onDone: rerender })
      );
      container.querySelectorAll("[data-del-rec]").forEach((btn) =>
        btn.addEventListener("click", async () => {
          if (!(await confirmDialog("Delete this medical record?"))) return;
          try {
            await api(`/api/records/${btn.dataset.delRec}`, { method: "DELETE" });
            toast("Record deleted", "success");
            rerender();
          } catch (err) {
            toast(err.message, "error");
          }
        })
      );
      return;
    }

    if (tab === "files") {
      container.innerHTML = `
        <div class="card">
          <div class="card-header">
            <div><h2 class="card-title">S3 Storage & Lambda Processing</h2><p class="card-desc">Files in ${esc(health.bucket)} with automatic receipt inspection</p></div>
            <button class="btn btn-primary btn-sm" id="ad-upload-btn">${icon("upload")} Upload File</button>
          </div>
          ${renderFilesTable(files, { canDelete: true, showPatient: true, patientMap })}
        </div>
      `;
      document.getElementById("ad-upload-btn")?.addEventListener("click", () =>
        openUploadModal({ patients, onDone: rerender })
      );
      wireFileActions(container, rerender);
    }
  } catch (err) {
    container.innerHTML = `<div class="alert alert-error">${esc(err.message)}</div>`;
  }
}
