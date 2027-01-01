# À sourcer depuis la racine du projet : relance le script dans `nix develop` si une
# commande manque, ou si godot n'est pas à la version du projet (config/features).
# Avec « godot » en argument, définit aussi GODOT, ou s'arrête si sa version ne va pas.
# Usage : ORIG_ARGS=("$@"); . tools/nix-shell-reenter.sh godot zip ...
GODOT_PROJET="$(sed -nE 's/^config\/features=.*"([0-9]+\.[0-9]+)".*/\1/p' project.godot)"

_godot_ok() {
	command -v "$1" >/dev/null || return 1
	[ -n "$GODOT_PROJET" ] || return 0
	case "$("$1" --version 2>/dev/null)" in "$GODOT_PROJET".*) return 0 ;; esac
	return 1
}
_present() {
	if [ "$1" = godot ]; then _godot_ok "${GODOT:-godot}"; else command -v "$1" >/dev/null; fi
}

if [ -z "${IN_NIX_SHELL:-}" ] && [ -f flake.nix ] && command -v nix >/dev/null; then
	for _c in "$@"; do
		if ! _present "$_c"; then
			echo "« $_c » absent ou à une autre version : relance dans nix develop" >&2
			# le cd vers la racine a pu invalider $0 : chemin retrouvé depuis la racine
			_script="$PWD/$(basename "$0")"
			[ -f "$_script" ] || _script="$PWD/tools/$(basename "$0")"
			exec nix develop "$PWD" --command "$_script" "${ORIG_ARGS[@]}"
		fi
	done
fi

for _c in "$@"; do
	[ "$_c" = godot ] || continue
	if [ -z "${GODOT:-}" ]; then
		GODOT="$(command -v godot || true)"
		if ! _godot_ok "${GODOT:-godot}"; then
			# Godot téléchargé à la main : le plus récent de la version du projet
			_g="$(find "$HOME/Apps" "$HOME/apps" -maxdepth 1 -name "Godot_v$GODOT_PROJET*_linux.x86_64" 2>/dev/null | sort -V | tail -1 || true)"
			GODOT="${_g:-$GODOT}"
		fi
	fi
	if [ -n "$GODOT" ] && command -v "$GODOT" >/dev/null && ! _godot_ok "$GODOT"; then
		echo "$GODOT est en $("$GODOT" --version 2>/dev/null), le projet en $GODOT_PROJET : définir GODOT, ou sous Nix adapter flake.nix (puis nix flake update) et relancer hors de ce shell" >&2
		exit 1
	fi
done
