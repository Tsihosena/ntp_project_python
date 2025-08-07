# client_clock_gui.py
import tkinter as tk
import socket
import time
import csv  # historique de synchronisation
import os
import threading
from datetime import date
import subprocess
import platform
from tkinter import Toplevel
import subprocess
from tkinter import ttk
import pandas as pd  # si ce n’est pas déjà importé

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from tkcalendar import DateEntry
from datetime import datetime

from tkinter import font  # si non importé

from tkinter import messagebox  # ajouter au début du fichier

SERVER_IP ='127.0.0.1' # Change ça si ton serveur est sur un autre PC
SERVER_PORT = 12345

LOG_FILE = 'log_sync.csv'
offset = 0  # Initialement aucun décalage
auto_sync = False

SERVER_HOSTNAME = "Sedera" 
hostname =  socket.gethostname()
IS_SERVER = (hostname == SERVER_HOSTNAME)
#client_socket.sendto(f"request|{hostname}".encode(), (SERVER_IP, SERVER_PORT))

if hostname == SERVER_HOSTNAME :
    LOG_FILE = os.path.abspath("../Server/log_sync.csv")
else:    
    LOG_FILE = os.path.abspath("log_sync.csv")

# Initialiser le fichier
if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["Nom Client","Heure locale", "Heure serveur", "Décalage (s)", "Heure corrigée"])


def afficher_graphe_tous_clients():
 
    try:
        current_hostname = socket.gethostname()  # nom de la machine actuelle
        SERVER_HOSTNAME = "Sedera"  # Nom du serveur
        
        if current_hostname == SERVER_HOSTNAME :
            LOG_FILE = os.path.abspath("../Server/log_sync.csv")
        else:    
            LOG_FILE = os.path.abspath("log_sync.csv")
        
        clients_offsets = {}

        with open(LOG_FILE, newline='') as file:
            reader = csv.reader(file)
            next(reader)
            for row in reader:
                if len(row) != 5:
                    continue
                client = row[0].strip()
                timestamp = row[1].strip()
                try:
                    offset = float(row[3])
                except ValueError:
                    continue
                if client not in clients_offsets:
                    clients_offsets[client] = []
                clients_offsets[client].append((timestamp, offset))

        if not clients_offsets:
            messagebox.showinfo("Aucun log", "Aucun log trouvé dans le fichier.")
            return

        if current_hostname == SERVER_HOSTNAME:
        
            # ✅ Mode SERVEUR : menu déroulant
            top = Toplevel(root)
            top.title("Visualiser les offsets par client")

            tk.Label(top, text="Sélectionner un client :").pack(pady=5)
            combo = ttk.Combobox(top, values=list(clients_offsets.keys()), state="readonly")
            combo.pack(pady=5)

            def afficher_graphique_selection():
                client = combo.get()
                if not client:
                    return
                afficher_graphe_client(top, client, clients_offsets[client])

            tk.Button(top, text="Afficher le graphe", command=afficher_graphique_selection).pack(pady=10)

        else:
            # ✅ Mode CLIENT : auto-filtrage par nom de machine
            if current_hostname not in clients_offsets:
                messagebox.showwarning("Aucun log", f"Aucun log trouvé pour le client : {current_hostname}")
                return

            afficher_graphe_client(root, current_hostname, clients_offsets[current_hostname])

    except Exception as e:
        lbl_status.config(text=f"❌ Erreur affichage graphe : {e}")


def afficher_graphe_client(parent, client, data):
    try:
        timestamps = [x[0] for x in data]
        offsets = [x[1] for x in data]

        fig = Figure(figsize=(7.5, 4.5), dpi=100)
        ax = fig.add_subplot(111)
        ax.plot(timestamps, offsets, marker='o', color='green')
        ax.set_title(f"Décalage pour {client}")
        ax.set_xlabel("Horodatage")
        ax.set_ylabel("Décalage en secondes")
        ax.grid(True)
        fig.autofmt_xdate(rotation=45)
        fig.tight_layout()

        window_graphe = Toplevel(parent)
        window_graphe.title(f"Graphe offset - {client}")
        canvas_fig = FigureCanvasTkAgg(fig, master=window_graphe)
        canvas_fig.draw()
        canvas_fig.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    except Exception as e:
        messagebox.showerror("Erreur graphique", str(e))

