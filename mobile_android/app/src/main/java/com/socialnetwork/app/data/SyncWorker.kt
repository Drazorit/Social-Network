package com.socialnetwork.app.data

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.socialnetwork.app.App
import retrofit2.HttpException
import java.io.IOException

class SyncWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result = try {
        (applicationContext as App).repo.sync()
        Result.success()
    } catch (e: IOException) {
        Result.retry()
    } catch (e: HttpException) {
        if (e.code() == 401) Result.failure() else Result.retry()
    }
}
