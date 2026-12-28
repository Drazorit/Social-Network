package com.socialnetwork.app.ui

import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.socialnetwork.app.R
import kotlinx.coroutines.launch

class AuthActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_auth)
        val url = findViewById<EditText>(R.id.url)
        val name = findViewById<EditText>(R.id.username)
        val password = findViewById<EditText>(R.id.password)
        if (savedInstanceState == null) url.setText(repo.serverUrl)

        fun submit(register: Boolean) {
            val empty = listOf(url, name, password).filter { it.text.isBlank() }
            empty.forEach { it.error = getString(R.string.required) }
            if (empty.isNotEmpty()) return
            lifecycleScope.launch {
                name.rootView.safely {
                    repo.serverUrl = url.text.toString()
                    repo.signIn(name.text.toString().trim(), password.text.toString(), register)
                    startActivity(Intent(this@AuthActivity, MainActivity::class.java))
                    finish()
                }
            }
        }
        findViewById<Button>(R.id.login).setOnClickListener { submit(false) }
        findViewById<Button>(R.id.register).setOnClickListener { submit(true) }
    }
}
