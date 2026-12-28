package com.socialnetwork.app.ui

import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.ImageView
import android.widget.TextView
import androidx.core.view.isVisible
import androidx.recyclerview.widget.DiffUtil
import androidx.recyclerview.widget.ListAdapter
import androidx.recyclerview.widget.RecyclerView
import coil.load
import com.socialnetwork.app.R
import com.socialnetwork.app.data.CommentRow
import com.socialnetwork.app.data.PostRow

private fun <T : Any> diff(id: (T) -> Long) = object : DiffUtil.ItemCallback<T>() {
    override fun areItemsTheSame(a: T, b: T) = id(a) == id(b)
    @android.annotation.SuppressLint("DiffUtilEquals")
    override fun areContentsTheSame(a: T, b: T) = a == b
}

private fun ViewGroup.inflate(layout: Int): View =
    LayoutInflater.from(context).inflate(layout, this, false)

class PostAdapter(private val open: (Long) -> Unit) :
    ListAdapter<PostRow, PostAdapter.Holder>(diff { it.post.localId }) {

    class Holder(view: View) : RecyclerView.ViewHolder(view) {
        val avatar: ImageView = view.findViewById(R.id.avatar)
        val author: TextView = view.findViewById(R.id.author)
        val date: TextView = view.findViewById(R.id.date)
        val status: TextView = view.findViewById(R.id.status)
        val text: TextView = view.findViewById(R.id.text)
        val image: ImageView = view.findViewById(R.id.image)
        val counters: TextView = view.findViewById(R.id.counters)
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int) =
        Holder(parent.inflate(R.layout.item_post))

    override fun onBindViewHolder(holder: Holder, position: Int) {
        val (post, author) = getItem(position)
        val context = holder.itemView.context
        holder.avatar.load(author.avatarUrl) { error(R.drawable.ic_app); fallback(R.drawable.ic_app) }
        holder.author.text = author.username
        holder.date.text = formatDate(post.createdAt)
        holder.status.text = statusText(context, post.status, post.pending)
        holder.status.setTextColor(statusColor(context, post.status))
        holder.text.text = post.text
        holder.image.isVisible = post.imageUrl != null
        holder.image.load(post.imageUrl)
        holder.counters.text =
            context.getString(R.string.counters, post.likesCount, post.commentsCount)
        holder.itemView.setOnClickListener { open(post.localId) }
    }
}

class CommentAdapter : ListAdapter<CommentRow, CommentAdapter.Holder>(diff { it.comment.localId }) {
    class Holder(view: View) : RecyclerView.ViewHolder(view) {
        val head: TextView = view.findViewById(R.id.head)
        val text: TextView = view.findViewById(R.id.text)
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int) =
        Holder(parent.inflate(R.layout.item_comment))

    override fun onBindViewHolder(holder: Holder, position: Int) {
        val (comment, author) = getItem(position)
        val suffix = if (comment.pending) holder.itemView.context.getString(R.string.status_local)
        else formatDate(comment.createdAt)
        holder.head.text = "${author.username} · $suffix"
        holder.text.text = comment.text
    }
}
