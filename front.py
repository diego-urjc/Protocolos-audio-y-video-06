import asyncio
import json
import sys
import os

from datetime import datetime
from aiohttp import web
from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.contrib.media import MediaPlayer

sessions_names = {
    "Sesión 1": "manyana.webm",
    "Sesión 2": "goku_ssj3.webm",
}

sessions = []  # Lista para almacenar las sesiones disponibles
videos = []
global_sdp = None
global_sdp_ready = asyncio.Event()  # Evento para indicar que global_sdp está listo

class SignalingClientProtocol(asyncio.DatagramProtocol):
    def __init__(self, transport, done_future):
        self.transport = transport
        self.done_future = done_future


    def datagram_received(self, data, addr):
        global videos
        """Recibir la respuesta del servidor de señalización."""
        try:
            message = json.loads(data.decode())
            if message['type'] == "SESSIONS_LIST":
                global sessions
                sessions = message.get("sessions")  # Almacenar la lista de sesiones
                for session in sessions:
                    video = session.get('Video')
                    videos.append(video)
                    session_name = session.get('Sesión')
                    print(f"{log()} Recepción de directorio: {session_name}, con el video: {video}")
                if not self.done_future.done():
                    self.done_future.set_result(None) # Terminar la espera

            if message['type'] == "answer":
                print(f"{log()} Respuesta recibida del servidor de señalización.")
                print(message['sdp'])
                print()

        except Exception as e:
            print(f"Error al procesar el mensaje: {e}")


async def connect_to_signaling(signal_host, signal_port):
    global global_sdp
    """Conectar al servidor de señalización y enviar un mensaje inicial."""
    loop = asyncio.get_event_loop()

    done_future = asyncio.Future()

    # Crear el protocolo y el transport
    transport, protocol = await loop.create_datagram_endpoint(
        lambda: SignalingClientProtocol(transport=None, done_future=done_future),
        remote_addr=(signal_host, signal_port)
    )

    # Enviar mensaje para pedir el directorio
    message = json.dumps({"type": "REGISTER_SERVER"})
    transport.sendto(message.encode())
    print(f"{log()} Petición de directorio enviada al servidor de señalización {signal_host}:{signal_port}")
    print()

    # Esperar la respuesta con la lista de sesiones
    await done_future  # Esperar hasta que recibamos la lista de sesiones o haya un error

    await global_sdp_ready.wait()  # Esperar a que global_sdp esté listo

    for sesion in sessions:
        session_name = sesion.get('Sesión')
        offer2 = {"type": "offer", "sdp": global_sdp, "session": session_name}
        transport.sendto(json.dumps(offer2).encode())
        print(f"{log()} Oferta enviada al servidor de señalización.")


