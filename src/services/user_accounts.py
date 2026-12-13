"""Guest-side account, shadow and sudo provisioning.

One shell contract for every distro family, because the differences that broke
real devices are config-level, not cosmetic:

* openSUSE ships ``Defaults targetpw``: without a per-user ``!targetpw`` sudo
  asks for root's password, so a correct user password is always rejected.
* Void's minimal image has no ``/etc/shadow`` and no PAM ``system-auth``;
  ``chpasswd`` exits 0 without writing anything and PAM account management
  then denies every sudo. The account database and PAM base must be created,
  and the password must be written directly and verified.
* Fedora's sudoers.d is loaded, but old builds wrote one shared drop-in; one
  file per user keeps password mode from leaving a NOPASSWD rule behind and
  lets several users coexist.
"""

from __future__ import annotations

import shlex

# POSIX sh helpers included by both the bootstrap and the password script.
ACCOUNT_HELPERS = r"""
proot_install_sudo_tools() {
  if command -v xbps-install >/dev/null 2>&1; then
    if ! command -v sudo >/dev/null 2>&1 || [ ! -f /etc/pam.d/system-auth ] || [ ! -f /etc/shadow ] || ! command -v openssl >/dev/null 2>&1; then
      xbps-install -Sy sudo pam-base shadow openssl >/dev/null 2>&1 || true
    fi
  elif ! command -v sudo >/dev/null 2>&1 || ! command -v chpasswd >/dev/null 2>&1; then
    if command -v apt-get >/dev/null 2>&1; then
      apt-get update -qq >/dev/null 2>&1 || true
      apt-get install -y --no-install-recommends sudo passwd >/dev/null 2>&1 || true
    elif command -v dnf >/dev/null 2>&1; then
      dnf install -y sudo shadow-utils >/dev/null 2>&1 || true
    elif command -v pacman >/dev/null 2>&1; then
      pacman -Sy --noconfirm sudo shadow >/dev/null 2>&1 || true
    elif command -v zypper >/dev/null 2>&1; then
      zypper --non-interactive install sudo shadow >/dev/null 2>&1 || true
    elif command -v apk >/dev/null 2>&1; then
      apk add sudo shadow >/dev/null 2>&1 || true
    fi
  fi
}

proot_make_sudo_readable() {
  # Fedora ships sudo as 4111 (execute-only). PRoot's loader opens the guest
  # executable O_RDONLY; fake root may read it but a created user gets EACCES,
  # which bash reports as "Permission denied". The standard sudo mode is 4755.
  for _proot_sudo in /usr/bin/sudo /usr/sbin/sudo /bin/sudo /sbin/sudo; do
    [ -e "$_proot_sudo" ] || continue
    chmod 4755 "$_proot_sudo" 2>/dev/null || true
  done
}

proot_ensure_shadow() {
  [ -f /etc/shadow ] || { (umask 077; : > /etc/shadow) || return 1; }
  chmod 0600 /etc/shadow 2>/dev/null || true
  while IFS=: read -r _proot_name _proot_rest; do
    [ -n "$_proot_name" ] || continue
    grep -q "^$_proot_name:" /etc/shadow 2>/dev/null \
      || echo "$_proot_name:!:0:99999:7:::" >> /etc/shadow
  done < /etc/passwd
  # getspnam() reads the first entry; keep the last duplicate (the newest
  # write) and drop the rest instead of leaving a locked shadow entry in front.
  _proot_tmp=/etc/shadow.prootdistro.$$
  if ! awk -F: '
    { if (!($1 in _proot_seen)) { _proot_order[++_proot_n]=$1 }; _proot_seen[$1]=$0 }
    END { for (i=1; i<=_proot_n; i++) print _proot_seen[_proot_order[i]] }
  ' /etc/shadow > "$_proot_tmp" 2>/dev/null; then
    rm -f "$_proot_tmp"
    return 1
  fi
  cat "$_proot_tmp" > /etc/shadow || { rm -f "$_proot_tmp"; return 1; }
  rm -f "$_proot_tmp"
  return 0
}

proot_ensure_passwd_x() {
  if awk -F: -v u="$USER_NAME" '$1==u && $2!="x" {found=1} END {exit !found}' /etc/passwd; then
    _proot_tmp=/etc/passwd.prootdistro.$$
    awk -F: -v OFS=: -v u="$USER_NAME" '$1==u{$2="x"}1' /etc/passwd > "$_proot_tmp" \
      && cat "$_proot_tmp" > /etc/passwd
    rm -f "$_proot_tmp"
  fi
}

proot_replace_shadow_hash() {
  _proot_hash="$1"
  _proot_today=$(( $(date +%s) / 86400 ))
  _proot_tmp=/etc/shadow.prootdistro.$$
  awk -F: -v OFS=: -v u="$USER_NAME" -v h="$_proot_hash" -v t="$_proot_today" '
    $1==u {
      if (!done) {
        min=($4==""?"0":$4); max=($5==""?"99999":$5); warn=($6==""?"7":$6)
        print $1,h,t,min,max,warn,$7,$8,$9; done=1
      }
      next
    }
    { print }
    END { if (!done) print u,h,t,"0","99999","7","","","" }
  ' /etc/shadow > "$_proot_tmp" || return 1
  cat "$_proot_tmp" > /etc/shadow || { rm -f "$_proot_tmp"; return 1; }
  rm -f "$_proot_tmp"
}

proot_password_hash() {
  awk -F: -v u="$USER_NAME" '$1==u {print $2; exit}' /etc/shadow 2>/dev/null
}

proot_verify_password() {
  case "$(proot_password_hash)" in
    ""|"!"|"*"|"!!"|"!*") return 1 ;;
  esac
  return 0
}

proot_write_sudoers() {
  _proot_mode="$1"
  if [ -f /etc/sudoers ]; then
    _proot_sudoers=/etc/sudoers
  elif [ -f /usr/etc/sudoers ]; then
    # openSUSE is usr-merged: sudo reads /usr/etc/sudoers, not /etc/sudoers.
    _proot_sudoers=/usr/etc/sudoers
  else
    return 1
  fi
  mkdir -p /etc/sudoers.d || return 1
  _proot_file=/etc/sudoers.d/90-prootdistro-$USER_NAME
  # 0440 drop-ins are not writable by their owner; replace instead of opening
  # the old file for truncation (also avoids leaving a stale mode/owner).
  rm -f "$_proot_file" 2>/dev/null || chmod 0640 "$_proot_file" 2>/dev/null || true
  {
    echo "Defaults:$USER_NAME !targetpw"
    echo "Defaults:$USER_NAME !rootpw"
    echo "Defaults:$USER_NAME !runaspw"
    echo "$USER_NAME ALL=(ALL) $_proot_mode"
  } > "$_proot_file" || { echo "cannot write $_proot_file" >&2; return 1; }
  chmod 0440 "$_proot_file" 2>/dev/null || true
  chown root:root "$_proot_file" 2>/dev/null || true
  # Older builds kept one shared file. Remove only this user's line so other
  # users granted there keep their rule, and a password-mode change cannot
  # leave NOPASSWD behind for this user. Replace atomically: if the app dies
  # mid-migration the old file is still intact.
  if [ -f /etc/sudoers.d/90-prootdistro ] && grep -q "^$USER_NAME " /etc/sudoers.d/90-prootdistro; then
    _proot_old_tmp=/etc/sudoers.d/.90-prootdistro.$$
    if awk -v u="$USER_NAME" '$1 != u' /etc/sudoers.d/90-prootdistro > "$_proot_old_tmp" 2>/dev/null; then
      if [ -s "$_proot_old_tmp" ]; then
        chmod 0440 "$_proot_old_tmp" 2>/dev/null || true
        mv -f "$_proot_old_tmp" /etc/sudoers.d/90-prootdistro \
          || { rm -f "$_proot_old_tmp"; echo "cannot replace the old shared sudoers rule" >&2; return 1; }
      else
        rm -f "$_proot_old_tmp"
        rm -f /etc/sudoers.d/90-prootdistro
      fi
    else
      rm -f "$_proot_old_tmp"
    fi
  fi
  if ! grep -Eq '^[[:space:]]*(@|#)includedir[[:space:]]+/etc/sudoers.d([[:space:]]|$)' "$_proot_sudoers" 2>/dev/null; then
    cp -a "$_proot_sudoers" "$_proot_sudoers.prootdistro.bak" 2>/dev/null || true
    printf '\n## proot-distro: load per-user rules\n@includedir /etc/sudoers.d\n' >> "$_proot_sudoers" \
      || { echo "cannot write $_proot_sudoers" >&2; return 1; }
    if command -v visudo >/dev/null 2>&1 && ! visudo -cf "$_proot_sudoers" >/dev/null 2>&1; then
      [ -f "$_proot_sudoers.prootdistro.bak" ] && cat "$_proot_sudoers.prootdistro.bak" > "$_proot_sudoers"
      echo "could not enable /etc/sudoers.d in $_proot_sudoers" >&2
      return 1
    fi
  fi
  if command -v visudo >/dev/null 2>&1 && ! visudo -cf "$_proot_sudoers" >/dev/null 2>&1; then
    echo "sudoers validation failed" >&2
    return 1
  fi
  return 0
}

proot_sudo_ready() {
  command -v sudo >/dev/null 2>&1 || return 1
  # Void's sudo only pulls pam-libs; the config and shadow database are ours.
  if command -v xbps-install >/dev/null 2>&1; then
    [ -f /etc/pam.d/sudo ] && [ -f /etc/pam.d/system-auth ] && [ -f /etc/shadow ] || return 1
  fi
  return 0
}
"""


