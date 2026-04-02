import socket
import threading
import time
import uuid

HOST = '127.0.0.1'
PORT = 5000
HEARTBEAT_INTERVAL = 4
BUFFER_SIZE = 1024


def send_command(sock: socket.socket, sock_lock: threading.Lock, command: str) -> str:
    with sock_lock:
        sock.sendall(command.encode('utf-8'))
        response = sock.recv(BUFFER_SIZE).decode('utf-8').strip()
    return response


# ─── Thread de heartbeat em background ───────────────────────────────────────

def heartbeat_loop(
    sock: socket.socket,
    sock_lock: threading.Lock,
    node_id: str,
    stop_event: threading.Event
) -> None:

    while not stop_event.is_set():
        try:
            response = send_command(sock, sock_lock, f'HEARTBEAT:{node_id}')
            print(f"  [♥] Heartbeat enviado → {response}")
        except OSError as e:
            if not stop_event.is_set():
                print(f"[!] Erro no heartbeat: {e}")
            break

        stop_event.wait(timeout=HEARTBEAT_INTERVAL)


def main() -> None:
    node_id = input("Digite seu node_id (Enter para gerar automaticamente): ").strip()
    if not node_id:
        node_id = f"node-{str(uuid.uuid4())[:8]}"
        print(f"[*] node_id gerado automaticamente: '{node_id}'")


    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock_lock = threading.Lock()

    try:
        sock.connect((HOST, PORT))
        print(f"[*] Conectado ao servidor em {HOST}:{PORT}")
    except ConnectionRefusedError:
        print(f"[ERRO] Não foi possível conectar em {HOST}:{PORT}. O servidor está rodando?")
        return

    with sock:

        response = send_command(sock, sock_lock, f'REGISTER:{node_id}')
        print(f"[*] Resposta do registro: {response}")

        if response != 'OK:REGISTERED':
            print("[ERRO] Falha no registro. Encerrando.")
            return


        stop_event = threading.Event()
        hb_thread = threading.Thread(
            target=heartbeat_loop,
            args=(sock, sock_lock, node_id, stop_event),
            daemon=True,
            name='HeartbeatThread'
        )
        hb_thread.start()
        print(f"[*] Thread de heartbeat iniciada (intervalo: {HEARTBEAT_INTERVAL}s)\n")


        print("Comandos disponíveis:")
        print("  LIST  → lista todos os nós ativos no servidor")
        print("  QUIT  → desregistra este nó e encerra o cliente\n")

        while True:
            try:
                cmd = input("> ").strip().upper()
            except (EOFError, KeyboardInterrupt):
                # Trata Ctrl+C ou pipe fechado graciosamente
                cmd = 'QUIT'

            if cmd == 'LIST':
                response = send_command(sock, sock_lock, 'LIST')
                nodes_part = response[len('NODES:'):]
                if nodes_part:
                    active = nodes_part.split(',')
                    print(f"[*] Nós ativos ({len(active)}): {', '.join(active)}")
                else:
                    print("[*] Nenhum nó ativo no momento.")

            elif cmd == 'QUIT':
                stop_event.set()
                hb_thread.join(timeout=HEARTBEAT_INTERVAL + 1)

                response = send_command(sock, sock_lock, f'QUIT:{node_id}')
                print(f"[*] Resposta do servidor: {response}")
                break

            elif cmd == '':
                continue

            else:
                print("[!] Comando inválido. Use LIST ou QUIT.")

    print("[*] Cliente encerrado.")


if __name__ == '__main__':
    main()
