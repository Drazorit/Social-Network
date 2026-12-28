package com.socialnetwork.app.data

import com.google.gson.FieldNamingPolicy
import com.google.gson.GsonBuilder
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.*

data class Author(val id: Long, val username: String, val avatar: String?)
data class UserDto(val id: Long, val username: String, val avatar: String?)
data class AuthResponse(val token: String, val user: UserDto)
data class ProfileDto(val user: UserDto, val avatar: String?, val bio: String)
data class PostDto(
    val id: Long, val author: Author, val text: String, val image: String?, val status: String,
    val clientId: String?, val createdAt: String, val likesCount: Int, val commentsCount: Int,
    val rating: Double?, val myLike: Int?
)
data class CommentDto(val id: Long, val author: Author, val text: String, val clientId: String?, val createdAt: String)
data class Page<T>(val next: String?, val results: List<T>)

interface Api {
    @FormUrlEncoded @POST("api/auth/login/")
    suspend fun login(@Field("username") name: String, @Field("password") password: String): AuthResponse

    @FormUrlEncoded @POST("api/auth/register/")
    suspend fun register(@Field("username") name: String, @Field("password") password: String): AuthResponse

    @GET("api/posts/")
    suspend fun posts(@Query("page") page: Int, @Query("search") search: String?): Page<PostDto>

    @GET("api/posts/{id}/")
    suspend fun post(@Path("id") id: Long): PostDto

    @FormUrlEncoded @POST("api/posts/")
    suspend fun createPost(@Field("text") text: String, @Field("client_id") clientId: String): PostDto

    @GET("api/posts/{id}/comments/")
    suspend fun comments(@Path("id") postId: Long, @Query("page") page: Int): Page<CommentDto>

    @FormUrlEncoded @POST("api/posts/{id}/comments/")
    suspend fun addComment(@Path("id") postId: Long, @Field("text") text: String,
                           @Field("client_id") clientId: String): CommentDto

    @FormUrlEncoded @PUT("api/posts/{id}/like/")
    suspend fun like(@Path("id") postId: Long, @Field("value") value: Int): PostDto

    @DELETE("api/posts/{id}/like/")
    suspend fun unlike(@Path("id") postId: Long): PostDto

    @GET("api/profile/me/")
    suspend fun profile(): ProfileDto

    @FormUrlEncoded @PATCH("api/profile/me/")
    suspend fun saveBio(@Field("bio") bio: String): ProfileDto

    @Multipart @PATCH("api/profile/me/")
    suspend fun saveAvatar(@Part avatar: MultipartBody.Part): ProfileDto

    companion object {
        fun create(url: String, token: () -> String?): Api {
            val client = OkHttpClient.Builder().addInterceptor { chain ->
                val request = chain.request().newBuilder()
                token()?.let { request.header("Authorization", "Token $it") }
                chain.proceed(request.build())
            }.build()
            val gson = GsonBuilder()
                .setFieldNamingPolicy(FieldNamingPolicy.LOWER_CASE_WITH_UNDERSCORES).create()
            return Retrofit.Builder().baseUrl(url).client(client)
                .addConverterFactory(GsonConverterFactory.create(gson))
                .build().create(Api::class.java)
        }
    }
}