def afficher_log_dans_table():
    try:
        import socket
        current_hostname = socket.gethostname()
        SERVER_HOSTNAME = "Sedera"  # 🔁 À adapter selon ton vrai nom serveur

        if current_hostname == SERVER_HOSTNAME:
            LOG_FILE = os.path.abspath("../Server/log_sync.csv")
        else:
            LOG_FILE = os.path.abspath("log_sync.csv")

        if not os.path.exists(LOG_FILE):
            lbl_status.config(text="❌ Fichier de log introuvable")
            return

        top = tk.Toplevel(root)
        top.title("📋 Historique de synchronisation")
        top.geometry("850x500")
        top.configure(bg="#f0f4f7")

        # ---------- Filtres ----------
        frame_filtres = tk.Frame(top, bg="#f0f4f7")
        frame_filtres.pack(pady=10)

        tk.Label(frame_filtres, text="📅 Choisir une date :", bg="#f0f4f7").grid(row=0, column=0, padx=5)
        date_entry = DateEntry(
            frame_filtres, width=12, font=("Helvetica", 9),
            background='darkblue', foreground='white', borderwidth=1,
            date_pattern='yyyy-mm-dd'
        )
        date_entry.grid(row=0, column=1, padx=5)

        tk.Label(frame_filtres, text="👤 Nom client :", bg="#f0f4f7").grid(row=0, column=2, padx=5)
        client_var = tk.StringVar()
        client_entry = ttk.Combobox(frame_filtres, textvariable=client_var, width=15)
        client_entry.grid(row=0, column=3, padx=5)

        def rechercher():
            selected_date = date_entry.get_date()
            selected_client = client_var.get().strip().lower()
            table.delete(*table.get_children())

            with open(LOG_FILE, newline='') as file:
                reader = csv.reader(file)
                next(reader)
                for row in reader:
                    if len(row) == 5:
                        try:
                            log_date = datetime.strptime(row[1], "%a %b %d %H:%M:%S %Y").date()
                            nom_client = row[0].strip().lower()

                            if log_date == selected_date and (not selected_client or selected_client == nom_client):
                                table.insert("", tk.END, values=row)
                        except:
                            continue
            lbl_status.config(text="🔍 Recherche terminée.")

        def reinitialiser():
            table.delete(*table.get_children())
            client_var.set("")
            date_entry.set_date(date.today())

            clients = set()
            with open(LOG_FILE, newline='') as file:
                reader = csv.reader(file)
                next(reader)
                for row in reader:
                    if len(row) == 5:
                        table.insert("", tk.END, values=row)
                        clients.add(row[0])
            client_entry["values"] = sorted(list(clients))
            lbl_status.config(text="✅ Table réinitialisée.")

        btn_rechercher = tk.Button(frame_filtres, text="🔍 Rechercher", command=rechercher, bg="#1976d2", fg="white")
        btn_rechercher.grid(row=0, column=4, padx=5)

        btn_reset = tk.Button(frame_filtres, text="🔁 Réinitialiser", command=reinitialiser, bg="#757575", fg="white")
        btn_reset.grid(row=0, column=5, padx=5)

        btn_excel = tk.Button(top, text="📂 Ouvrir dans Excel", bg="#4caf50", fg="white", font=("Helvetica", 10, "bold"),
                              command=ouvrir_log)
        btn_excel.pack(pady=10)

        # ---------- Table ----------
        columns = ("Nom Client", "Heure locale", "Heure serveur", "Décalage (s)", "Heure corrigée")
        table = ttk.Treeview(top, columns=columns, show="headings")

        for col in columns:
            table.heading(col, text=col)
            table.column(col, width=150, anchor="center")

        scrollbar = ttk.Scrollbar(top, orient=tk.VERTICAL, command=table.yview)
        table.configure(yscrollcommand=scrollbar.set)

        table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Charger les données au départ
        reinitialiser()

    except Exception as e:
        lbl_status.config(text=f"❌ Erreur affichage log : {e}")



