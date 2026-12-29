#!/bin/bash
# Enlaza la skill en Claude Code, Codex y Antigravity. No borra ni sobrescribe nada.
s="$(cd "$(dirname "$0")" && pwd)/roblox-map-builder"
for d in "$HOME/.claude/skills" "$HOME/.agents/skills" "$HOME/.gemini/config/skills"; do
	mkdir -p "$d"
	if [ -e "$d/roblox-map-builder" ] || [ -L "$d/roblox-map-builder" ]; then echo "ya existe, no lo toco: $d/roblox-map-builder"; else ln -s "$s" "$d/roblox-map-builder" && echo "instalada en $d"; fi
done
