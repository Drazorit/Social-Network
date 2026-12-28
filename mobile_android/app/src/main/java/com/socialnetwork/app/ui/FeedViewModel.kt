@file:OptIn(kotlinx.coroutines.ExperimentalCoroutinesApi::class)

package com.socialnetwork.app.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.flatMapLatest

/** Переживает поворот экрана: запрос и номер страницы не теряются. */
class FeedViewModel(app: Application) : AndroidViewModel(app) {
    private val repo = app.repo
    private val query = MutableStateFlow("")
    val posts = query.flatMapLatest { repo.feed(it) }
    val loading = MutableStateFlow(false)
    var loaded = false
        private set
    private var page = 1
    private var hasNext = false

    suspend fun refresh(text: String = query.value) {
        query.value = text
        loaded = true
        page = 1
        load()
    }

    suspend fun more() {
        if (!hasNext || loading.value) return
        page++
        try {
            load()
        } catch (e: Exception) {
            page--
            throw e
        }
    }

    private suspend fun load() {
        loading.value = true
        try {
            hasNext = repo.refresh(page, query.value)
        } finally {
            loading.value = false
        }
    }
}