def bootstrap_script(username: str, shell: str) -> str:
    """Create/repair one user, make the shadow database real, grant sudo."""
    user = shlex.quote(username)
    shell_q = shlex.quote(shell)
    return f"""set -e
{ACCOUNT_HELPERS}
USER_NAME={user}
SHELL_PATH={shell_q}
proot_install_sudo_tools
proot_make_sudo_readable
proot_ensure_shadow || {{ echo "the container has no writable /etc/shadow" >&2; exit 3; }}
if ! id "$USER_NAME" >/dev/null 2>&1; then
  CREATED=0
  if command -v useradd >/dev/null 2>&1; then
    if useradd -m -U -s "$SHELL_PATH" "$USER_NAME" 2>/dev/null; then
      CREATED=1
    elif useradd -m -s "$SHELL_PATH" "$USER_NAME" 2>/dev/null; then
      CREATED=1
    fi
  elif command -v adduser >/dev/null 2>&1; then
    if adduser -D -h "/home/$USER_NAME" -s "$SHELL_PATH" "$USER_NAME" 2>/dev/null; then
      CREATED=1
    elif adduser -h "/home/$USER_NAME" -s "$SHELL_PATH" "$USER_NAME" 2>/dev/null; then
      CREATED=1
    fi
  fi
  if [ "$CREATED" -eq 0 ] || ! id "$USER_NAME" >/dev/null 2>&1; then
    # Minimal images (Void) ship no useradd/adduser. Write the standard
    # passwd/group entries directly, then create the home.
    USER_ID=1000
    while grep -q ":$USER_ID:" /etc/passwd /etc/group 2>/dev/null; do
      USER_ID=$((USER_ID + 1))
    done
    GROUP_ID=$USER_ID
    grep -q "^$USER_NAME:" /etc/group 2>/dev/null \\
      || echo "$USER_NAME:x:$GROUP_ID:" >> /etc/group
    grep -q "^$USER_NAME:" /etc/passwd 2>/dev/null \\
      || echo "$USER_NAME:x:$USER_ID:$GROUP_ID::/home/$USER_NAME:$SHELL_PATH" >> /etc/passwd
    mkdir -p "/home/$USER_NAME"
    if [ -d /etc/skel ]; then
      cp -a /etc/skel/. "/home/$USER_NAME/" 2>/dev/null || true
    fi
    chown -R "$USER_ID:$GROUP_ID" "/home/$USER_NAME" 2>/dev/null || true
  fi
fi
proot_ensure_shadow
proot_ensure_passwd_x
for group in sudo wheel; do
  if grep -q "^$group:" /etc/group 2>/dev/null; then
    usermod -aG "$group" "$USER_NAME" 2>/dev/null \\
      || addgroup "$USER_NAME" "$group" 2>/dev/null || true
  fi
done
if proot_sudo_ready && proot_write_sudoers "NOPASSWD:ALL"; then
  echo "PROOT_SUDO=1"
else
  echo "PROOT_SUDO=0"
fi
id "$USER_NAME"
"""


