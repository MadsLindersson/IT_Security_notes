import socket
import json
import bcrypt
from os import urandom
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

server_host = "127.0.0.1"
tcp_port = 12000
udp_port = 13000
accounts = {"client1": '$2b$16$u6ICB8a/Iu8WuXvacZMXq.EVbxWnhM/SJCjHOXstjw4sB4VJsNwa6'}

def createServer():
    serversocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serversocket.bind((server_host, tcp_port))
    serversocket.listen(1)
    serversocket.settimeout(1.0) #Timeout er nødsaget for at kunne lukke serveren med CTRL + C i terminalen.

    udpsocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udpsocket.bind((server_host, udp_port))
    udpsocket.settimeout(5.0)

    print("server has startet")
    while True:
        try:
            (clientsocket, address) = serversocket.accept()
            print("Connection from:", address)

            udp_data = udpsocket.recvfrom(1024)
            key = udp_data[0]
            aesgcm = AESGCM(key)

            request_bytes = clientsocket.recv(2048)
            request_decrypted = decrypt_message(aesgcm, request_bytes)
            login = validateLogin(request_decrypted)

            if login[0]:
                print("Client:", login[1], "has connected")

                msg = {
                    "status": "LOGIN_OK",
                }

                json_msg = json.dumps(msg)
                msg_encrypted = encrypt_message(aesgcm, json_msg)
                clientsocket.sendall(msg_encrypted)

                try:
                    while True:
                        message = clientsocket.recv(2048)
                        if not message:
                            print("Client disconected")
                            break
                        decrypted_message = decrypt_message(aesgcm, message)
                        print(login[1], ":", decrypted_message)
                except Exception as e:
                    print(f"Something went wrong: {e}")
                finally:
                    clientsocket.close()
            else:
                print("Client tried to connect, but had bad login")
                failed_msg = json.dumps({"status": "LOGIN_FAILED"})
                clientsocket.sendall(encrypt_message(aesgcm, failed_msg))
                clientsocket.close()
            
        except socket.timeout:
            continue

def validateLogin(request):
    loginCred = unpackRequestToLogin(request)

    if loginCred[0] not in accounts:
        return [False, None]
    
    if bcrypt.checkpw(loginCred[1].encode("utf-8"), accounts[loginCred[0]].encode("utf-8")):
        return [True, loginCred[0]]
    else:
        return [False, None]

def unpackRequestToLogin(request):
    data = json.loads(request)

    username = data.get("username")
    password = data.get("password")

    return [username, password]

def encrypt_message(aesgcm, msg):
    nonce = urandom(12)
    ciphertext = aesgcm.encrypt(nonce, msg.encode("utf-8"), None)
    return nonce + ciphertext

def decrypt_message(aesgcm, data):
    nonce = data[:12]
    ciphertext = data[12:]
    return aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")

createServer()