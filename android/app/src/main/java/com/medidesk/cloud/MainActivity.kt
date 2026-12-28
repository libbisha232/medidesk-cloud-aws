package com.medidesk.cloud

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.view.Gravity
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.medidesk.cloud.databinding.ActivityMainBinding
import kotlinx.coroutines.launch

class MainActivity : AppCompatActivity() {
    private lateinit var binding: ActivityMainBinding
    private val prefs by lazy { getSharedPreferences("medidesk", Context.MODE_PRIVATE) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        binding.userName.text = prefs.getString("user_name", "MediDesk user")
        val role = prefs.getString("user_role", "patient").orEmpty()
        binding.userRole.text = role.replaceFirstChar { character -> character.uppercase() }
        binding.refreshButton.setOnClickListener { loadDashboard() }
        binding.logoutButton.setOnClickListener {
            prefs.edit().remove("token").remove("user_name").remove("user_role").apply()
            startActivity(Intent(this, LoginActivity::class.java))
            finish()
        }
        loadDashboard()
    }

    private fun loadDashboard() {
        val token = prefs.getString("token", null) ?: return
        val baseUrl = prefs.getString("base_url", "http://10.13.86.196:8000")!!
        val role = prefs.getString("user_role", "patient")!!
        val auth = "Bearer $token"

        binding.dashboardContainer.removeAllViews()
        lifecycleScope.launch {
            try {
                val api = ApiClient.create(baseUrl)
                if (role in listOf("admin", "receptionist", "doctor")) {
                    val summary = api.summary(auth)
                    addCard("Clinic overview", buildString {
                        append("Date: ${summary.date}\n")
                        append("Patients: ${summary.total_patients}\n")
                        append("Doctors: ${summary.doctors_available}/${summary.doctors_total} available\n")
                        append("Appointments today: ${summary.appointments_today}\n")
                        append("Medical records: ${summary.total_medical_records}\n")
                        append("Uploaded files: ${summary.total_uploaded_files}")
                    })
                }

                if (role in listOf("admin", "receptionist", "doctor")) {
                    val queue = api.queue(auth)
                    addCard("Live queue", "${queue.waiting_count} waiting\n" + queue.queue.joinToString("\n") {
                        val number = it.queue_number?.let { n -> "#$n" } ?: ""
                        "$number ${it.patient_name ?: "Patient"} - ${it.status}"
                    })
                }

                val appointments = api.appointments(auth)
                addCard("Appointments", if (appointments.isEmpty()) "No appointments found." else
                    appointments.take(12).joinToString("\n") {
                        "${it.status.uppercase()} | ${it.scheduled_at.take(16).replace('T', ' ')}\n" +
                            "${it.patient_name ?: "Patient"} • ${it.doctor_name ?: "Doctor"}"
                    })

                val doctors = api.doctors(auth)
                addCard("Doctors", if (doctors.isEmpty()) "No doctors found." else
                    doctors.take(12).joinToString("\n") {
                        "${it.full_name ?: "Doctor"} - ${it.specialty}\nRoom ${it.room_number ?: "-"}"
                    })

                val records = api.records(auth)
                addCard("Medical records", if (records.isEmpty()) "No medical records found." else
                    records.take(12).joinToString("\n") {
                        "${it.diagnosis}\n${it.patient_name ?: ""} • ${it.doctor_name ?: ""}"
                    })
            } catch (error: Exception) {
                addCard(
                    "Connection error",
                    "Cannot reach $baseUrl.\nStart FastAPI on 0.0.0.0:8000 and sign out, then update the API URL on the login screen."
                )
            }
        }
    }

    private fun addCard(title: String, body: String) {
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 20, 24, 20)
            setBackgroundResource(android.R.drawable.dialog_holo_light_frame)
            val params = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
            params.bottomMargin = 18
            layoutParams = params
        }
        card.addView(TextView(this).apply {
            text = title
            textSize = 17f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(0xFF137C6E.toInt())
        })
        card.addView(TextView(this).apply {
            text = body
            textSize = 14f
            setPadding(0, 12, 0, 0)
            setTextColor(0xFF334155.toInt())
            gravity = Gravity.START
        })
        binding.dashboardContainer.addView(card)
    }
}
