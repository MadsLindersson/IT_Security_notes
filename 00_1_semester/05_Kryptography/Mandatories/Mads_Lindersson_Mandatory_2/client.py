import socket
import sys
import json
from os import urandom
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

server_host = "127.0.0.1"
tcp_port = 12000
udp_port = 13000

def startConnection():
    try:
        print("username = client1")
        print("password = client1password")
        username = input("Enter username: ")
        password = input("Enter password: ")

        clientsocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        clientsocket.connect((server_host, tcp_port))

        key = AESGCM.generate_key(bit_length=256)
        aesgcm = AESGCM(key)

        udpsocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udpsocket.sendto(key, (server_host, udp_port))
        udpsocket.close()

        json_login = {
            "username": username,
            "password": password
        }
        
        json_message = json.dumps(json_login)
        encrypted_json = encrypt_message(aesgcm, json_message)
        clientsocket.sendall(encrypted_json)

        server_reply_bytes = clientsocket.recv(2048)
        server_reply = json.loads(decrypt_message(aesgcm, server_reply_bytes))

        if server_reply.get("status") == "LOGIN_OK":
            print("Connection established, you can now write messages (type 'q' to quit)")
            while True:
                message = input("-")
                if message == "q":
                    break
                if message:
                    encrypted_msg = encrypt_message(aesgcm, message)
                    clientsocket.sendall(encrypted_msg)

            clientsocket.close()
            print("Disconnected")
        else:
            print("Connection could not be established")
            clientsocket.close()
    
    except:
        print("Connection to server could not be established")
        sys.exit(0)

def encrypt_message(aesgcm, msg):
    nonce = urandom(12)
    ciphertext = aesgcm.encrypt(nonce, msg.encode("utf-8"), None)
    return nonce + ciphertext

def decrypt_message(aesgcm, data):
    nonce = data[:12]
    ciphertext = data[12:]
    return aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")

startConnection()