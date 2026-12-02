#!/bin/bash
# Fonts and music are not stored in git. Every font is OFL (free to fetch and use); Mixkit music may not be redistributed as a file.
# Fonts come from raw.githubusercontent.com (github.com/.../raw is blocked in Claude Code cloud sessions).
set -e; cd "$(dirname "$0")"; mkdir -p fonts music
G=https://raw.githubusercontent.com/google/fonts/main/ofl
get(){ [ -s "fonts/$1" ] || curl -sSL -o "fonts/$1" "$G/$2"; }
get Inter.ttf "inter/Inter%5Bopsz,wght%5D.ttf"                       # SHVR body
get PlusJakartaSans.ttf "plusjakartasans/PlusJakartaSans%5Bwght%5D.ttf"   # SHVR headings
get Montserrat.ttf "montserrat/Montserrat%5Bwght%5D.ttf"            # That 1 Painter (twin of Proxima Nova)
get DMSans.ttf "dmsans/DMSans%5Bopsz,wght%5D.ttf"                   # That 1 Painter, Pink's, ResiBrands body
get Oswald.ttf "oswald/Oswald%5Bwght%5D.ttf"                        # Pink's (twin of DDCHardware)
get FrancoisOne.ttf "francoisone/FrancoisOne-Regular.ttf"           # Monty's
get Overpass.ttf "overpass/Overpass%5Bwght%5D.ttf"                  # Monty's body
get Jost.ttf "jost/Jost%5Bwght%5D.ttf"                              # Action Exteriors, Garage Up (twin of Futura Now)
get Bungee.ttf "bungee/Bungee-Regular.ttf"                          # EleFence
get NunitoSans.ttf "nunitosans/NunitoSans%5BYTLC,opsz,wdth,wght%5D.ttf"   # EleFence body
get SpaceGrotesk.ttf "spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf"      # ResiBrands
[ -s music/discover.mp3 ] || curl -sSL -A "Mozilla/5.0" -o music/discover.mp3 "https://assets.mixkit.co/music/587/587.mp3"
for f in fonts/*.ttf; do file -b "$f" | grep -q "TrueType\|OpenType" || { echo "bad download: $f"; exit 1; }; done
ls fonts music