def password_script(username: str, password: str) -> str:
    """Set (or clear) one user's password and its sudo mode.

    ``chpasswd`` is tried first because it works on Fedora/openSUSE/Debian and
    Alpine. Void's PAM chpasswd exits 0 without touching shadow, so a failed
    verification falls back to an OpenSSL SHA-512 hash written directly to the
    shadow entry. The result is verified either way; success is never assumed.
    """
    user = shlex.quote(username)
    secret = shlex.quote(password)
    return f"""set -e
{ACCOUNT_HELPERS}
USER_NAME={user}
PASSWORD={secret}
proot_install_sudo_tools
proot_make_sudo_readable
proot_ensure_shadow || {{ echo "the container has no writable /etc/shadow" >&2; exit 3; }}
proot_ensure_passwd_x
if [ -n "$PASSWORD" ]; then
  _proot_before=$(proot_password_hash)
  if command -v chpasswd >/dev/null 2>&1; then
    printf '%s:%s\\n' "$USER_NAME" "$PASSWORD" | chpasswd 2>/dev/null || true
  fi
  _proot_after=$(proot_password_hash)
  # Void's PAM chpasswd returns 0 without changing shadow. A valid old hash is
  # not proof the NEW password landed, so require the hash to differ.
  _proot_changed=0
  case "$_proot_after" in
    ""|"!"|"*"|"!!"|"!*") ;;
    *) [ "$_proot_after" != "$_proot_before" ] && _proot_changed=1 ;;
  esac
  if [ "$_proot_changed" -eq 0 ]; then
    if command -v openssl >/dev/null 2>&1; then
      _proot_hash=$(printf '%s' "$PASSWORD" | openssl passwd -6 -stdin 2>/dev/null || true)
      [ -n "$_proot_hash" ] && proot_replace_shadow_hash "$_proot_hash"
    fi
  fi
  if ! proot_verify_password; then
    echo "the container did not write the password to /etc/shadow" >&2
    exit 4
  fi
  proot_write_sudoers "ALL"
else
  proot_write_sudoers "NOPASSWD:ALL"
fi
"""
