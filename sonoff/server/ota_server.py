import os
import threading
import json
import hashlib
from http.server import HTTPServer, BaseHTTPRequestHandler

def create_ota_handler(file_path, finished_event):
    class OTAHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *args):
            # Log apenas para requisições importantes
            if "otaFlash" in self.path or ".bin" in self.path:
                print(f"[REQ] {self.client_address[0]} - {format % args}")

        def do_POST(self):
            """Simula o endpoint de callback que o Sonoff às vezes procura."""
            if "/api/device/otaFlash" in self.path:
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length)
                print(f"[OTA POST] {self.client_address[0]} enviou: {body.decode(errors='ignore')}")
                
                response = {"error": 0, "seq": 1}
                data = json.dumps(response).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Connection", "keep-alive")
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_error(404)

        def do_GET(self):
            if not os.path.exists(file_path):
                print(f"[!] Arquivo não encontrado: {file_path}")
                self.send_error(404)
                return

            file_size = os.path.getsize(file_path)
            range_header = self.headers.get("Range")
            
            start, end = 0, file_size - 1
            if range_header:
                try:
                    # Formato: bytes=0-4095
                    range_val = range_header.replace("bytes=", "").split("-")
                    if range_val[0]: start = int(range_val[0])
                    if len(range_val) > 1 and range_val[1]: end = int(range_val[1])
                    self.send_response(206)
                except Exception as e:
                    print(f"[!] Erro no parse do Range: {e}")
                    self.send_response(200)
                    start, end = 0, file_size - 1
            else:
                self.send_response(200)

            length = end - start + 1
            
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(length))
            self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Connection", "keep-alive")
            self.end_headers()

            print(f"[SERVER] Enviando bloco: {start}-{end} ({length} bytes)...")

            try:
                with open(file_path, "rb") as f:
                    f.seek(start)
                    chunk_size = 1024
                    remaining = length
                    sent_in_block = 0
                    
                    while remaining > 0:
                        read_size = min(chunk_size, remaining)
                        data = f.read(read_size)
                        if not data: break
                        
                        self.wfile.write(data)
                        self.wfile.flush()
                        
                        remaining -= len(data)
                        sent_in_block += len(data)
                        
                        # Cálculo de progresso total baseado no arquivo inteiro
                        current_pos = start + sent_in_block
                        total_percent = (current_pos / file_size) * 100
                        
                        # Mostra o progresso na mesma linha para não poluir o terminal
                        print(f"  [PROCESSO] Enviado: {current_pos}/{file_size} bytes ({total_percent:.1f}%)", end='\r')
                
                print() # Quebra de linha após terminar o bloco
                
                # Se chegou ao fim do arquivo
                if end >= file_size - 1:
                    print(f"\n[SERVER] >>> ARQUIVO COMPLETO ENVIADO ({file_size} bytes) <<<")
                    finished_event.set()
            except Exception as e:
                print(f"\n[!] Erro durante o envio dos bytes: {e}")

    return OTAHandler

def start_server(file_path, finished_event, port=8000):
    handler = create_ota_handler(file_path, finished_event)
    
    class SilentServer(HTTPServer):
        def handle_error(self, request, client_address):
            # Ignora erros de "Connection reset by peer" que ocorrem no reboot
            import sys
            if "ConnectionResetError" in str(sys.exc_info()[1]):
                pass
            else:
                super().handle_error(request, client_address)

    # Tenta usar ThreadingHTTPServer se disponível (Python 3.7+)
    try:
        from http.server import ThreadingHTTPServer
        class SilentThreadingServer(ThreadingHTTPServer):
            def handle_error(self, request, client_address):
                import sys
                if "ConnectionResetError" in str(sys.exc_info()[1]) or "BrokenPipeError" in str(sys.exc_info()[1]):
                    pass
                else:
                    super().handle_error(request, client_address)
        server = SilentThreadingServer(('', port), handler)
    except ImportError:
        server = SilentServer(('', port), handler)
        
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server
