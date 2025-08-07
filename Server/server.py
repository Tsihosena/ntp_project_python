import socket
import time
import csv
import os

HOST = '0.0.0.0'
PORT = 12345

LOG_FILE = "log_sync.csv"

# Création du socket UDP
server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server_socket.bind((HOST, PORT))

print(f"[SERVER] Serveur NTP-like en écoute sur le port {PORT}...")

while True:
    data, client_addr = server_socket.recvfrom(1024)

    try:
        # Décodage du message et extraction du nom du client
        message = data.decode()
        parts = message.split('|')

        if len(parts) == 2 and parts[0] == "request":
            nom_client = parts[1]
        else:
            nom_client = "inconnu"

        print(f"[SERVER] Requête reçue de {client_addr} - Nom du client : {nom_client}")

        # T2 : Heure de réception
        T2 = time.time()

        time.sleep(0.005)  # Simulation d’un petit délai

        # T3 : Heure d'envoi de la réponse
        T3 = time.time()

        offset = (T3 - T2) / 2
        heure_corrigee = time.ctime(T3 + offset)
        
        # Initialiser le fichier
        if not os.path.exists(LOG_FILE):
            with open(LOG_FILE, mode='w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Nom Client","Heure locale", "Heure serveur", "Décalage (s)", "Heure corrigée"])
        with open(LOG_FILE, mode='a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([
                nom_client,            # ✅ utiliser le vrai nom du client
                time.ctime(T2),
                time.ctime(T3),
                f"{offset:.6f}",
                heure_corrigee
    ])

        # Envoi des timestamps
        response = f"{T2},{T3}"
        server_socket.sendto(response.encode(), client_addr)

    except Exception as e:
        print(f"[ERREUR] {e}")
