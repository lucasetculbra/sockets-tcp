# Gerenciador de Nós Ativos — Sockets TCP

Sistema cliente-servidor de gerenciamento de nós ativos implementado com sockets TCP puros em Python 3. Nenhuma biblioteca externa é necessária.

## Requisitos

- Python 3.10 ou superior

## Estrutura

```
server.py   Servidor TCP que gerencia os nós registrados
client.py   Cliente TCP que se registra e envia heartbeats automáticos
```

## Como executar

### 1. Iniciar o servidor

Abra um terminal e execute:

```
python server.py
```

O servidor irá escutar na porta **5000**. Mantenha este terminal aberto.

### 2. Iniciar um ou mais clientes

Em outro terminal (repita para quantos clientes quiser):

```
python client.py
```

Ao iniciar, o cliente solicita um `node_id`. Pressione **Enter** para gerar um ID automático.

## Comandos disponíveis no cliente

| Comando | Descrição |
|---------|-----------|
| `LIST`  | Exibe todos os nós ativos no servidor no momento |
| `QUIT`  | Desregistra o nó e encerra o cliente |

## Protocolo de comunicação

A comunicação é feita por texto UTF-8 sobre TCP:

| Mensagem enviada        | Resposta do servidor              |
|-------------------------|-----------------------------------|
| `REGISTER:<node_id>`    | `OK:REGISTERED`                   |
| `HEARTBEAT:<node_id>`   | `OK:HEARTBEAT`                    |
| `LIST`                  | `NODES:<n1>,<n2>,...` ou `NODES:` |
| `QUIT:<node_id>`        | `OK:BYE`                          |
| Comando inválido        | `ERROR:UNKNOWN_COMMAND`           |

## Regra de expiração

Um nó é considerado **inativo** se não enviar um heartbeat por mais de **10 segundos** e não aparecerá na resposta do comando `LIST`. O cliente envia heartbeats automaticamente a cada **4 segundos** em background.

## Encerrando

- **Cliente:** digite `QUIT` ou pressione `Ctrl+C`.
- **Servidor:** pressione `Ctrl+C` no terminal onde ele está rodando.
