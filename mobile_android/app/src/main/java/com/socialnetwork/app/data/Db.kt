package com.socialnetwork.app.data

import android.content.Context
import androidx.room.*
import kotlinx.coroutines.flow.Flow

/** syncState: false = есть на сервере, true = ждёт отправки. */
@Entity(tableName = "users")
data class UserEntity(@PrimaryKey val id: Long, val username: String, val avatarUrl: String?)

@Entity(
    tableName = "posts",
    indices = [Index("serverId", unique = true), Index("authorId")],
    foreignKeys = [ForeignKey(entity = UserEntity::class, parentColumns = ["id"],
        childColumns = ["authorId"], onDelete = ForeignKey.CASCADE)]
)
data class PostEntity(
    @PrimaryKey(autoGenerate = true) val localId: Long = 0,
    val serverId: Long?, val clientId: String?, val authorId: Long, val text: String,
    val imageUrl: String?, val status: String, val createdAt: String,
    val likesCount: Int = 0, val commentsCount: Int = 0, val rating: Double? = null,
    val pending: Boolean = false
)

@Entity(
    tableName = "comments",
    indices = [Index("serverId", unique = true), Index("postId"), Index("authorId")],
    foreignKeys = [
        ForeignKey(entity = PostEntity::class, parentColumns = ["localId"],
            childColumns = ["postId"], onDelete = ForeignKey.CASCADE),
        ForeignKey(entity = UserEntity::class, parentColumns = ["id"],
            childColumns = ["authorId"], onDelete = ForeignKey.CASCADE)]
)
data class CommentEntity(
    @PrimaryKey(autoGenerate = true) val localId: Long = 0,
    val serverId: Long?, val clientId: String?, val postId: Long, val authorId: Long,
    val text: String, val createdAt: String, val pending: Boolean = false
)

/** value = 0 означает «оценку убрали». */
@Entity(
    tableName = "likes", primaryKeys = ["postId", "userId"], indices = [Index("userId")],
    foreignKeys = [
        ForeignKey(entity = PostEntity::class, parentColumns = ["localId"],
            childColumns = ["postId"], onDelete = ForeignKey.CASCADE),
        ForeignKey(entity = UserEntity::class, parentColumns = ["id"],
            childColumns = ["userId"], onDelete = ForeignKey.CASCADE)]
)
data class LikeEntity(val postId: Long, val userId: Long, val value: Int, val pending: Boolean)

data class PostRow(
    @Embedded val post: PostEntity,
    @Relation(parentColumn = "authorId", entityColumn = "id") val author: UserEntity
)

data class CommentRow(
    @Embedded val comment: CommentEntity,
    @Relation(parentColumn = "authorId", entityColumn = "id") val author: UserEntity
)

@Dao
interface SocialDao {
    @Transaction
    @Query("""SELECT posts.* FROM posts JOIN users ON users.id = posts.authorId
        ORDER BY pending DESC, createdAt DESC, serverId DESC""")
    fun feed(): Flow<List<PostRow>>

    @Transaction @Query("SELECT * FROM posts WHERE localId = :id")
    fun postFlow(id: Long): Flow<PostRow?>

    @Transaction @Query("SELECT * FROM comments WHERE postId = :postId ORDER BY createdAt")
    fun comments(postId: Long): Flow<List<CommentRow>>

    @Query("SELECT * FROM comments WHERE postId = :postId") suspend fun commentsOnce(postId: Long): List<CommentEntity>

    @Query("SELECT * FROM likes WHERE postId = :postId AND userId = :userId")
    fun likeFlow(postId: Long, userId: Long): Flow<LikeEntity?>

    @Query("SELECT * FROM likes WHERE postId = :postId AND userId = :userId")
    suspend fun like(postId: Long, userId: Long): LikeEntity?

    @Query("SELECT * FROM posts WHERE localId = :id") suspend fun post(id: Long): PostEntity?
    @Query("SELECT * FROM posts WHERE serverId = :id") suspend fun postByServer(id: Long): PostEntity?
    @Query("SELECT * FROM comments WHERE serverId = :id") suspend fun commentByServer(id: Long): CommentEntity?
    @Query("SELECT * FROM posts WHERE pending = 1") suspend fun pendingPosts(): List<PostEntity>
    @Query("SELECT * FROM comments WHERE pending = 1") suspend fun pendingComments(): List<CommentEntity>
    @Query("SELECT * FROM likes WHERE pending = 1") suspend fun pendingLikes(): List<LikeEntity>

    @Upsert suspend fun saveUser(user: UserEntity)
    @Insert suspend fun insert(post: PostEntity): Long
    @Update suspend fun update(post: PostEntity)
    @Delete suspend fun delete(post: PostEntity)
    @Insert suspend fun insert(comment: CommentEntity): Long
    @Update suspend fun update(comment: CommentEntity)
    @Delete suspend fun delete(comment: CommentEntity)
    @Upsert suspend fun save(like: LikeEntity)

    /** Убирает из кэша посты, которых больше нет на первой странице (удалены или отклонены). */
    @Query("""DELETE FROM posts WHERE pending = 0 AND serverId NOT IN (:keep)
        AND localId NOT IN (SELECT postId FROM comments WHERE pending = 1)
        AND localId NOT IN (SELECT postId FROM likes WHERE pending = 1)""")
    suspend fun dropStale(keep: List<Long>)
}

@Database(entities = [UserEntity::class, PostEntity::class, CommentEntity::class, LikeEntity::class],
    version = 1, exportSchema = false)
abstract class AppDatabase : RoomDatabase() {
    abstract fun dao(): SocialDao

    companion object {
        fun create(context: Context) =
            Room.databaseBuilder(context, AppDatabase::class.java, "social.db").build()
    }
}
