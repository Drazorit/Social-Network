package com.socialnetwork.app.ui

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import coil.load
import com.socialnetwork.app.R
import com.socialnetwork.app.data.ProfileDto
import kotlinx.coroutines.launch

class ProfileFragment : Fragment(R.layout.fragment_profile) {
    private val picker = registerForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) run { show(requireContext().repo.saveAvatar(uri), updateBio = false) }
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        val bio = view.findViewById<EditText>(R.id.bio)
        view.findViewById<Button>(R.id.avatarButton).setOnClickListener { picker.launch("image/*") }
        view.findViewById<Button>(R.id.save).setOnClickListener {
            run {
                show(requireContext().repo.saveBio(bio.text.toString()), updateBio = true)
                view.snack(getString(R.string.saved))
            }
        }
        view.findViewById<Button>(R.id.logout).setOnClickListener {
            run {
                requireContext().repo.logout()
                startActivity(Intent(context, AuthActivity::class.java))
                requireActivity().finish()
            }
        }
        // после поворота введённый текст не перезаписываем
        run { show(requireContext().repo.profile(), updateBio = savedInstanceState == null) }
    }

    private fun run(block: suspend () -> Unit) {
        val view = requireView()
        viewLifecycleOwner.lifecycleScope.launch { view.safely(block) }
    }

    private fun show(profile: ProfileDto, updateBio: Boolean) {
        val view = view ?: return
        view.findViewById<TextView>(R.id.name).text = profile.user.username
        view.findViewById<ImageView>(R.id.avatar).load(profile.avatar) {
            error(R.drawable.ic_app); fallback(R.drawable.ic_app)
        }
        if (updateBio) view.findViewById<EditText>(R.id.bio).setText(profile.bio)
    }
}
