#!/usr/bin/env bash
# Joue une seule partie pilotée par un bot (tools/capture_media.gd) et en tire :
#   - les captures         export/Linux/screenshots/*.png (1440x810)
#   - les GIF du README    docs/training.gif et docs/arcade.gif (480x270)
#   - le GIF de promotion  export/promo/type_to_fight.gif (480x270, extraits et
#                          légendes de tools/promo_segments.sh)
# Ouvre une fenêtre du jeu. Nécessite ffmpeg. Les images existantes ne sont
# remplacées que si toutes les nouvelles sont prêtes.
#
# Usage : ./generate_media.sh [screenshots|gif|video]   (par défaut captures et GIF)
#   video : export/promo/type_to_fight.mp4, seulement à la demande (en 1920x1080 avec
#           le son : enregistrement à part, par tools/promo_video.sh)
# Variable : GODOT (chemin de Godot s'il n'est pas dans le PATH)
set -euo pipefail

cd "$(dirname "$0")"

ONLY="${1:-}"
case "$ONLY" in
	""|screenshots|gif) ;;
	video) exec tools/promo_video.sh ;;
	*) echo "Argument inconnu ($ONLY) : screenshots, gif ou video" >&2; exit 1 ;;
esac

ORIG_ARGS=("$@"); . tools/nix-shell-reenter.sh godot ffmpeg

FPS=30
SCREENSHOTS_DIR="export/Linux/screenshots"
GIF_DIR="docs"
GIF_FPS=15
PROMO_GIF="export/promo/type_to_fight.gif"
PROMO_GIF_FPS=12
FONT="src/UI/Controls/Shared/Jersey10.ttf"
# poids maximal visé par GIF : 1,5 Mo
GIF_MAX_BYTES=1500000
# pixel art : peu de couleurs, sans tramage ; seule la zone modifiée est réencodée
PALETTE="split[a][b];[a]palettegen=max_colors=64:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle"

if ! command -v "${GODOT:-}" >/dev/null; then
	echo "Godot introuvable : définir la variable GODOT" >&2
	exit 1
fi
command -v ffmpeg >/dev/null || { echo "ffmpeg est requis" >&2; exit 1; }

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "Partie en cours (une fenêtre du jeu s'ouvre)"
# Son muet et sans vsync : le jeu dépasse le temps réel.
# XDG_DATA_HOME temporaire : données vierges, sauvegarde du joueur intacte
XDG_DATA_HOME="$WORK/data" SCENARIO=media OUT="$WORK" ONLY="$ONLY" COMPLETE="$WORK/complete.txt" \
	timeout 900 "$GODOT" --path . --fixed-fps "$FPS" --disable-vsync --audio-driver Dummy \
	--script res://tools/capture_media.gd >"$WORK/godot.log" 2>&1 || true
if [ ! -e "$WORK/complete.txt" ]; then
	tail -20 "$WORK/godot.log" >&2
	echo "Partie incomplète : images précédentes conservées" >&2
	exit 1
fi

if [ "$ONLY" != "screenshots" ]; then
	mkdir -p "$WORK/gif"
	for mode in training arcade; do
		ffmpeg -v error -y -framerate "$FPS" -i "$WORK/$mode/%05d.png" \
			-vf "fps=$GIF_FPS,$PALETTE" "$WORK/gif/$mode.gif"
	done

	# GIF de promotion : extraits de la même partie, légendes en fondu, écrites en
	# 1440x810 puis réduites (fichiers texte : pas d'échappement des « : »)
	. tools/promo_segments.sh
	INPUTS=()
	GRAPH=""
	CONCAT=""
	i=0
	for segment in "${SEGMENTS[@]}"; do
		IFS=: read -r scenario start end caption_y caption <<< "$segment"
		INPUTS+=(-framerate "$FPS" -i "$WORK/${scenario#promo_}/%05d.png")
		caption_filter=""
		if [ -n "$caption" ]; then
			echo "$caption" > "$WORK/caption$i.txt"
			caption_filter=",scale=1440:810:flags=neighbor,drawtext=fontfile=$FONT:textfile=$WORK/caption$i.txt:fontsize=36:fontcolor=0xFFC83C:x=(w-text_w)/2:y=h*$caption_y:borderw=6:bordercolor=black:alpha='min(1,max(0,min(t-0.6,$end-$start-0.6-t)/0.4))',scale=480:270:flags=neighbor"
		fi
		GRAPH+="[$i:v]trim=start=$start:end=$end,setpts=PTS-STARTPTS$caption_filter[v$i];"
		CONCAT+="[v$i]"
		i=$((i + 1))
	done
	ffmpeg -v error -y "${INPUTS[@]}" \
		-filter_complex "$GRAPH${CONCAT}concat=n=$i:v=1,fps=$PROMO_GIF_FPS,$PALETTE" "$WORK/promo.gif"
fi

# Tout est prêt : remplacement des images
if [ "$ONLY" != "gif" ]; then
	mkdir -p "$SCREENSHOTS_DIR"
	rm -f "${SCREENSHOTS_DIR:?}"/*.png
	cp "$WORK"/shots/*.png "$SCREENSHOTS_DIR/"
	echo "Captures : $SCREENSHOTS_DIR ($(ls "$WORK/shots" | wc -l) images)"
fi
if [ "$ONLY" != "screenshots" ]; then
	mkdir -p "$GIF_DIR" "$(dirname "$PROMO_GIF")"
	cp "$WORK"/gif/*.gif "$GIF_DIR/"
	cp "$WORK/promo.gif" "$PROMO_GIF"
	for gif in "$GIF_DIR/training.gif" "$GIF_DIR/arcade.gif" "$PROMO_GIF"; do
		echo "GIF      : $gif ($(du -h "$gif" | cut -f1))"
		if (( $(stat -c %s "$gif") > GIF_MAX_BYTES )); then
			echo "Attention : $gif au-delà de 1,5 Mo" >&2
		fi
	done
fi
