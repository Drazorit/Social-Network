package com.socialnetwork.app

import android.app.Application
import com.socialnetwork.app.data.Repository

class App : Application() {
    val repo by lazy { Repository(this) }
}
