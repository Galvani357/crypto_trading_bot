import subprocess
import sys
import os
import time

# Chemins des scripts à lancer
BOT_SCRIPT = os.path.join(os.path.dirname(__file__), 'main.py')
DASHBOARD_SCRIPT = os.path.join(os.path.dirname(__file__), 'dashboard_app.py')

# Lance le bot principal
bot_proc = subprocess.Popen([sys.executable, BOT_SCRIPT])

# Petite pause pour laisser le bot démarrer (optionnel)
time.sleep(2)

# Lance le dashboard web
dashboard_proc = subprocess.Popen([sys.executable, DASHBOARD_SCRIPT])

print("\nLes deux processus sont lancés :\n- Bot principal (main.py)\n- Dashboard web (dashboard_app.py)\n")
print("Pour arrêter, faites Ctrl+C dans ce terminal.\n")

try:
    # Attend que les deux processus se terminent
    bot_proc.wait()
    dashboard_proc.wait()
except KeyboardInterrupt:
    print("\nArrêt demandé, fermeture des processus...")
    bot_proc.terminate()
    dashboard_proc.terminate()
    bot_proc.wait()
    dashboard_proc.wait()
    print("Arrêt complet.")