def set_system_time_windows(timestamp):
    # Convertir le timestamp en format date Windows
    corrected_time = time.localtime(timestamp)
    #date_str = time.strftime("%m-%d-%Y", corrected_time)
    time_str = time.strftime("%H:%M:%S", corrected_time)

    try:
        # Définir la date
        #subprocess.run(f'date {date_str}', shell=True, check=True)
        # Définir l’heure
        subprocess.call(f'time {time_str}', shell=True)
        messagebox.showinfo("Succès", f"Heure système mise à jour à {time_str}")
        lbl_status.config(text="🕒 Heure système mise à jour avec succès !")
    except Exception as e:
        lbl_status.config(text=f"❌ Erreur mise à l'heure : {e}")

def set_system_time_linux(timestamp):
    try:
        corrected_time = time.localtime(timestamp)
        date_str = time.strftime("%Y-%m-%d %H:%M:%S", corrected_time)
        # Nécessite sudo
        subprocess.run(['sudo', 'date', '-s', date_str], check=True)
        lbl_status.config(text="🕒 Heure système mise à jour avec succès !")
    except Exception as e:
        lbl_status.config(text=f"❌ Erreur mise à l'heure : {e}")


# Fonction pour synchroniser l'heure avec le serveur
def synchroniser():
    global offset
    try: 
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        client_socket.settimeout(3)

        # Obtenir le nom de la machine locale
        nom_pc = platform.node()
        message = f"request|{nom_pc}".encode()

        T1 = time.time()
        client_socket.sendto(message, (SERVER_IP, SERVER_PORT))
        data, _ = client_socket.recvfrom(1024)
        T4 = time.time()

        T2, T3 = map(float, data.decode().split(','))

        offset = ((T2 - T1) + (T3 - T4)) / 2
        corrected_time = time.time() + offset
        if platform.system() == "Windows":
            set_system_time_windows(corrected_time)
        else:
            set_system_time_linux(corrected_time)

        lbl_status.config(text=f"✅ Décalage appliqué : {offset:.6f} sec")
        
       #messagebox.showinfo("Synchronisation réussie", f"Décalage appliqué : {offset:.6f} sec")

        with open(LOG_FILE, mode='a+', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([
                socket.gethostname(),
                time.ctime(T1),
                time.ctime(T2),
                f"{offset:.6f}",
                time.ctime(corrected_time)
            ])

        client_socket.close()
    except Exception as e:
        lbl_status.config(text=f"❌ Erreur de synchronisation : {e}")

# Fonction pour mettre à jour l'heure locale et synchronisée
def update_clock():
    local_now = time.ctime(time.time())
    lbl_local.config(text=f"🖥️ Heure locale : {local_now}")
    sync_now = time.ctime(time.time() + offset)
    #lbl_sync.config(text=f"⏰ Heure synchronisée : {sync_now}")
    root.after(1000, update_clock)

# Fonction pour lancer la synchronisation automatique
def auto_sync_loop():
    def loop():
        while auto_sync:
            synchroniser()
            time.sleep(interval_var.get())
    threading.Thread(target=loop, daemon=True).start()

# Fonction pour activer/désactiver le mode automatique
def toggle_auto():
    global auto_sync
    auto_sync = bool(auto_var.get())
    if auto_sync:
        lbl_status.config(text="Mode automatique activé")
        auto_sync_loop()
    else:
        lbl_status.config(text="Mode automatique désactivé")
        

def ouvrir_log():
    try:
        hostname = platform.node()

        # Si le fichier log n'existe pas
        if not os.path.exists(LOG_FILE):
            lbl_status.config(text="❌ Fichier de log introuvable")
            return

        if hostname == SERVER_HOSTNAME:
            # Si c’est le serveur → ouvrir le log complet
            if platform.system() == "Windows":
                os.startfile(LOG_FILE)
            elif platform.system() == "Darwin":
                subprocess.call(["open", LOG_FILE])
            else:
                subprocess.call(["xdg-open", LOG_FILE])
            lbl_status.config(text="📂 Log complet ouvert (serveur).")

        else:
            # Si c’est un client → créer un fichier temporaire filtré
            df = pd.read_csv(LOG_FILE)

            # Filtrer selon le nom de l’hôte actuel
            df_client = df[df['Nom Client'] == hostname]

            if df_client.empty:
                lbl_status.config(text="❌ Aucun log trouvé pour ce client.")
                return

            fichier_temp = f"log_{hostname}.csv"
            df_client.to_csv(fichier_temp, index=False)

            # Ouvrir ce fichier filtré
            if platform.system() == "Windows":
                os.startfile(fichier_temp)
            elif platform.system() == "Darwin":
                subprocess.call(["open", fichier_temp])
            else:
                subprocess.call(["xdg-open", fichier_temp])

            lbl_status.config(text=f"📂 Log pour {hostname} ouvert.")

    except Exception as e:
        lbl_status.config(text=f"❌ Erreur ouverture log : {e}")


# Fonction pour générer le PDF du rapport de synchronisation
def generer_pdf():
    try:
        PDF_FILE = "rapport_synchronisation.pdf"
        c = canvas.Canvas(PDF_FILE, pagesize=A4)
        width, height = A4

        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, height - 50, "Rapport de Synchronisation NTP-like")

        c.setFont("Helvetica", 12)
        c.drawString(50, height - 70, f"Généré le : {time.ctime()}")

        headers = ["Nom PC", "Heure locale", "Heure serveur", "Décalage (s)", "Heure corrigée"]
        x_positions = [40, 110, 220, 330, 430] # adapté pour 5 colonnes

        y = height - 100

        c.setFont("Helvetica-Bold", 11)
        for i, header in enumerate(headers):
            c.drawString(x_positions[i], y, header)

        y -= 20
        c.setFont("Courier", 7)

        with open(LOG_FILE, newline='') as file:
            reader = csv.reader(file)
            next(reader)
            for row in reader:
                if len(row) != 5:
                    continue
                # 👉 Ne montrer que les données du client actuel sauf si on est sur le serveur
                if not IS_SERVER and row[0] != hostname:
                     continue
                try:
                    c.rect(35, y - 2, 520, 15, stroke=1, fill=0)
                    for i in range(5):
                        texte = str(row[i]).strip()
                        c.drawString(x_positions[i], y, texte)
                    y -= 15
                    if y < 60:
                        c.showPage()
                        y = height - 50
                        c.setFont("Courier", 10)
                except Exception as e:
                    print("⚠️ Erreur ligne ignorée :", row, "->", e)

        c.setFont("Helvetica-Oblique", 10)
        c.drawString(50, 30, "Projet de synchronisation horloge réseau (NTP-like)")

        c.save()
        lbl_status.config(text=f"📄 Rapport PDF généré avec succès !")
    except Exception as e:
        lbl_status.config(text=f"❌ Erreur PDF : {e}")
        
