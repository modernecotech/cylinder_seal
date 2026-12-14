package com.modernecotech.cylinderseal.feature.ip

import dagger.BindsOptionalOf
import dagger.Module
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import kotlinx.serialization.Serializable

/**
 * Request/response DTOs for the citizen-facing IP endpoints on cs-api:
 *   POST /v1/ip/register
 *   GET  /v1/ip/me
 *   GET  /v1/ip/me/rollups
 */
@Serializable
data class IpRegisterRequest(
    val user_id: String,
    val category: String,
    val governorate: String,
    val district: String? = null,
    val display_name: String,
    val attestation_text: String,
)

@Serializable
data class IpRegisterResponse(
    val ip_id: String,
    val category: String,
    val monthly_cap_iqd: Long,
    val status: String,
    val ddpb_badge_ref: String,
)

/** Registration requires an authenticated deployment and a real user UUID. */
interface IpRegistrationApi {
    suspend fun register(req: IpRegisterRequest): Result<IpRegisterResponse>
}

@Module
@InstallIn(SingletonComponent::class)
interface ProducerApiModule {
    @BindsOptionalOf
    fun registrationApi(): IpRegistrationApi
}
