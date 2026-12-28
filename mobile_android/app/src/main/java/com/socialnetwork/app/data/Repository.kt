package com.socialnetwork.app.data

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import androidx.room.withTransaction
import androidx.work.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody
import retrofit2.HttpException
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import java.util.UUID

/** Единственная точка доступа к данным: экраны не знают, откуда они пришли. */
class Repository(private val context: Context) {
    private val prefs = context.getSharedPreferences("session", Context.MODE_PRIVATE)
    private val db = AppDatabase.create(context)
    private val dao = db.dao()
    private val syncLock = Mutex()
    private var cached: Api? = null

    val token get() = prefs.getString("token", null)
    val userId get() = prefs.getLong("userId", 0)
    var serverUrl: String
        get() = prefs.getString("url", "http://10.0.2.2:8000/")!!
        set(value) {
            prefs.edit().putString("url", value.trim().trimEnd('/') + "/").apply()
            cached = null
        }
    private val api get() = cached ?: Api.create(serverUrl) { token }.also { cached = it }

    private fun now() = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US)
        .apply { timeZone = TimeZone.getTimeZone("UTC") }.format(Date())

    // Фильтруем в Kotlin: LIKE в SQLite различает регистр русских букв
    fun feed(query: String) = dao.feed().map { rows ->
        rows.filter {
            it.post.text.contains(query, ignoreCase = true) ||
                it.author.username.contains(query, ignoreCase = true)
        }
    }
    fun post(localId: Long) = dao.postFlow(localId)
    fun comments(localId: Long) = dao.comments(localId)
    fun myLike(localId: Long) = dao.likeFlow(localId, userId)

    suspend fun signIn(name: String, password: String, register: Boolean) {
        val response = if (register) api.register(name, password) else api.login(name, password)
        if (response.user.id != userId) clearCache()
        prefs.edit().putString("token", response.token).putLong("userId", response.user.id).apply()
        dao.saveUser(UserEntity(response.user.id, response.user.username, response.user.avatar))
    }

    suspend fun logout() {
        prefs.edit().remove("token").remove("userId").apply()
        clearCache()
    }

    private suspend fun clearCache() = withContext(Dispatchers.IO) { db.clearAllTables() }

    /** Возвращает true, если есть следующая страница. */
    suspend fun refresh(page: Int, query: String): Boolean {
        sync()
        val result = api.posts(page, query.ifBlank { null })
        db.withTransaction {
            if (page == 1 && query.isBlank()) dao.dropStale(result.results.map { it.id })
            result.results.forEach { store(it) }
        }
        return result.next != null
    }

    private suspend fun store(dto: PostDto): Long {
        dao.saveUser(UserEntity(dto.author.id, dto.author.username, dto.author.avatar))
        val old = dao.postByServer(dto.id)
        val entity = PostEntity(old?.localId ?: 0, dto.id, dto.clientId, dto.author.id, dto.text,
            dto.image, dto.status, dto.createdAt, dto.likesCount, dto.commentsCount, dto.rating)
        val localId = if (old == null) dao.insert(entity) else entity.localId.also { dao.update(entity) }
        if (dao.like(localId, userId)?.pending != true) {
            dao.save(LikeEntity(localId, userId, dto.myLike ?: 0, false))
        }
        return localId
    }

    private suspend fun storeComment(postId: Long, dto: CommentDto, localId: Long = 0) {
        dao.saveUser(UserEntity(dto.author.id, dto.author.username, dto.author.avatar))
        val old = dao.commentByServer(dto.id)
        val entity = CommentEntity(old?.localId ?: localId, dto.id, dto.clientId, postId,
            dto.author.id, dto.text, dto.createdAt)
        if (entity.localId == 0L) dao.insert(entity) else dao.update(entity)
    }

    suspend fun refreshPost(localId: Long) {
        sync()
        val post = dao.post(localId) ?: return
        val serverId = post.serverId ?: return
        try {
            val dto = api.post(serverId)
            val comments = mutableListOf<CommentDto>()
            var page = 1
            do {
                val result = api.comments(serverId, page++)
                comments += result.results
            } while (result.next != null)
            db.withTransaction {
                store(dto)
                // удалённые модератором комментарии убираем из кэша
                val ids = comments.map { it.id }.toSet()
                dao.commentsOnce(localId).filter { it.serverId != null && it.serverId !in ids }
                    .forEach { dao.delete(it) }
                comments.forEach { storeComment(localId, it) }
            }
        } catch (e: HttpException) {
            if (e.code() == 404) dao.delete(post) else throw e
        }
    }

    /* Сначала пишем локально, потом пробуем отправить.
       Результат false: нет связи, отправит WorkManager. */
    suspend fun createPost(text: String): Boolean {
        dao.insert(PostEntity(serverId = null, clientId = UUID.randomUUID().toString(),
            authorId = userId, text = text, imageUrl = null, status = "pending",
            createdAt = now(), pending = true))
        return trySync()
    }

    suspend fun addComment(postId: Long, text: String): Boolean {
        dao.insert(CommentEntity(serverId = null, clientId = UUID.randomUUID().toString(),
            postId = postId, authorId = userId, text = text,
            createdAt = now(), pending = true))
        return trySync()
    }

    suspend fun setLike(postId: Long, value: Int): Boolean {
        dao.save(LikeEntity(postId, userId, value, true))
        return trySync()
    }

    private suspend fun trySync(): Boolean = try {
        sync()
        true
    } catch (e: IOException) {
        schedule()
        false
    } catch (e: HttpException) {
        if (e.code() == 401) throw e
        schedule()
        false
    }

    private fun schedule() {
        val request = OneTimeWorkRequestBuilder<SyncWorker>()
            .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
            .build()
        WorkManager.getInstance(context)
            .enqueueUniqueWork("sync", ExistingWorkPolicy.APPEND_OR_REPLACE, request)
    }

    suspend fun sync() = syncLock.withLock {
        if (token == null) return@withLock
        for (post in dao.pendingPosts()) send({ dao.delete(post) }) {
            val dto = api.createPost(post.text, post.clientId!!)
            dao.update(post.copy(serverId = dto.id, status = dto.status, pending = false))
        }
        for (comment in dao.pendingComments()) {
            val serverId = dao.post(comment.postId)?.serverId ?: continue
            send({ dao.delete(comment) }) {
                storeComment(comment.postId, api.addComment(serverId, comment.text, comment.clientId!!),
                    comment.localId)
            }
        }
        for (like in dao.pendingLikes()) {
            val serverId = dao.post(like.postId)?.serverId ?: continue
            send({ dao.save(like.copy(pending = false)) }) {
                val dto = if (like.value == 0) api.unlike(serverId) else api.like(serverId, like.value)
                dao.save(like.copy(pending = false))
                store(dto)
            }
        }
    }

    /** Запись, которую сервер не примет никогда (400, 403, 404), не должна блокировать очередь. */
    private suspend fun send(reject: suspend () -> Unit, block: suspend () -> Unit) {
        try {
            block()
        } catch (e: HttpException) {
            if (e.code() in listOf(400, 403, 404)) reject() else throw e
        }
    }

    suspend fun profile() = api.profile()
    suspend fun saveBio(bio: String) = api.saveBio(bio)

    suspend fun saveAvatar(uri: Uri): ProfileDto {
        val bytes = withContext(Dispatchers.IO) {
            val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, bounds) }
            val options = BitmapFactory.Options().apply {
                inSampleSize = maxOf(1, maxOf(bounds.outWidth, bounds.outHeight) / 1024)
            }
            val bitmap = context.contentResolver.openInputStream(uri)
                ?.use { BitmapFactory.decodeStream(it, null, options) }
                ?: throw IOException("Не удалось прочитать изображение")
            ByteArrayOutputStream().also { bitmap.compress(Bitmap.CompressFormat.JPEG, 85, it) }.toByteArray()
        }
        val body = bytes.toRequestBody("image/jpeg".toMediaType())
        return api.saveAvatar(MultipartBody.Part.createFormData("avatar", "avatar.jpg", body))
    }
}
