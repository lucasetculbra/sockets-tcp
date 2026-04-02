import socket
import threading
import time

HOST = '0.0.0.0'
PORT = 5000
NODE_TIMEOUT = 10
BUFFER_SIZE = 1024

nodes: dict[str, float] = {}
nodes_lock = threading.Lock()


def process_command(message: str) -> str:
    if message.startswith('REGISTER:'):
        node_id = message[len('REGISTER:'):]
        with nodes_lock:
            nodes[node_id] = time.time()
        print(f"[REGISTER ] Nó registrado:   '{node_id}'")
        return 'OK:REGISTERED'

    elif message.startswith('HEARTBEAT:'):
        node_id = message[len('HEARTBEAT:'):]
        with nodes_lock:
            if node_id in nodes:
                nodes[node_id] = time.time()
        print(f"[HEARTBEAT] Heartbeat de:    '{node_id}'")
        return 'OK:HEARTBEAT'

    elif message == 'LIST':
        now = time.time()
        with nodes_lock:
            active_nodes = [
                nid for nid, last_seen in nodes.items()
                if now - last_seen <= NODE_TIMEOUT
            ]
        print(f"[LIST     ] Nós ativos:       {active_nodes}")
        return f"NODES:{','.join(active_nodes)}"

    elif message.startswith('QUIT:'):
        node_id = message[len('QUIT:'):]
        with nodes_lock:
            nodes.pop(node_id, None)
        print(f"[QUIT     ] Nó desconectado: '{node_id}'")
        return 'OK:BYE'

    else:
        print(f"[ERROR    ] Comando inválido: '{message}'")
        return 'ERROR:UNKNOWN_COMMAND'



def handle_client(conn: socket.socket, addr: tuple) -> None:
    print(f"[+] Conexão recebida de {addr}")
    with conn:
        while True:
            try:
                data = conn.recv(BUFFER_SIZE)
                if not data:
                    break

                message = data.decode('utf-8').strip()
                response = process_command(message)
                conn.sendall(response.encode('utf-8'))

                if message.startswith('QUIT:'):
                    break

            except ConnectionResetError:
                print(f"[!] Conexão resetada por {addr}")
                break
            except OSError as e:
                print(f"[!] Erro de socket com {addr}: {e}")
                break

    print(f"[-] Conexão encerrada: {addr}")



def cleanup_expired_nodes() -> None:
    while True:
        time.sleep(NODE_TIMEOUT)
        now = time.time()
        with nodes_lock:
            expired = [
                nid for nid, last_seen in nodes.items()
                if now - last_seen > NODE_TIMEOUT
            ]
            for nid in expired:
                del nodes[nid]
                print(f"[EXPIRED  ] Nó removido por timeout: '{nid}'")



def main() -> None:
    cleaner = threading.Thread(target=cleanup_expired_nodes, daemon=True, name='NodeCleaner')
    cleaner.start()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_sock:
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind((HOST, PORT))
        server_sock.listen()
        print(f"[*] Servidor escutando em {HOST}:{PORT}  (timeout de nó: {NODE_TIMEOUT}s)")
        print("[*] Aguardando conexões... (Ctrl+C para encerrar)\n")

        while True:
            try:
                conn, addr = server_sock.accept()
                client_thread = threading.Thread(
                    target=handle_client,
                    args=(conn, addr),
                    daemon=True,
                    name=f'Client-{addr}'
                )
                client_thread.start()
            except KeyboardInterrupt:
                print("\n[*] Servidor encerrado pelo operador.")
                break


if __name__ == '__main__':
    main()
