package com.socialnetwork.app.ui

import android.os.Bundle
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.SeekBar
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout
import coil.load
import com.socialnetwork.app.R
import kotlinx.coroutines.launch

class PostActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_post)
        val id = intent.getLongExtra("id", 0)
        val swipe = findViewById<SwipeRefreshLayout>(R.id.swipe)
        val seek = findViewById<SeekBar>(R.id.seek)
        val markText = findViewById<TextView>(R.id.markText)
        val input = findViewById<EditText>(R.id.comment)
        val comments = CommentAdapter()
        findViewById<RecyclerView>(R.id.comments).apply {
            layoutManager = LinearLayoutManager(context)
            adapter = comments
        }

        fun run(block: suspend () -> Unit) {
            lifecycleScope.launch { swipe.safely(block) }
        }

        fun saved(sent: Boolean) {
            if (!sent) swipe.snack(getString(R.string.saved_offline))
        }

        fun refresh() = run {
            swipe.isRefreshing = true
            try {
                repo.refreshPost(id)
            } finally {
                swipe.isRefreshing = false
            }
        }
        swipe.setOnRefreshListener { refresh() }

        seek.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(bar: SeekBar, progress: Int, fromUser: Boolean) {
                if (fromUser) markText.text = getString(R.string.your_mark, progress + 1)
            }

            override fun onStartTrackingTouch(bar: SeekBar) = Unit
            override fun onStopTrackingTouch(bar: SeekBar) = run { saved(repo.setLike(id, bar.progress + 1)) }
        })
        findViewById<Button>(R.id.removeLike).setOnClickListener { run { saved(repo.setLike(id, 0)) } }
        findViewById<Button>(R.id.send).setOnClickListener {
            val text = input.text.toString().trim()
            if (text.isEmpty()) {
                input.error = getString(R.string.required)
            } else {
                input.text.clear()
                run { saved(repo.addComment(id, text)) }
            }
        }

        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                launch {
                    repo.post(id).collect { row ->
                        if (row == null) {
                            finish()
                            return@collect
                        }
                        val post = row.post
                        findViewById<TextView>(R.id.author).text =
                            "${row.author.username} · ${formatDate(post.createdAt)}"
                        findViewById<TextView>(R.id.status).apply {
                            text = statusText(context, post.status, post.pending)
                            setTextColor(statusColor(context, post.status))
                        }
                        findViewById<TextView>(R.id.text).text = post.text
                        findViewById<View>(R.id.image).visibility =
                            if (post.imageUrl == null) View.GONE else View.VISIBLE
                        findViewById<android.widget.ImageView>(R.id.image).load(post.imageUrl)
                        findViewById<TextView>(R.id.rating).text = getString(
                            R.string.rating, post.likesCount, post.rating?.let { "%.1f".format(it) } ?: "—")
                    }
                }
                launch {
                    repo.myLike(id).collect { like ->
                        val value = like?.value ?: 0
                        seek.progress = if (value == 0) 4 else value - 1
                        markText.text = if (value == 0) getString(R.string.no_mark)
                        else getString(R.string.your_mark, value)
                    }
                }
                launch { repo.comments(id).collect { comments.submitList(it) } }
            }
        }
        if (savedInstanceState == null) refresh()
    }
}