# Fonction pour générer un PDF filtré par date
def generer_pdf_filtre():
    try:
        # Convertir la date sélectionnée en format du fichier CSV (ex: 'Tue Jul 09')
        selected_date = datetime.strptime(date_entry.get(), "%Y-%m-%d")
        day = selected_date.day
        date_filtre = selected_date.strftime("%a %b") + f" {day:2}"

        if not date_filtre:
            lbl_status.config(text="❌ Veuillez entrer une date")
            return

        PDF_FILE = "rapport_synchronisation_filtré.pdf"
        c = canvas.Canvas(PDF_FILE, pagesize=A4)
        width, height = A4

        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, height - 50, f"Rapport Synchronisation - {date_filtre}")

        c.setFont("Helvetica", 12)
        c.drawString(50, height - 70, f"Généré le : {time.ctime()}")

        headers = ["Nom PC","Heure locale", "Heure serveur", "Décalage (s)", "Heure corrigée"]
        x_positions = [40, 110, 220, 330, 430]   # adapté pour 5 colonnes

        y = height - 100

        c.setFont("Helvetica-Bold", 11)
        for i, header in enumerate(headers):
            c.drawString(x_positions[i], y, header)

        y -= 20
        c.setFont("Courier", 7)

        found = False  # Pour savoir si on a au moins une ligne correspondante

        with open(LOG_FILE, newline='') as file:
            reader = csv.reader(file)
            next(reader)
            for row in reader:
                if len(row) != 5:
                    continue
                
                 # 👉 Ne montrer que les données du client actuel sauf si on est sur le serveur
                if not IS_SERVER and row[0] != hostname:
                     continue
                if not row[1].startswith(date_filtre):
                    continue

                found = True
                c.rect(35, y - 2, 520, 15, stroke=1, fill=0)
                for i in range(5):
                    texte = str(row[i]).strip()
                    c.drawString(x_positions[i], y, texte)

                y -= 15
                if y < 60:
                    c.showPage()
                    y = height - 50
                    c.setFont("Courier", 10)

        if not found:
            lbl_status.config(text=f"❌ Aucune donnée trouvée pour : {date_filtre}")
            return

        c.setFont("Helvetica-Oblique", 10)
        c.drawString(50, 30, "Projet NTP-like - PDF filtré par date")
        c.save()
        lbl_status.config(text="✅ PDF filtré généré avec succès !")

    except Exception as e:
        lbl_status.config(text=f"❌ Erreur PDF : {e}")

