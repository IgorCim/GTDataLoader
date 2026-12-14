"""Default urllib transport: trusted TLS, header deadlines and phase budget."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import socket, ssl, threading, time, os, subprocess
from pathlib import Path
import pytest
from gtdataloader.errors import TransportError
from gtdataloader.storage.http import HTTPClient


@pytest.fixture(scope="session")
def certificates(tmp_path_factory):
    root = tmp_path_factory.mktemp("test-local-tls")
    values = {}
    for name, san in [("valid", "IP:127.0.0.1,DNS:localhost"), ("wrong-host", "DNS:qa.invalid")]:
        cert, key = root / (name + ".pem"), root / (name + ".key")
        args = [
            os.environ.get("GTDL_TEST_OPENSSL", "openssl"),
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-keyout",
            str(key),
            "-out",
            str(cert),
            "-subj",
            "/CN=Local QA only",
            "-addext",
            "subjectAltName=" + san,
        ]
        result = subprocess.run(args, capture_output=True, timeout=30)
        assert result.returncode == 0, result.stderr
        values[name] = cert, key
    return values


@contextmanager
def tls_server(cert, mode="plain", handshake_delay=0):
    stop = threading.Event()
    requests = []
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(*map(str, cert))

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path)
            try:
                if mode == "plain":
                    parts = [b"HTTP/1.0 200 OK\r\nContent-Length: 1\r\n\r\nx"]
                elif mode == "status":
                    parts = [
                        b"HTTP/1.0 ",
                        b"2",
                        b"0",
                        b"0",
                        b" ",
                        b"O",
                        b"K",
                        b"\r",
                        b"\n",
                        b"Content-Length: 1\r\n\r\nx",
                    ]
                else:
                    parts = [
                        b"HTTP/1.0 200 OK\r\nX-Slow: ",
                        *[b"x"] * 8,
                        b"\r\nContent-Length: 1\r\n\r\nx",
                    ]
                for part in parts:
                    if mode != "plain" and stop.wait(0.15):
                        return
                    self.wfile.write(part)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ssl.SSLError):
                pass

        def log_message(self, *a):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True

        def get_request(self):
            sock, addr = super().get_request()
            try:
                if handshake_delay:
                    stop.wait(handshake_delay)
                return context.wrap_socket(sock, server_side=True), addr
            except BaseException:
                sock.close()
                raise

    server = Server(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
    thread.start()
    try:
        yield f"https://127.0.0.1:{server.server_port}", requests
    finally:
        stop.set()
        server.shutdown()
        server.server_close()
        thread.join(5)
        assert not thread.is_alive()


@pytest.mark.parametrize("mode", ["status", "header"])
def test_default_trusted_tls_slow_status_and_headers_obey_deadline(certificates, monkeypatch, mode):
    monkeypatch.setenv("SSL_CERT_FILE", str(certificates["valid"][0]))
    with tls_server(certificates["valid"], mode) as (url, requests):
        start = time.monotonic()
        with pytest.raises(TransportError):
            HTTPClient().get(url, timeout=0.8)
        elapsed = time.monotonic() - start
        assert requests and elapsed <= 1.0, (mode, elapsed)


def test_default_trusted_tls_complete_response(certificates, monkeypatch):
    monkeypatch.setenv("SSL_CERT_FILE", str(certificates["valid"][0]))
    with tls_server(certificates["valid"]) as (url, requests):
        assert HTTPClient().get(url, timeout=2).body == b"x"
        assert len(requests) == 1


@pytest.mark.parametrize("wrong_host", [False, True])
def test_default_transport_keeps_certificate_and_hostname_checks(
    certificates, monkeypatch, wrong_host
):
    cert = certificates["wrong-host" if wrong_host else "valid"]
    if wrong_host:
        monkeypatch.setenv("SSL_CERT_FILE", str(cert[0]))
    else:
        monkeypatch.delenv("SSL_CERT_FILE", raising=False)
    with tls_server(cert) as (url, requests):
        with pytest.raises(TransportError) as error:
            HTTPClient().get(url, timeout=2)
        assert isinstance(error.value.__cause__.reason, ssl.SSLCertVerificationError)
        assert not requests


def test_tcp_phase_time_reduces_tls_handshake_budget(certificates, monkeypatch):
    monkeypatch.setenv("SSL_CERT_FILE", str(certificates["valid"][0]))
    real = socket.create_connection

    def delayed(*args, **kwargs):
        time.sleep(0.6)
        return real(*args, **kwargs)

    monkeypatch.setattr(socket, "create_connection", delayed)
    with tls_server(certificates["valid"], handshake_delay=0.65) as (url, requests):
        start = time.monotonic()
        with pytest.raises(TransportError):
            HTTPClient().get(url, timeout=0.8)
        elapsed = time.monotonic() - start
        assert elapsed <= 1.0, elapsed
