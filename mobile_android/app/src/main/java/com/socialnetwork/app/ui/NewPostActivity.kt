package com.socialnetwork.app.ui

import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.socialnetwork.app.R
import kotlinx.coroutines.launch

class NewPostActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_new_post)
        val input = findViewById<EditText>(R.id.text)
        val save = findViewById<Button>(R.id.save)
        save.setOnClickListener {
            val text = input.text.toString().trim()
            if (text.isEmpty()) {
                input.error = getString(R.string.required)
                return@setOnClickListener
            }
            save.isEnabled = false
            lifecycleScope.launch {
                save.rootView.safely {
                    // Toast остаётся на экране после закрытия окна
                    val message = if (repo.createPost(text)) R.string.saved else R.string.saved_offline
                    Toast.makeText(applicationContext, message, Toast.LENGTH_LONG).show()
                    finish()
                }
                save.isEnabled = true
            }
        }
    }
}
