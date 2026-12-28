package com.socialnetwork.app.ui

import android.content.Intent
import android.os.Bundle
import androidx.appcompat.app.AppCompatActivity
import androidx.fragment.app.commit
import com.google.android.material.bottomnavigation.BottomNavigationView
import com.socialnetwork.app.R

class MainActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (repo.token == null) {
            startActivity(Intent(this, AuthActivity::class.java))
            finish()
            return
        }
        setContentView(R.layout.activity_main)
        val nav = findViewById<BottomNavigationView>(R.id.nav)
        nav.setOnItemSelectedListener { item ->
            supportFragmentManager.commit {
                replace(R.id.container, when (item.itemId) {
                    R.id.profile -> ProfileFragment()
                    R.id.search -> FeedFragment.create(search = true)
                    else -> FeedFragment.create(search = false)
                })
            }
            true
        }
        if (savedInstanceState == null) nav.selectedItemId = R.id.home
    }
}