# Afficher le graphe des offsets
def afficher_graphe():
    try:
        timestamps = []
        offsets = []

        with open(LOG_FILE, newline='') as file:
            reader = csv.reader(file)
            next(reader)
            for row in reader:
                if len(row) != 5:
                    continue
                timestamps.append(row[1])# Convertir en datetime si nécessaire
                # Convertir l'heure locale en timestamp pour le graphe
                offsets.append(float(row[3]))

        fig = Figure(figsize=(7.5, 4.5), dpi=100)  # ✅ Plus grand
        ax = fig.add_subplot(111)
        ax.plot(timestamps, offsets, marker='o', color='blue')
        ax.set_title("Décalage entre client et serveur (offset)")
        ax.set_xlabel("Horodatage (client)")
        ax.set_ylabel("Décalage en secondes")
        ax.grid(True)

        fig.autofmt_xdate(rotation=45)  # Rotation pour mieux lire
        fig.tight_layout()  # ✅ Important pour que tout s'affiche bien

        top = Toplevel(root)
        top.title("Graphe des offsets")
        canvas_fig = FigureCanvasTkAgg(fig, master=top)
        canvas_fig.draw()
        canvas_fig.get_tk_widget().pack(fill=tk.BOTH, expand=True)  # ✅ Remplit la fenêtre

    except Exception as e:
        lbl_status.config(text=f"❌ Erreur affichage graphe : {e}")

# Interface graphique modernisée avec grille
root = tk.Tk()
root.title("Horloge NTP-like synchronisée")
root.geometry("780x580")
root.resizable(False, False)
root.configure(bg="#f0f4f7")

interval_var = tk.IntVar(value=10)

# Style principal
style_title = {"font": ("Helvetica", 18, "bold"), "bg": "#f0f4f7", "fg": "#2c3e50"}
style_label = {"font": ("Helvetica", 12), "bg": "#f0f4f7", "fg": "#34495e"}
style_status = {"font": ("Helvetica", 11), "bg": "#f0f4f7", "fg": "#8e44ad"}
btn_style = {"font": ("Helvetica", 10, "bold"), "width": 28, "height": 1, "padx": 5, "pady": 5}

# Titre
tk.Label(root, text="Client NTP-like avec horloge animée", **style_title).pack(pady=15)

# Cadre principal
main_frame = tk.Frame(root, bg="#f0f4f7")
main_frame.pack()

# Heure locale et synchronisée
heure_frame = tk.Frame(main_frame, bg="#f0f4f7")
heure_frame.grid(row=0, column=0, columnspan=2, pady=10)

lbl_local = tk.Label(heure_frame, text="🖥️ Heure locale : -", **style_label)
lbl_local.pack(pady=2)

#lbl_sync = tk.Label(heure_frame, text="⏰ Heure synchronisée : -", **style_label)
#lbl_sync.pack(pady=2)

lbl_status = tk.Label(heure_frame, text="Appuie sur le bouton pour synchroniser", **style_status)
lbl_status.pack(pady=5)

# Boutons d'action (2 colonnes)
btns_frame = tk.Frame(main_frame, bg="#f0f4f7")
btns_frame.grid(row=1, column=0, columnspan=2)

tk.Button(btns_frame, text="Synchroniser avec le serveur", command=synchroniser, bg="#27ae60", fg="white", **btn_style).grid(row=4, column=2, padx=10, pady=5)

