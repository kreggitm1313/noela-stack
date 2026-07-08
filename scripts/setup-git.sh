#!/usr/bin/env bash
# setup-git.sh — configure git identity + remote for noela-stack
# Prefer SSH over HTTPS/PAT. Do NOT put tokens in this file.
set -euo pipefail

EMAIL="${GIT_EMAIL:-regibluekill@gmail.com}"
NAME="${GIT_NAME:-noela}"
REMOTE_SSH="${GIT_REMOTE:-git@github.com:kreggitm1313/noela-stack.git}"
BRANCH="${GIT_BRANCH:-main}"

echo "==> git user.email = $EMAIL"
git config user.email "$EMAIL"
echo "==> git user.name  = $NAME"
git config user.name "$NAME"

if [ ! -d .git ]; then
  echo "==> git init"
  git init
  git branch -M "$BRANCH"
fi

if git remote get-url origin >/dev/null 2>&1; then
  echo "==> remote origin exists, set-url → $REMOTE_SSH"
  git remote set-url origin "$REMOTE_SSH"
else
  echo "==> git remote add origin $REMOTE_SSH"
  git remote add origin "$REMOTE_SSH"
fi

echo ""
echo "Next steps:"
echo "  1. Ensure SSH key is added to GitHub (recommended):"
echo "       ssh-keygen -t ed25519 -C \"$EMAIL\""
echo "       cat ~/.ssh/id_ed25519.pub   # add at https://github.com/settings/keys"
echo "       ssh -T git@github.com"
echo "  2. Stage & commit:"
echo "       git add ."
echo "       git status"
echo "       git commit -m \"feat: noela-stack Telegram Mini App arena MVP\""
echo "  3. Push:"
echo "       git push -u origin $BRANCH"
echo ""
echo "Security: use SSH keys, not Personal Access Tokens in shell history."
echo "Done."
