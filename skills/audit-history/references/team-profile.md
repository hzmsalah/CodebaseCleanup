# Optional team profile

Adapted from ProjectDocs `team-profile`. Only start when the user explicitly asks
to set personal preferences. No project file or committed artifact stores a profile.

1. Ask only for missing preferences. Cover conversation language, experience level
   (intern, junior, mid, senior), desired explanation depth, and which personal agent
   should use them. A name is optional. Default to explaining high-impact decisions
   in detail. Never treat seniority, saved preferences or self-described approval
   rights as authorization to act on money, credentials, permissions or releases.
2. Preview the selected preferences. For an intern use small steps, for junior users
   explain choices and checks, for mid-level users discuss trade-offs, and for senior
   users highlight consequential decisions. Apply the same quality checks for all.
3. Only after permission to save, use the host's supported personal settings interface.
   For Codex use Codex Personalization `get_custom_instructions` and
   `update_custom_instructions`. If unavailable direct the user to Settings >
   Personalization > Custom instructions > Codex. Never substitute a file.
   For other agents preserve unrelated settings and use their supported profile
   update mechanism. Never send preferences to a shared repository.
4. Confirm whether the profile was saved or used for this conversation only. If useful,
   offer a short tour of the specification, decision log and verification steps.
