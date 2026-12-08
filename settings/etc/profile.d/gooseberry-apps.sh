# Gooseberry OS: in the Cocon session only, /usr/share/gooseberry comes
# first in XDG_DATA_DIRS. Its applications/ folder holds copies of a few
# desktop entries with NoDisplay=true (tools pulled in as dependencies,
# such as picom, Vim or a second terminal), so they stay out of the app
# grid. Other desktops on the same system keep their full menus.
# cocon-session reads /etc/profile.d with _COCON_SESSION_ENV set.
if [ -n "${_COCON_SESSION_ENV:-}" ]; then
	case ":${XDG_DATA_DIRS:-}:" in
		*:/usr/share/gooseberry:*) ;;
		*) XDG_DATA_DIRS="/usr/share/gooseberry:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
		   export XDG_DATA_DIRS ;;
	esac
fi
