# Adds the volume button (which also makes the volume keys work) and the battery indicator to Xfce's
# standard panel (/etc/xdg/xfce4/panel/default.xml), next to the network icon (plugin 6, the system tray)
s|^\( *\)<value type="int" value="6"/>|&\n\1<value type="int" value="21"/>\n\1<value type="int" value="22"/>|
s|^\( *\)<property name="plugin-1" .*|&\n\1<property name="plugin-21" type="string" value="pulseaudio"/>\n\1<property name="plugin-22" type="string" value="power-manager-plugin"/>|
