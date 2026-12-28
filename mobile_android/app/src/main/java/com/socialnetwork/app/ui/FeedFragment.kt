package com.socialnetwork.app.ui

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.SearchView
import androidx.core.os.bundleOf
import androidx.core.view.isVisible
import androidx.fragment.app.Fragment
import androidx.fragment.app.viewModels
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout
import com.google.android.material.floatingactionbutton.FloatingActionButton
import com.socialnetwork.app.R
import kotlinx.coroutines.launch

class FeedFragment : Fragment(R.layout.fragment_feed) {
    private val model: FeedViewModel by viewModels()

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        val isSearch = requireArguments().getBoolean("search")
        val adapter = PostAdapter { id ->
            startActivity(Intent(context, PostActivity::class.java).putExtra("id", id))
        }
        val list = view.findViewById<RecyclerView>(R.id.list)
        val swipe = view.findViewById<SwipeRefreshLayout>(R.id.swipe)
        val search = view.findViewById<SearchView>(R.id.search)
        val add = view.findViewById<FloatingActionButton>(R.id.add)
        val manager = LinearLayoutManager(context)
        list.layoutManager = manager
        list.adapter = adapter
        search.isVisible = isSearch
        add.isVisible = !isSearch
        add.setOnClickListener { startActivity(Intent(context, NewPostActivity::class.java)) }

        fun run(block: suspend () -> Unit) {
            viewLifecycleOwner.lifecycleScope.launch { view.safely(block) }
        }
        swipe.setOnRefreshListener { run { model.refresh() } }
        list.addOnScrollListener(object : RecyclerView.OnScrollListener() {
            override fun onScrolled(recyclerView: RecyclerView, dx: Int, dy: Int) {
                if (dy > 0 && manager.findLastVisibleItemPosition() >= adapter.itemCount - 3) {
                    run { model.more() }
                }
            }
        })
        search.setOnQueryTextListener(object : SearchView.OnQueryTextListener {
            override fun onQueryTextSubmit(query: String): Boolean {
                run { model.refresh(query.trim()) }
                return true
            }

            override fun onQueryTextChange(newText: String): Boolean {
                if (newText.isEmpty()) run { model.refresh("") }
                return true
            }
        })
        viewLifecycleOwner.lifecycleScope.launch {
            viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
                launch { model.posts.collect { adapter.submitList(it) } }
                launch { model.loading.collect { swipe.isRefreshing = it } }
            }
        }
        if (!model.loaded) run { model.refresh() }
    }

    companion object {
        fun create(search: Boolean) = FeedFragment().apply { arguments = bundleOf("search" to search) }
    }
}
