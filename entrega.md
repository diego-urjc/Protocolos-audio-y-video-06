# ENTREGA CONVOCATORIA JUNIO
Diego Lucas Luis 
d.lucas.2021@alumnos.urjc.es

## Parte básica

En la parte básica de la práctica se implementó una aplicación funcional 
que utiliza WebRTC para la transmisión de video a través de un navegador web. 

El orden de lanzamiento de los programas es:

signaling.py --- python3 signaling.py <signal_port>

client.py --- python3 client.py <file> <session> <signal_ip> <signal_port>

front.py --- python3 front.py <http_port> <signal_ip> <signal_port>

Aspectos que no funcionan o limitaciones:

Actualmente, la aplicación no maneja errores en tiempo de ejecución. 
Por ejemplo, si se selecciona una sesión que no existe en el servidor, 
esto genera un mensaje de error en el navegador, aunque dicho caso 
se maneja mediante una respuesta JSON al cliente.

Luego, como limitación, la aplicación no funciona en google chrome, únicamente en firefox.



Enlace al vídeo de demostración: https://youtu.be/fObY0Fxl1QQ





