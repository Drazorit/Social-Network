package com.socialnetwork.app.ui

import android.content.Context
import android.content.Intent
import android.view.View
import androidx.core.content.ContextCompat
import com.google.android.material.snackbar.Snackbar
import com.socialnetwork.app.App
import com.socialnetwork.app.R
import kotlinx.coroutines.CancellationException
import retrofit2.HttpException
import java.io.IOException
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter

val Context.repo get() = (applicationContext as App).repo

fun View.snack(text: String) = Snackbar.make(this, text, Snackbar.LENGTH_LONG).show()

/** Выполняет действие и показывает понятную ошибку вместо падения. */
suspend fun View.safely(block: suspend () -> Unit) {
    try {
        block()
    } catch (e: CancellationException) {
        throw e
    } catch (e: IOException) {
        snack(context.getString(R.string.error_network))
    } catch (e: HttpException) {
        if (e.code() == 401 && context.repo.token != null) {
            context.repo.logout()
            context.startActivity(Intent(context, AuthActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK))
        } else {
            val details = e.response()?.errorBody()?.string().orEmpty().take(200)
            snack(context.getString(R.string.error_server, e.code(), details))
        }
    } catch (e: IllegalArgumentException) {
        snack(context.getString(R.string.error_address))
    }
}

// java.time с API 26, поэтому на Android 7 дату просто обрезаем
fun formatDate(iso: String): String =
    if (android.os.Build.VERSION.SDK_INT >= 26) {
        DateTimeFormatter.ofPattern("dd.MM.yyyy HH:mm")
            .format(Instant.parse(iso).atZone(ZoneId.systemDefault()))
    } else iso.take(16).replace('T', ' ')

fun statusText(context: Context, status: String, pending: Boolean) = context.getString(
    when {
        pending -> R.string.status_local
        status == "approved" -> R.string.status_approved
        status == "rejected" -> R.string.status_rejected
        else -> R.string.status_pending
    })

fun statusColor(context: Context, status: String) = ContextCompat.getColor(
    context, when (status) {
        "approved" -> R.color.approved
        "rejected" -> R.color.rejected
        else -> R.color.pending
    })