tk.Button(btns_frame, text="Générer rapport PDF complet", command=generer_pdf, bg="#8e44ad", fg="white", **btn_style).grid(row=1, column=0, padx=10, pady=5)
tk.Button(btns_frame, text="Ouvrir le log dans Excel", command=ouvrir_log, bg="#2980b9", fg="white", **btn_style).grid(row=2, column=0, padx=10, pady=5)
tk.Button(btns_frame, text="Afficher le log", command=afficher_log_dans_table, bg="#f39c12", fg="black", **btn_style).grid(row=3, column=0, padx=10, pady=5)
tk.Button(btns_frame, text="Afficher le graphe des offsets", command=afficher_graphe_tous_clients, bg="#f39c12", fg="black", **btn_style).grid(row=4, column=0, padx=10, pady=5)

tk.Label(btns_frame, text="📅 Choisir la date pour le PDF :", **style_label).grid(row=5, column=0, padx=5)

date_entry = DateEntry(
    btns_frame,
    width=10,
    font=("Helvetica", 9),
    background='darkblue',
    foreground='white',
    borderwidth=1,
    date_pattern='yyyy-mm-dd'
)
date_entry.grid(row=5, column=1, padx=5)

tk.Button(btns_frame, text="Générer PDF filtré", command=generer_pdf_filtre, bg="#e67e22", fg="black", **btn_style).grid(row=6, column=0,  pady=5)

# Auto-sync
frame_auto = tk.Frame(main_frame, bg="#f0f4f7")
frame_auto.grid(row=2, column=0, columnspan=2, pady=10)

tk.Label(frame_auto, text="⏱️ Intervalle auto-sync (sec) :", **style_label).grid(row=0, column=2, padx=5)
interval_menu = tk.OptionMenu(frame_auto, interval_var, 5, 10, 30)
interval_menu.config(font=("Helvetica", 10), bg="white")
interval_menu.grid(row=0, column=3, padx=1)

auto_var = tk.IntVar()
auto_check = tk.Checkbutton(frame_auto, text="Activer le mode automatique", variable=auto_var, command=toggle_auto, bg="#f0f4f7", font=("Helvetica", 11)) 
auto_check.grid(row=1, column=2, columnspan=2, pady=2)

# PDF filtré par date
#frame_date = tk.Frame(main_frame, bg="#f0f4f7")
#frame_date.grid(row=3, column=0, columnspan=2, pady=5)

#tk.Label(frame_date, text="📅 Choisir la date pour le PDF :", **style_label).grid(row=0, column=0, padx=5)

#date_entry = DateEntry(
 #   frame_date,
  #  width=10,
   # font=("Helvetica", 9),
    #background='darkblue',
    #foreground='white',
    #borderwidth=1,
    #date_pattern='yyyy-mm-dd'
#)
#date_entry.grid(row=0, column=1, padx=5)

#tk.Button(main_frame, text="Générer PDF filtré", command=generer_pdf_filtre, bg="#e67e22", fg="black", **btn_style).grid(row=4, column=0, columnspan=2, pady=15)


# Création de la barre de menu
menu_bar = tk.Menu(root)

# --- Menu Fichier ---
menu_fichier = tk.Menu(menu_bar, tearoff=0)
menu_fichier.add_command(label="Ouvrir le fichier log", command=ouvrir_log)
menu_fichier.add_separator()
menu_fichier.add_command(label="Quitter", command=root.quit)
menu_bar.add_cascade(label="Fichier", menu=menu_fichier)

# --- Menu Outils ---
menu_outils = tk.Menu(menu_bar, tearoff=0)
menu_outils.add_command(label="Synchroniser avec le serveur", command=synchroniser)
menu_outils.add_command(label="Générer rapport PDF complet", command=generer_pdf)
menu_outils.add_command(label="Générer rapport PDF filtré", command=generer_pdf_filtre)
menu_outils.add_command(label="Afficher le graphe des offsets", command=afficher_graphe_tous_clients)
menu_bar.add_cascade(label="Outils", menu=menu_outils)

# --- Menu Aide ---
menu_aide = tk.Menu(menu_bar, tearoff=0)
menu_aide.add_command(label="À propos", command=lambda: tk.messagebox.showinfo("À propos", "Projet NTP-like\nAuteur: Tsihosena\nVersion 1.0"))
menu_bar.add_cascade(label="Aide", menu=menu_aide)

# Ajout de la barre de menu à la fenêtre principale
root.config(menu=menu_bar)


update_clock()
root.mainloop()