async def offer(request):
    global videos
    global sessions
    global global_sdp
    """ Corrutina que atiende las peticiones POST a /offer

    Se encarga de tramitar la oferta WebRTC recibida del navegador,
    crear una peer connection (conexión WebRTC) que incluye el
    canal de video correspondiente, y responder con la respuesta
    (answer) WebRTC correspondiente.
    """

    # Obtiene la oferta WebRTC recibida del navegador
    params = await request.json()
    print(f"{log()} Oferta WebRTC recibida del navegador:")
    print(params["sdp"])
    print()
    offer = RTCSessionDescription(sdp=params["sdp"], type=params["type"])
    # Según la sesión, elige el video a enviar
    session = params["session"]

    # Normaliza session
    session = session.strip().lower()

    # Invierte el diccionario para buscar por nombre de video
    normalized_sessions = {key.strip().lower(): value for key, value in sessions_names.items()}
    inverted_sessions = {value.strip().lower(): key for key, value in normalized_sessions.items()}

    # Comprueba si el nombre del video existe en el diccionario invertido
    if session in inverted_sessions:
        video_file = session
        session_name = inverted_sessions[session]
        print(f"Video encontrado: {video_file} (Sesión: {session_name})")
    else:
        print(f"Sesión no existente: {session}")
        return web.Response(
            content_type="application/json",
            text=json.dumps({"error": "Sesión no existente"})
        )

    # Configura una conexión WebRTC (peer connection) y añádela al
    # conjunto de conexiones
    pc = RTCPeerConnection()
    pcs.add(pc)

    @pc.on("connectionstatechange")
    async def on_connectionstatechange():
        """Corrutina que se ejecuta cuando cambia el estado de la
        conexión WebRTC (lo muestra, y cierra la conexión si falla.
        """

        print("Connection state is %s" % pc.connectionState)
        if pc.connectionState == "failed":
            await pc.close()
            pcs.discard(pc)

    # Crea un reproductor (player) del video a enviar
    player = MediaPlayer(video_file, decode=False)
    audio, video = player.audio, player.video

    # Si el video tiene audio y/o video añade los canales (tracks)
    # a la conexión
    if audio:
        pc.addTrack(audio)
    if video:
        pc.addTrack(video)

    # Configura la parte remota de la conexión con los datos
    # recibidos en la oferta
    await pc.setRemoteDescription(offer)
    # Configura la parte local de la conexion, y crea la respuesta
    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)

    global_sdp_ready.set()
    global_sdp = params["sdp"]

    answer_dict = {"sdp": pc.localDescription.sdp,
                   "type": pc.localDescription.type}
    answer_json = json.dumps(answer_dict)
    print("Respuesta WebRTC enviada al navegador:", answer_json)
    # Lo que devuelve esta corrutina es lo que se enviará al navegador
    return web.Response(content_type="application/json",
                        text=answer_json)


# Conjunto para registrar todas las conexiones WebRTC (peer connections)
pcs = set()
# Directorio raiz (aquel en el que está este fichero)
ROOT = os.path.dirname(__file__)

async def on_shutdown(app):
    """Corrutina que cierra conexiones WebRTC
    cuando el servidor se apaga
    """

    # Corrutinas que van a cerrar las conexiones (peer connections)
    coros = []
    for pc in pcs:
        coro = pc.close()
        coros.append(coro)
    # Espera a que termine el cierre de todas las conexiones
    await asyncio.gather(*coros)
    pcs.clear()


async def index(request):
    """Sirve la página principal (index_multi.html)."""
    global sessions, videos  # Listas globales de sesiones y videos

    session_names = [s.get("Sesión") for s in sessions]  # Extraer los nombres de las sesiones
    video_names = videos  # Usar los nombres de los videos directamente

    content = open(os.path.join(ROOT, "index_multi.html"), "r").read()

    # Inyectar sesiones y videos como variables globales en JavaScript
    content += f"""
    <script>
        window.sessions = {json.dumps(session_names)};
        window.videos = {json.dumps(video_names)};
    </script>
    """

    return web.Response(content_type="text/html", text=content)


async def viewer_multi(request):
    """Corrutina que sirve viewer.js
    si se recibe una petición GET a /viewer.js
    """

    content = open(os.path.join(ROOT, "viewer_multi.js"), "r").read()
    return web.Response(content_type="application/javascript", text=content)


def log ():
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

    return timestamp

async def start_server(http_port, signal_host, signal_port):
    app = web.Application()
    app.on_shutdown.append(on_shutdown)
    app.router.add_get("/", index)
    app.router.add_get("/viewer_multi.js", viewer_multi)
    app.router.add_post("/offer", offer)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="127.0.0.1", port=http_port)
    await site.start()

    print(f"{log()} Servidor HTTP corriendo en http://127.0.0.1:{http_port}")
    print()

    # Esperar a que la señalización se complete luego de que el servidor HTTP esté listo
    await connect_to_signaling(signal_host, signal_port)

def log ():
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

    return timestamp

def main(http_port, signal_host, signal_port):
    loop = asyncio.get_event_loop()
    loop.run_until_complete(start_server(http_port, signal_host, signal_port))
    loop.run_forever()

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Uso: python3 front.py <http_port> <signal_ip> <signal_port>")
        sys.exit(1)

    http_port = int(sys.argv[1])
    signal_ip = sys.argv[2]
    signal_port = int(sys.argv[3])

    main(http_port, signal_ip, signal_port)