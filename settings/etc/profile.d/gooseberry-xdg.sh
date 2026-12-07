# Gooseberry OS: /etc/xdg/gooseberry comes first in XDG_CONFIG_DIRS. It
# holds the Gooseberry defaults of other packages (Openbox, picom,
# autostart entries) without editing their own files.
case ":${XDG_CONFIG_DIRS:-}:" in
	*:/etc/xdg/gooseberry:*) ;;
	*) XDG_CONFIG_DIRS="/etc/xdg/gooseberry:${XDG_CONFIG_DIRS:-/etc/xdg}"
	   export XDG_CONFIG_DIRS ;;
esac
