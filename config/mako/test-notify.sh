#!/usr/bin/env bash
# Envía una notificación de prueba a mako (sin necesitar libnotify)
makoctl reload
gdbus call --session \
  --dest org.freedesktop.Notifications \
  --object-path /org/freedesktop/Notifications \
  --method org.freedesktop.Notifications.Notify \
  prueba 0 "" "Hola mato5" "Notificación de prueba" "[]" "{}" 6000
