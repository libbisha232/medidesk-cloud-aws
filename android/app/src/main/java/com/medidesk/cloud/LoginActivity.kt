package com.medidesk.cloud

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.medidesk.cloud.databinding.ActivityLoginBinding
import kotlinx.coroutines.launch

class LoginActivity : AppCompatActivity() {
    private lateinit var binding: ActivityLoginBinding
    private val prefs by lazy { getSharedPreferences("medidesk", Context.MODE_PRIVATE) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityLoginBinding.inflate(layoutInflater)
        setContentView(binding.root)

        binding.baseUrlInput.setText(prefs.getString("base_url", "http://10.13.86.196:8000"))
        binding.loginButton.setOnClickListener {
            login(binding.emailInput.text.toString().trim(), binding.passwordInput.text.toString())
        }
        binding.testConnectionButton.setOnClickListener {
            testConnection(binding.baseUrlInput.text.toString())
        }

        binding.adminDemo.setOnClickListener { fillAndLogin("admin@medidesk.local", "Admin123!") }
        binding.receptionDemo.setOnClickListener { fillAndLogin("reception@medidesk.local", "Reception123!") }
        binding.doctorDemo.setOnClickListener { fillAndLogin("dr.amina@medidesk.local", "Doctor123!") }
        binding.patientDemo.setOnClickListener { fillAndLogin("patient.sara@medidesk.local", "Patient123!") }

        prefs.getString("token", null)?.let {
            startMain()
        }
    }

    private fun fillAndLogin(email: String, password: String) {
        binding.emailInput.setText(email)
        binding.passwordInput.setText(password)
        login(email, password)
    }

    private fun login(email: String, password: String) {
        val enteredBaseUrl = binding.baseUrlInput.text.toString().trim()
        if (email.isBlank() || password.isBlank() || enteredBaseUrl.isBlank()) {
            Toast.makeText(this, "Enter email, password, and API URL", Toast.LENGTH_SHORT).show()
            return
        }
        val baseUrl = ApiClient.normalizeBaseUrl(enteredBaseUrl)
        binding.progress.visibility = View.VISIBLE
        binding.loginButton.isEnabled = false
        prefs.edit().putString("base_url", baseUrl).apply()

        lifecycleScope.launch {
            try {
                val response = ApiClient.create(baseUrl).login(LoginRequest(email, password))
                prefs.edit()
                    .putString("token", response.access_token)
                    .putString("user_name", response.user.full_name)
                    .putString("user_role", response.user.role)
                    .apply()
                startMain()
            } catch (error: Exception) {
                binding.progress.visibility = View.GONE
                binding.loginButton.isEnabled = true
                Toast.makeText(
                    this@LoginActivity,
                    connectionErrorMessage(error),
                    Toast.LENGTH_LONG
                ).show()
            }
        }
    }

    private fun testConnection(baseUrl: String) {
        if (baseUrl.trim().isBlank()) {
            Toast.makeText(this, "Enter the PC API URL first", Toast.LENGTH_SHORT).show()
            return
        }

        binding.progress.visibility = View.VISIBLE
        lifecycleScope.launch {
            try {
                val normalized = ApiClient.normalizeBaseUrl(baseUrl)
                prefs.edit().putString("base_url", normalized).apply()
                binding.baseUrlInput.setText(normalized)
                val health = ApiClient.create(normalized).health()
                Toast.makeText(
                    this@LoginActivity,
                    "Connected: ${health.status}; PostgreSQL ${health.postgres}; S3 ${health.s3}",
                    Toast.LENGTH_LONG
                ).show()
            } catch (error: Exception) {
                Toast.makeText(
                    this@LoginActivity,
                    connectionErrorMessage(error),
                    Toast.LENGTH_LONG
                ).show()
            } finally {
                binding.progress.visibility = View.GONE
            }
        }
    }

    private fun connectionErrorMessage(error: Exception): String {
        val message = error.message?.lowercase().orEmpty()
        return when {
            "failed to connect" in message ||
                "unknownhost" in message ||
                "connection refused" in message ||
                "timeout" in message ->
                "Cannot reach the API. Start FastAPI on 0.0.0.0:8000, confirm the PC LAN/hotspot IP, and enter http://<PC-IP>:8000."
            "cleartext" in message ->
                "The API URL must use http:// for this local setup."
            else -> "Login failed: ${error.message ?: "Check the API URL and network connection"}"
        }
    }

    private fun startMain() {
        startActivity(Intent(this, MainActivity::class.java))
        finish()
    }
}
