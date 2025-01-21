import asyncio
import json
import sys
import random

from datetime import datetime
from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.contrib.media import MediaPlayer

file = sys.argv[1]
session = sys.argv[2]
signal_ip = sys.argv[3]
signal_port = int(sys.argv[4])


class WebRTCClientProtocol(asyncio.DatagramProtocol):
    def __init__(self, pc, on_message, loop):
        self.pc = pc
        self.transport = None
        self.on_message = on_message
        self.loop = loop

    def connection_made(self, transport):
        self.transport = transport
        print(f"{log()} Cliente conectado al servidor de señalización.")
        print()

    def datagram_received(self, data, addr):
        message = json.loads(data.decode())
        self.loop.create_task(self.on_message(message))

async def main():
    if len(sys.argv) < 5:
        print("Uso: python client.py <file> <session> <signal_ip> <signal_port>")
        return

    puerto_random = random.randint(1000, 9999)

    pc = RTCPeerConnection()
    player = MediaPlayer(file)
    pc.addTrack(player.video)


    loop = asyncio.get_event_loop()
    transport, protocol = await loop.create_datagram_endpoint(
        lambda: WebRTCClientProtocol(pc, on_message=lambda m: handle_message(m, pc, protocol), loop=loop),
        local_addr=("127.0.0.1", puerto_random),
        remote_addr=(signal_ip, signal_port),
    )

    config = await pc.createOffer()
    await pc.setLocalDescription(config)

    # Envia el registro al servidor de señalización
    client_info = {
        "type": "REGISTER_CLIENT",
        "client_ip": "127.0.0.1",
        "client_port": puerto_random,
        "session": session,
        "sdp": pc.localDescription.sdp,
        "video": file
    }

    protocol.transport.sendto(json.dumps(client_info).encode())
    print(f"{log()} Registro de cliente enviado.")
    print()

    # Mantén el cliente activo
    try:
        await asyncio.sleep(1000)  # Mantener vivo el cliente por un tiempo prolongado
    except asyncio.CancelledError:
        pass
    finally:
        await pc.close()
        print(f"{log()} Conexión cerrada. Cliente terminado.")

async def handle_message(message, pc, protocol):
    if message["type"] == "offer":
        print(f'{log()} Oferta recibida del servidor de señalización')
        print(message['sdp'])
        print()

        response = {
            "type": "answer",
            "sdp": pc.localDescription.sdp,
            "session": session
        }
        protocol.transport.sendto(json.dumps(response).encode())
        print(f"{log()} Respuesta enviada al servidor de señalización.")
        print()
        print(f'{log()} Conexión WebRTC establecida.')

def log ():
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

    return timestamp

if __name__ == "__main__":
    asyncio.run(main())
