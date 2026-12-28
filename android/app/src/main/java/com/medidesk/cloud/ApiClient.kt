package com.medidesk.cloud

import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.POST

data class LoginRequest(val email: String, val password: String)
data class AuthUser(
    val id: String,
    val full_name: String,
    val email: String,
    val role: String,
    val patient_id: String? = null,
    val doctor_id: String? = null
)
data class LoginResponse(val access_token: String, val user: AuthUser)
data class HealthResponse(
    val status: String,
    val postgres: String,
    val s3: String,
    val bucket: String
)

data class DashboardSummary(
    val date: String,
    val total_patients: Int,
    val doctors_total: Int,
    val doctors_available: Int,
    val appointments_today: Int,
    val appointments_by_status: Map<String, Int>,
    val total_medical_records: Int,
    val total_uploaded_files: Int
)

data class QueueItem(
    val id: String,
    val queue_number: Int?,
    val status: String,
    val patient_name: String?,
    val doctor_name: String?,
    val specialty: String?,
    val room_number: String?
)
data class QueueResponse(val waiting_count: Int, val queue: List<QueueItem>)

data class Appointment(
    val id: String,
    val status: String,
    val scheduled_at: String,
    val patient_name: String?,
    val doctor_name: String?,
    val specialty: String?,
    val reason: String?
)

data class Doctor(
    val id: String,
    val full_name: String?,
    val specialty: String,
    val room_number: String?,
    val is_available: Boolean
)

data class MedicalRecord(
    val id: String,
    val diagnosis: String,
    val symptoms: String?,
    val prescription: String?,
    val visit_date: String?,
    val patient_name: String?,
    val doctor_name: String?
)

interface MediDeskApi {
    @GET("/health")
    suspend fun health(): HealthResponse

    @POST("/api/auth/login")
    suspend fun login(@Body request: LoginRequest): LoginResponse

    @GET("/api/auth/me")
    suspend fun me(@Header("Authorization") authorization: String): AuthUser

    @GET("/api/dashboard/summary")
    suspend fun summary(@Header("Authorization") authorization: String): DashboardSummary

    @GET("/api/dashboard/queue")
    suspend fun queue(@Header("Authorization") authorization: String): QueueResponse

    @GET("/api/appointments")
    suspend fun appointments(@Header("Authorization") authorization: String): List<Appointment>

    @GET("/api/doctors")
    suspend fun doctors(@Header("Authorization") authorization: String): List<Doctor>

    @GET("/api/records")
    suspend fun records(@Header("Authorization") authorization: String): List<MedicalRecord>
}

object ApiClient {
    fun normalizeBaseUrl(baseUrl: String): String {
        val withScheme = if (baseUrl.startsWith("http://") || baseUrl.startsWith("https://")) {
            baseUrl
        } else {
            "http://$baseUrl"
        }
        return withScheme.trim().trimEnd('/') + "/"
    }

    fun create(baseUrl: String, token: String? = null): MediDeskApi {
        val logging = HttpLoggingInterceptor().apply {
            level = HttpLoggingInterceptor.Level.BASIC
        }
        val client = OkHttpClient.Builder()
            .addInterceptor(logging)
            .build()
        val normalized = normalizeBaseUrl(baseUrl)
        return Retrofit.Builder()
            .baseUrl(normalized)
            .client(client)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(MediDeskApi::class.java)
    }
}
