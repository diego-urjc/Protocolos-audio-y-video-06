var pc = null;

// Función para mostrar las sesiones como una lista
function displaySessions() {
    const sessionList = document.getElementById("session-list");
    if (window.sessions && window.sessions.length > 0) {
        window.sessions.forEach((session) => {
            const listItem = document.createElement("li");
            listItem.textContent = session;
            sessionList.appendChild(listItem);
        });
    } else {
        sessionList.textContent = "No hay sesiones disponibles.";
    }
}

// Función para generar los botones de videos
function displayVideos() {
    const videoContainer = document.getElementById("video-buttons");
    if (window.videos && window.videos.length > 0) {
        window.videos.forEach((video) => {
            const button = document.createElement("button");
            button.textContent = `Reproducir ${video}`;
            button.className = "play";
            button.onclick = () => start(video); // Asocia el botón con la función start
            videoContainer.appendChild(button);
        });
    } else {
        videoContainer.textContent = "No hay videos disponibles.";
    }
}

function negotiate(session) {
    pc.addTransceiver('video', { direction: 'recvonly' });
    pc.addTransceiver('audio', { direction: 'recvonly' });
    return pc.createOffer().then((offer) => {
        return pc.setLocalDescription(offer);
    }).then(() => {
        return new Promise((resolve) => {
            if (pc.iceGatheringState === 'complete') {
                resolve();
            } else {
                const checkState = () => {
                    if (pc.iceGatheringState === 'complete') {
                        pc.removeEventListener('icegatheringstatechange', checkState);
                        resolve();
                    }
                };
                pc.addEventListener('icegatheringstatechange', checkState);
            }
        });
    }).then(() => {
        const offer = pc.localDescription;
        return fetch('/offer', {
            body: JSON.stringify({
                sdp: offer.sdp,
                type: offer.type,
                session: session
            }),
            headers: {
                'Content-Type': 'application/json'
            },
            method: 'POST'
        });
    }).then((response) => {
        return response.json();
    }).then((answer) => {
        return pc.setRemoteDescription(answer);
    }).catch((e) => {
        alert(e);
    });
}

function start(session) {
    const config = {
        sdpSemantics: 'unified-plan'
    };

    if (document.getElementById('use-stun').checked) {
        config.iceServers = [{ urls: ['stun:stun.l.google.com:19302'] }];
    }

    pc = new RTCPeerConnection(config);

    pc.addEventListener('track', (evt) => {
        if (evt.track.kind === 'video') {
            document.getElementById('video').srcObject = evt.streams[0];
        } else {
            document.getElementById('audio').srcObject = evt.streams[0];
        }
    });

    const playButtons = document.getElementsByClassName('play');
    for (const button of playButtons) {
        button.style.display = 'none';
    }
    negotiate(session);
    document.getElementById('stop').style.display = 'inline-block';
}

function stop() {
    document.getElementById('stop').style.display = 'none';
    setTimeout(() => {
        pc.close();
    }, 500);
}

// Mostrar sesiones y videos al cargar la página
document.addEventListener("DOMContentLoaded", () => {
    displaySessions();
    displayVideos();
});
