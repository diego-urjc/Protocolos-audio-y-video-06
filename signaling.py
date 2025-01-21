import asyncio
import json
import sys

from datetime import datetime

signal_port = int(sys.argv[1])

class SignallingServerProtocol(asyncio.DatagramProtocol):
    def __init__(self):
        self.servers = {}  # Almacena servidores registrados
        self.clients = {}  # Almacena clientes registrados
        self.sesiones = []
        self.indice_cliente = 0
        self.indice_navegador = 0

    def log (self):
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

        return timestamp

    def datagram_received(self, data, addr):
        try:
            message = json.loads(data.decode())
            if message['type'] == 'REGISTER_CLIENT':
                client_ip = message.get('client_ip')
                client_port = message.get('client_port')
                client_session = message.get('session')
                client_video = message.get('video')
                addr = (client_ip, client_port)

                if client_session in self.clients:
                    print(f"Ya hay un cliente con la misma sesión: {client_session}")
                else:
                    self.clients[client_session] = addr
                    client_session_dict = {'Sesión': client_session, 'Addr': addr, 'Video': client_video}
                    self.sesiones.append(client_session_dict)
                    print(f"{self.log()} Se ha registrado un cliente con la sesion: {client_session} desde {addr}")
                    print()

            elif message['type'] == 'REGISTER_SERVER':
                print(f'{self.log()} Servidor frontal resgistrado desde:', addr)
                self.servers['front'] = addr
                response = {
                    "type": "SESSIONS_LIST",
                    "sessions": self.sesiones
                }
                self.transport.sendto(json.dumps(response).encode(), addr)
                print(f"{self.log()} Lista de sesiones enviada al servidor WebRTC {addr}")
                print()

            elif message['type'] == 'offer':
                print(f"{self.log()} Oferta recibida del servidor frontal: {addr}")
                print('SPD recibido del servidor frontal:')
                print(message['sdp'])
                print()
                session_name = message['session']
                sdp = message['sdp']
                for session in self.sesiones:
                    if session['Sesión'] == session_name:
                        addr = session['Addr']
                        break
                self.transport.sendto(json.dumps(message).encode(), addr)
                print(f"{self.log()} Oferta enviada al cliente {addr}")
                self.indice_navegador += 1
                fichero_sdp = open(f"2_navegador_{self.indice_navegador}.sdp", "w")
                fichero_sdp.write(sdp)
                fichero_sdp.close()
            elif message['type'] == 'answer':
                session_name = message['session']
                for session in self.sesiones:
                    if session['Sesión'] == session_name:
                        addr = session['Addr']
                        break
                print(f'{self.log()} Respuesta recibida del cliente {addr}')
                print('SPD recibido del cliente:')
                print(message['sdp'])
                print()
                self.transport.sendto(json.dumps(message).encode(), self.servers['front'])
                print(f'{self.log()} Respuesta enviada al servidor frontal {self.servers["front"]}')

                self.indice_cliente += 1
                fichero_sdp = open(f"2_cliente_{self.indice_cliente}.sdp", "w")
                fichero_sdp.write(message['sdp'])
                fichero_sdp.close()
        except Exception as e:
            print(f"Error al manejar mensaje de {addr}: {e}")

    def connection_made(self, transport):
        self.transport = transport
        print(f"{self.log()} Servidor de señalización iniciado")
        print()

    def error_received(self, exc):
        print(f"Error en el servidor de señalización: {exc}")


async def main():
    loop = asyncio.get_running_loop()
    print(f"{SignallingServerProtocol().log()} Iniciando servidor de señalización en 127.0.0.1:",signal_port)

    transport, protocol = await loop.create_datagram_endpoint(
        lambda: SignallingServerProtocol(),
        local_addr=("127.0.0.1", signal_port),
    )

    try:
        await asyncio.Future()  # Mantener el servidor corriendo
    finally:
        transport.close()


if __name__ == "__main__":
    asyncio.run(main())
